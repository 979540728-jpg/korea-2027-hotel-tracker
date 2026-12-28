# -*- coding: utf-8 -*-
"""
2027 Korea Winter Hotel 6-Hour Price Tracker + WeChat Push Engine
Zero-CAPTCHA live OTA poller via data.xotelo.com/api/rates.
"""
from __future__ import annotations

import argparse
import html as html_lib
import json
import math
import os
import shutil
import sqlite3
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import requests
from PIL import Image, ImageDraw, ImageFont

from render_dashboard import write_dashboard_files

BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "config.json"
DB_PATH = BASE_DIR / "prices.db"
OUT_DIR = BASE_DIR / "out"
DOCS_DIR = BASE_DIR / "docs"
LOG_DIR = BASE_DIR / "logs"
CHART_PNG_PATH = OUT_DIR / "latest_chart.png"
WECHAT_CHART_PNG_PATH = OUT_DIR / "wechat_chart.png"
DASHBOARD_HTML_PATH = OUT_DIR / "hotel_price_dashboard.html"
WECHAT_PREVIEW_PATH = OUT_DIR / "wechat_card_preview.html"
DOCS_INDEX_PATH = DOCS_DIR / "index.html"
DOCS_CHART_PATH = DOCS_DIR / "latest_chart.png"
DOCS_WECHAT_CHART_PATH = DOCS_DIR / "wechat_chart.png"
DOCS_NOJEKYLL_PATH = DOCS_DIR / ".nojekyll"

XOTELO_URL = "https://data.xotelo.com/api/rates"
PUSHPLUS_URL = "https://www.pushplus.plus/send"

try:
    from zoneinfo import ZoneInfo

    SHANGHAI_TZ = ZoneInfo("Asia/Shanghai")
except Exception:
    SHANGHAI_TZ = timezone(timedelta(hours=8))


def now_shanghai() -> datetime:
    return datetime.now(SHANGHAI_TZ)


def log_line(msg: str) -> None:
    ts = now_shanghai().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    try:
        print(line, flush=True)
    except Exception:
        pass
    try:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        with (LOG_DIR / "tracker.log").open("a", encoding="utf-8") as fh:
            fh.write(line + "\n")
    except Exception:
        pass


def load_config() -> Dict[str, Any]:
    with CONFIG_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def save_config(cfg: Dict[str, Any]) -> None:
    tmp = CONFIG_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(CONFIG_PATH)


def resolve_runtime_secrets(cfg: Dict[str, Any]) -> Dict[str, str]:
    """Read push secrets & dashboard/chart URLs from environment variables FIRST, falling back to config.json."""
    pp_token = (os.environ.get("PUSHPLUS_TOKEN") or cfg.get("pushplus_token") or "").strip()
    pp_topic = (os.environ.get("PUSHPLUS_TOPIC") or cfg.get("pushplus_topic") or "").strip()
    sc_key = (os.environ.get("SERVERCHAN_SENDKEY") or cfg.get("serverchan_sendkey") or "").strip()
    dash_url = (os.environ.get("DASHBOARD_URL") or cfg.get("dashboard_url") or "").strip()
    chart_img_url = (os.environ.get("CHART_IMAGE_URL") or cfg.get("chart_image_url") or "").strip()
    if dash_url and not dash_url.endswith("/"):
        dash_url = dash_url + "/"
    return {
        "pushplus_token": pp_token,
        "pushplus_topic": pp_topic,
        "serverchan_sendkey": sc_key,
        "dashboard_url": dash_url,
        "chart_image_url": chart_img_url,
    }


def init_db(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS snapshots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fetched_at TEXT NOT NULL,
            fetched_ts INTEGER NOT NULL,
            success_count INTEGER NOT NULL,
            total_count INTEGER NOT NULL,
            note TEXT DEFAULT ''
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS hotel_rates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            snapshot_id INTEGER NOT NULL,
            hotel_id TEXT NOT NULL,
            hotel_key TEXT NOT NULL,
            city TEXT NOT NULL,
            chk_in TEXT NOT NULL,
            chk_out TEXT NOT NULL,
            status_code INTEGER,
            error_msg TEXT,
            min_rate REAL,
            min_vendor TEXT,
            trip_rate REAL,
            booking_rate REAL,
            agoda_rate REAL,
            expedia_rate REAL,
            ota_count INTEGER DEFAULT 0,
            raw_rates_json TEXT,
            FOREIGN KEY(snapshot_id) REFERENCES snapshots(id)
        )
        """
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_hotel_rates_hid_sid ON hotel_rates(hotel_id, snapshot_id)"
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_snapshots_ts ON snapshots(fetched_ts)"
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS hotel_state (
            hotel_id TEXT PRIMARY KEY,
            sold_out_streak INTEGER NOT NULL DEFAULT 0,
            last_seen_ts TEXT DEFAULT ''
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS swap_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            snapshot_id INTEGER NOT NULL,
            swapped_at TEXT NOT NULL,
            city TEXT NOT NULL,
            old_hotel_id TEXT NOT NULL,
            old_hotel_name TEXT NOT NULL,
            new_hotel_id TEXT NOT NULL,
            new_hotel_name TEXT NOT NULL,
            new_primary_rate REAL,
            reason TEXT NOT NULL
        )
        """
    )
    conn.commit()


def _extract_trip_rate(rates: List[Dict[str, Any]]) -> Optional[float]:
    """Strictly extract Trip.com (Xotelo code == 'CtripTA' or exact name == 'Trip.com') ONLY."""
    matches = []
    for item in rates:
        code = str(item.get("code") or "").strip().lower()
        name = str(item.get("name") or "").strip().lower()
        if code == "ctripta" or name == "trip.com":
            matches.append(float(item["rate"]))
    return min(matches) if matches else None


def _extract_vendor_rate(rates: List[Dict[str, Any]], keywords: Tuple[str, ...]) -> Optional[float]:
    matches = []
    for item in rates:
        hay = f"{item.get('code', '')} {item.get('name', '')}".lower()
        if any(k in hay for k in keywords):
            matches.append(float(item["rate"]))
    return min(matches) if matches else None


def fetch_hotel_live(session: requests.Session, hotel: Dict[str, Any]) -> Dict[str, Any]:
    params = {
        "hotel_key": hotel["hotel_key"],
        "chk_in": hotel["chk_in"],
        "chk_out": hotel["chk_out"],
        "currency": "CNY",
        "adults": 2,
        "rooms": 1,
    }
    last_err = None
    last_status = None
    for attempt in range(3):
        try:
            resp = session.get(XOTELO_URL, params=params, timeout=20)
            last_status = resp.status_code
            if resp.status_code == 200:
                body = resp.json()
                if body.get("error"):
                    last_err = f"API error: {body['error']}"
                else:
                    raw_rates = (body.get("result") or {}).get("rates") or []
                    valid_rates: List[Dict[str, Any]] = []
                    for r in raw_rates:
                        val = r.get("rate")
                        if isinstance(val, (int, float)) and val > 0:
                            valid_rates.append(
                                {
                                    "code": str(r.get("code") or ""),
                                    "name": str(r.get("name") or r.get("code") or "OTA"),
                                    "rate": float(val),
                                }
                            )
                    valid_rates.sort(key=lambda x: x["rate"])
                    if valid_rates:
                        return {
                            "ok": True,
                            "status_code": 200,
                            "error_msg": None,
                            "min_rate": valid_rates[0]["rate"],
                            "min_vendor": valid_rates[0]["name"],
                            "trip_rate": _extract_trip_rate(valid_rates),
                            "booking_rate": _extract_vendor_rate(valid_rates, ("booking",)),
                            "agoda_rate": _extract_vendor_rate(valid_rates, ("agoda",)),
                            "expedia_rate": _extract_vendor_rate(valid_rates, ("expedia",)),
                            "ota_count": len(valid_rates),
                            "raw_rates": valid_rates,
                        }
                    last_err = "No live OTA rates returned"
            elif resp.status_code in (429, 500, 502, 503, 504):
                last_err = f"HTTP {resp.status_code}"
            else:
                last_err = f"HTTP {resp.status_code}: {resp.text[:160]}"
                break
        except Exception as exc:
            last_err = str(exc)
        if attempt < 2:
            time.sleep(1.2 * (attempt + 1))

    return {
        "ok": False,
        "status_code": last_status,
        "error_msg": last_err or "Unknown error",
        "min_rate": None,
        "min_vendor": None,
        "trip_rate": None,
        "booking_rate": None,
        "agoda_rate": None,
        "expedia_rate": None,
        "ota_count": 0,
        "raw_rates": [],
    }


def poll_and_store(
    cfg: Dict[str, Any],
    note: str = "",
    fetcher=None,
) -> Tuple[int, int, int, List[Dict[str, Any]]]:
    """
    Poll all active hotels, update anti-flap sold_out_streak in hotel_state,
    and automatically promote a live same-city backup hotel when streak >= sold_out_swap_threshold
    (guarded by overall API health: >=4 hotels returned valid rates in this poll).
    """
    hotels = cfg.get("hotels") or []
    dt = now_shanghai()
    fetched_at = dt.strftime("%Y-%m-%d %H:%M:%S")
    fetched_ts = int(dt.timestamp())
    swap_threshold = max(1, int(cfg.get("sold_out_swap_threshold") or 2))

    session = requests.Session()
    session.headers.update(
        {
            "User-Agent": "Korea2027HotelTracker/1.0 (+local personal tracker)",
            "Accept": "application/json",
        }
    )
    fetch_fn = fetcher or fetch_hotel_live

    results: List[Tuple[Dict[str, Any], Dict[str, Any]]] = []
    success_count = 0
    for idx, h in enumerate(hotels):
        res = fetch_fn(session, h)
        if res["ok"]:
            success_count += 1
            tr = res.get("trip_rate")
            tr_txt = f"Trip.com ¥{int(round(tr))}" if (tr is not None and tr > 0) else "Trip.com 暂无报价"
            log_line(
                f"  [{idx + 1}/{len(hotels)}] {h['name']} -> HTTP {res['status_code']} | "
                f"{tr_txt} ({res['ota_count']} OTAs live)"
            )
        else:
            log_line(
                f"  [{idx + 1}/{len(hotels)}] {h['name']} -> EMPTY/FAIL ({res['status_code']}): {res['error_msg']}"
            )
        results.append((h, res))
        if fetcher is None and idx < len(hotels) - 1:
            time.sleep(0.35)

    # Anti-flap API health guard: only count empty HTTP 200 responses as sold-out if at least half (min 4) succeeded
    api_healthy = success_count >= max(4, len(hotels) // 2)
    swaps_performed: List[Dict[str, Any]] = []
    cfg_dirty = False

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        init_db(conn)
        cur = conn.cursor()

        # Load prior sold_out_streak map
        prior_streaks = {
            r["hotel_id"]: int(r["sold_out_streak"])
            for r in cur.execute("SELECT hotel_id, sold_out_streak FROM hotel_state").fetchall()
        }

        for idx, (h, res) in enumerate(list(results)):
            hid = h["id"]
            if res["ok"]:
                cur.execute(
                    """
                    INSERT INTO hotel_state(hotel_id, sold_out_streak, last_seen_ts)
                    VALUES (?, 0, ?)
                    ON CONFLICT(hotel_id) DO UPDATE SET sold_out_streak=0, last_seen_ts=excluded.last_seen_ts
                    """,
                    (hid, fetched_at),
                )
                continue

            is_true_empty_200 = api_healthy and (res.get("status_code") == 200) and (int(res.get("ota_count") or 0) == 0)
            if not is_true_empty_200:
                # Transient HTTP/network outage or API-wide issue: never increment sold-out streak!
                continue

            new_streak = prior_streaks.get(hid, 0) + 1
            log_line(f"  [SOLD-OUT CHECK] {h['name']} empty HTTP 200 -> streak {new_streak}/{swap_threshold}")

            if new_streak < swap_threshold:
                cur.execute(
                    """
                    INSERT INTO hotel_state(hotel_id, sold_out_streak, last_seen_ts)
                    VALUES (?, ?, '')
                    ON CONFLICT(hotel_id) DO UPDATE SET sold_out_streak=excluded.sold_out_streak
                    """,
                    (hid, new_streak),
                )
                continue

            # Streak >= threshold (genuine ota_count == 0 sold-out): probe same-city backup_hotels,
            # prioritizing backups that have a live Trip.com (CtripTA) rate!
            city = h["city"]
            backups_map = cfg.setdefault("backup_hotels", {"busan": [], "seoul": []})
            city_backups = backups_map.setdefault(city, [])
            promoted = None
            promoted_res = None
            promoted_idx = None
            secondary_live = None

            for b_idx, cand in enumerate(city_backups):
                log_line(f"  [BACKUP PROBE] Testing {city} backup '{cand['name']}' ({cand['hotel_key']})...")
                c_res = fetch_fn(session, cand)
                if c_res["ok"]:
                    c_tr = c_res.get("trip_rate")
                    if c_tr is not None and c_tr > 0:
                        promoted = cand
                        promoted_res = c_res
                        promoted_idx = b_idx
                        log_line(
                            f"  [BACKUP LIVE Trip.com] '{cand['name']}' available! Trip.com ¥{int(round(c_tr))}"
                        )
                        break
                    if secondary_live is None:
                        secondary_live = (cand, c_res, b_idx)
                    log_line(f"  [BACKUP NO TRIP.COM] '{cand['name']}' live ({c_res['ota_count']} OTAs) but Trip.com unavailable; checking next...")
                else:
                    log_line(f"  [BACKUP SKIP] '{cand['name']}' unavailable ({c_res['status_code']}): {c_res['error_msg']}")

            if promoted is None and secondary_live is not None:
                promoted, promoted_res, promoted_idx = secondary_live
                log_line(f"  [BACKUP FALLBACK] Using '{promoted['name']}' (no backup had Trip.com live).")

            if promoted is not None and promoted_res is not None and promoted_idx is not None:
                reason = f"连续{swap_threshold}轮无房已自动替换"
                retired_entry = dict(h)
                retired_entry["retired_at"] = fetched_at
                retired_entry["reason"] = reason
                cfg.setdefault("retired_hotels", []).append(retired_entry)
                cfg["hotels"][idx] = promoted
                city_backups.pop(promoted_idx)
                cfg_dirty = True

                # Record promoted hotel's live rates in THIS snapshot!
                results[idx] = (promoted, promoted_res)
                success_count += 1

                # Reset state for retired & promoted
                cur.execute(
                    """
                    INSERT INTO hotel_state(hotel_id, sold_out_streak, last_seen_ts)
                    VALUES (?, 0, ?)
                    ON CONFLICT(hotel_id) DO UPDATE SET sold_out_streak=0, last_seen_ts=excluded.last_seen_ts
                    """,
                    (promoted["id"], fetched_at),
                )
                cur.execute("DELETE FROM hotel_state WHERE hotel_id = ?", (hid,))

                strict_trip_only = bool(cfg.get("strict_trip_only", True))
                new_pr = promoted_res.get("trip_rate") if strict_trip_only else (
                    promoted_res["trip_rate"] if (promoted_res.get("trip_rate") or 0) > 0 else promoted_res["min_rate"]
                )
                swaps_performed.append(
                    {
                        "swapped_at": fetched_at,
                        "city": city,
                        "old_hotel_id": hid,
                        "old_hotel_name": h["name"],
                        "new_hotel_id": promoted["id"],
                        "new_hotel_name": promoted["name"],
                        "new_primary_rate": float(new_pr) if (new_pr is not None and new_pr > 0) else None,
                        "reason": reason,
                    }
                )
                pr_log = f"Trip.com ¥{int(round(new_pr))}/晚" if (new_pr is not None and new_pr > 0) else "Trip.com暂无"
                log_line(f"  [AUTO-SWAP] Retired '{h['name']}' -> Promoted '{promoted['name']}' ({pr_log})")
            else:
                # No live backup left in this city: keep hotel flagged as exhausted without crashing
                cur.execute(
                    """
                    INSERT INTO hotel_state(hotel_id, sold_out_streak, last_seen_ts)
                    VALUES (?, ?, '')
                    ON CONFLICT(hotel_id) DO UPDATE SET sold_out_streak=excluded.sold_out_streak
                    """,
                    (hid, new_streak),
                )
                log_line(f"  [SOLD-OUT NO BACKUP] '{h['name']}' streak={new_streak} but no live {city} backup available.")

        if cfg_dirty:
            save_config(cfg)

        cur.execute(
            "INSERT INTO snapshots(fetched_at, fetched_ts, success_count, total_count, note) VALUES (?, ?, ?, ?, ?)",
            (fetched_at, fetched_ts, success_count, len(results), note),
        )
        snapshot_id = int(cur.lastrowid)
        for h, res in results:
            cur.execute(
                """
                INSERT INTO hotel_rates(
                    snapshot_id, hotel_id, hotel_key, city, chk_in, chk_out,
                    status_code, error_msg, min_rate, min_vendor,
                    trip_rate, booking_rate, agoda_rate, expedia_rate,
                    ota_count, raw_rates_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    snapshot_id,
                    h["id"],
                    h["hotel_key"],
                    h["city"],
                    h["chk_in"],
                    h["chk_out"],
                    res["status_code"],
                    res["error_msg"],
                    res["min_rate"],
                    res["min_vendor"],
                    res["trip_rate"],
                    res["booking_rate"],
                    res["agoda_rate"],
                    res["expedia_rate"],
                    res["ota_count"],
                    json.dumps(res["raw_rates"], ensure_ascii=False),
                ),
            )
        for sw in swaps_performed:
            cur.execute(
                """
                INSERT INTO swap_events(
                    snapshot_id, swapped_at, city, old_hotel_id, old_hotel_name,
                    new_hotel_id, new_hotel_name, new_primary_rate, reason
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    snapshot_id,
                    sw["swapped_at"],
                    sw["city"],
                    sw["old_hotel_id"],
                    sw["old_hotel_name"],
                    sw["new_hotel_id"],
                    sw["new_hotel_name"],
                    sw["new_primary_rate"],
                    sw["reason"],
                ),
            )
        conn.commit()
    finally:
        conn.close()

    return snapshot_id, success_count, len(results), swaps_performed


def build_state_payload(cfg: Dict[str, Any], include_secrets: bool = False) -> Dict[str, Any]:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        init_db(conn)
        snaps_rows = conn.execute(
            "SELECT id, fetched_at, fetched_ts, success_count, total_count, note FROM snapshots ORDER BY id ASC"
        ).fetchall()
        snapshots = [
            {
                "id": int(r["id"]),
                "fetched_at": r["fetched_at"],
                "fetched_ts": int(r["fetched_ts"]),
                "label": r["fetched_at"][5:16],
                "success_count": int(r["success_count"]),
                "total_count": int(r["total_count"]),
                "note": r["note"] or "",
            }
            for r in snaps_rows
        ]
        snap_map = {s["id"]: s for s in snapshots}

        rates_rows = conn.execute(
            """
            SELECT snapshot_id, hotel_id, status_code, error_msg, min_rate, min_vendor,
                   trip_rate, booking_rate, agoda_rate, expedia_rate, ota_count, raw_rates_json
            FROM hotel_rates
            ORDER BY snapshot_id ASC
            """
        ).fetchall()
        state_rows = conn.execute(
            "SELECT hotel_id, sold_out_streak, last_seen_ts FROM hotel_state"
        ).fetchall()
        swap_rows = conn.execute(
            """
            SELECT id, snapshot_id, swapped_at, city, old_hotel_id, old_hotel_name,
                   new_hotel_id, new_hotel_name, new_primary_rate, reason
            FROM swap_events
            ORDER BY id DESC
            LIMIT 10
            """
        ).fetchall()
    finally:
        conn.close()

    state_map = {
        r["hotel_id"]: {
            "sold_out_streak": int(r["sold_out_streak"]),
            "last_seen_ts": r["last_seen_ts"] or "",
        }
        for r in state_rows
    }
    swap_threshold = max(1, int(cfg.get("sold_out_swap_threshold") or 2))
    latest_snap_id = snapshots[-1]["id"] if snapshots else None
    recent_swaps = [
        {
            "id": int(r["id"]),
            "snapshot_id": int(r["snapshot_id"]),
            "swapped_at": r["swapped_at"],
            "city": r["city"],
            "old_hotel_id": r["old_hotel_id"],
            "old_hotel_name": r["old_hotel_name"],
            "new_hotel_id": r["new_hotel_id"],
            "new_hotel_name": r["new_hotel_name"],
            "new_primary_rate": float(r["new_primary_rate"]) if r["new_primary_rate"] is not None else None,
            "reason": r["reason"],
        }
        for r in swap_rows
    ]
    latest_swaps = [s for s in recent_swaps if latest_snap_id is not None and s["snapshot_id"] == latest_snap_id]

    by_hotel: Dict[str, List[sqlite3.Row]] = {}
    for r in rates_rows:
        by_hotel.setdefault(r["hotel_id"], []).append(r)

    drop_threshold = float(cfg.get("drop_alert_cny") or 40)
    strict_trip_only = bool(cfg.get("strict_trip_only", True))
    hotels_out: List[Dict[str, Any]] = []

    for h in cfg.get("hotels") or []:
        hid = h["id"]
        tax_rate = float(h.get("tax_rate") or 1.10)
        nights = int(h.get("nights") or 3)
        target_price = float(h.get("target_price_cny") or 0)
        rows = by_hotel.get(hid, [])

        history: List[Dict[str, Any]] = []
        valid_primary_seq: List[float] = []
        latest_valid_row: Optional[sqlite3.Row] = None
        latest_snap_row: Optional[sqlite3.Row] = None
        latest_primary_meta: Dict[str, Any] = {
            "primary_rate": None,
            "primary_source": None,
            "primary_is_trip": False,
            "primary_label": "Trip.com 暂无报价",
        }

        for r in rows:
            snap = snap_map.get(int(r["snapshot_id"]))
            if not snap:
                continue
            if latest_snap_id is not None and int(r["snapshot_id"]) == latest_snap_id:
                latest_snap_row = r
            mr = float(r["min_rate"]) if r["min_rate"] is not None else None
            tr = float(r["trip_rate"]) if (r["trip_rate"] is not None and float(r["trip_rate"]) > 0) else None

            if strict_trip_only:
                if tr is not None:
                    pr = tr
                    psrc = "Trip.com"
                    is_trip = True
                    plbl = "Trip.com"
                else:
                    pr = None
                    psrc = None
                    is_trip = False
                    plbl = "Trip.com 暂无报价"
            else:
                if tr is not None:
                    pr = tr
                    psrc = "Trip.com"
                    is_trip = True
                    plbl = "Trip.com (携程系)"
                elif mr is not None and mr > 0:
                    pr = mr
                    psrc = r["min_vendor"] or "OTA"
                    is_trip = False
                    plbl = f"缺 Trip.com · 参考 {psrc.replace('.com', '')}"
                else:
                    pr = None
                    psrc = None
                    is_trip = False
                    plbl = "暂无报价"

            if pr is not None:
                valid_primary_seq.append(pr)
                latest_valid_row = r
                latest_primary_meta = {
                    "primary_rate": pr,
                    "primary_source": psrc,
                    "primary_is_trip": is_trip,
                    "primary_label": plbl,
                }
            hist_entry: Dict[str, Any] = {
                "snapshot_id": int(r["snapshot_id"]),
                "fetched_at": snap["fetched_at"],
                "label": snap["label"],
                "primary_rate": pr,
                "primary_source": psrc,
                "primary_is_trip": is_trip,
                "primary_label": plbl,
                "trip_rate": tr,
                "est_tax_inc_night": round(pr * tax_rate) if pr is not None else None,
                "est_3n_total": round(pr * tax_rate * nights) if pr is not None else None,
            }
            if not strict_trip_only:
                hist_entry.update(
                    {
                        "min_rate": mr,
                        "min_vendor": r["min_vendor"],
                        "booking_rate": float(r["booking_rate"]) if r["booking_rate"] is not None else None,
                        "agoda_rate": float(r["agoda_rate"]) if r["agoda_rate"] is not None else None,
                        "expedia_rate": float(r["expedia_rate"]) if r["expedia_rate"] is not None else None,
                    }
                )
            history.append(hist_entry)

        # In strict_trip_only mode, current primary_rate reflects ONLY the latest snapshot's Trip.com rate!
        if strict_trip_only and latest_snap_row is not None:
            latest_tr = float(latest_snap_row["trip_rate"]) if (
                latest_snap_row["trip_rate"] is not None and float(latest_snap_row["trip_rate"]) > 0
            ) else None
            if latest_tr is not None:
                primary_rate = latest_tr
                primary_source = "Trip.com"
                primary_is_trip = True
                primary_label = "Trip.com"
                prev_rate = valid_primary_seq[-2] if len(valid_primary_seq) >= 2 else None
                prior_min = min(valid_primary_seq[:-1]) if len(valid_primary_seq) >= 2 else None
            else:
                primary_rate = None
                primary_source = None
                primary_is_trip = False
                primary_label = "Trip.com 暂无报价"
                prev_rate = valid_primary_seq[-1] if valid_primary_seq else None
                prior_min = min(valid_primary_seq) if valid_primary_seq else None
        else:
            primary_rate = latest_primary_meta["primary_rate"]
            primary_source = latest_primary_meta["primary_source"]
            primary_is_trip = latest_primary_meta["primary_is_trip"]
            primary_label = latest_primary_meta["primary_label"]
            prev_rate = valid_primary_seq[-2] if len(valid_primary_seq) >= 2 else None
            prior_min = min(valid_primary_seq[:-1]) if len(valid_primary_seq) >= 2 else None

        min_rate = primary_rate if strict_trip_only else (
            float(latest_valid_row["min_rate"]) if (latest_valid_row and latest_valid_row["min_rate"] is not None) else None
        )
        prev_delta = (primary_rate - prev_rate) if (primary_rate is not None and prev_rate is not None) else None
        hist_min = min(valid_primary_seq) if valid_primary_seq else None
        hist_max = max(valid_primary_seq) if valid_primary_seq else None
        is_new_low = bool(
            primary_rate is not None and prior_min is not None and primary_rate < prior_min
        )
        is_drop_alert = bool(prev_delta is not None and prev_delta <= -drop_threshold)
        is_target_hit = bool(target_price > 0 and primary_rate is not None and primary_rate <= target_price)
        is_new_target_hit = bool(
            is_target_hit and (prev_rate is None or prev_rate > target_price)
        )

        st_info = state_map.get(hid) or {"sold_out_streak": 0, "last_seen_ts": ""}
        so_streak = int(st_info["sold_out_streak"])
        if so_streak <= 0:
            so_status = "ok"
            so_badge = ""
        elif so_streak < swap_threshold:
            so_status = "suspected"
            so_badge = f"⚠️ 疑似满房 ({so_streak}/{swap_threshold})"
        else:
            so_status = "exhausted"
            so_badge = "❌ 已满房（暂无替补）"

        all_rates = []
        if not strict_trip_only and latest_valid_row and latest_valid_row["raw_rates_json"]:
            try:
                all_rates = json.loads(latest_valid_row["raw_rates_json"])
            except Exception:
                all_rates = []
        elif strict_trip_only and primary_rate is not None:
            all_rates = [{"code": "CtripTA", "name": "Trip.com", "rate": primary_rate}]

        item = dict(h)
        item.update(
            {
                "primary_rate": primary_rate,
                "primary_source": primary_source,
                "primary_is_trip": primary_is_trip,
                "primary_label": primary_label,
                "min_rate": min_rate,
                "min_vendor": ("Trip.com" if primary_rate is not None else None) if strict_trip_only else (latest_valid_row["min_vendor"] if latest_valid_row else None),
                "trip_rate": primary_rate if strict_trip_only else (
                    float(latest_valid_row["trip_rate"])
                    if (latest_valid_row and latest_valid_row["trip_rate"] is not None)
                    else None
                ),
                "ota_count": (1 if primary_rate is not None else 0) if strict_trip_only else (int(latest_valid_row["ota_count"]) if latest_valid_row else 0),
                "all_rates": all_rates,
                "prev_rate": prev_rate,
                "prev_delta": prev_delta,
                "hist_min": hist_min,
                "hist_max": hist_max,
                "is_new_low": is_new_low,
                "is_drop_alert": is_drop_alert,
                "is_target_hit": is_target_hit,
                "is_new_target_hit": is_new_target_hit,
                "sold_out_streak": so_streak,
                "sold_out_threshold": swap_threshold,
                "sold_out_status": so_status,
                "sold_out_badge": so_badge,
                "est_tax_inc_night": round(primary_rate * tax_rate) if primary_rate is not None else None,
                "est_3n_pretax": round(primary_rate * nights) if primary_rate is not None else None,
                "est_3n_total": round(primary_rate * tax_rate * nights) if primary_rate is not None else None,
                "history": history,
            }
        )
        if not strict_trip_only:
            item.update(
                {
                    "booking_rate": float(latest_valid_row["booking_rate"])
                    if (latest_valid_row and latest_valid_row["booking_rate"] is not None)
                    else None,
                    "agoda_rate": float(latest_valid_row["agoda_rate"])
                    if (latest_valid_row and latest_valid_row["agoda_rate"] is not None)
                    else None,
                    "expedia_rate": float(latest_valid_row["expedia_rate"])
                    if (latest_valid_row and latest_valid_row["expedia_rate"] is not None)
                    else None,
                }
            )
        hotels_out.append(item)

    latest_snap = snapshots[-1] if snapshots else None
    secrets = resolve_runtime_secrets(cfg)
    trip_live_count = sum(1 for h in hotels_out if h.get("primary_is_trip") and h.get("primary_rate") is not None)
    no_trip_count = len(hotels_out) - trip_live_count
    fallback_count = 0 if strict_trip_only else sum(1 for h in hotels_out if (h.get("primary_rate") is not None and not h.get("primary_is_trip")))
    backups_cfg = cfg.get("backup_hotels") or {}
    busan_backups = backups_cfg.get("busan") or []
    seoul_backups = backups_cfg.get("seoul") or []
    backup_summary = {
        "busan_count": len(busan_backups),
        "seoul_count": len(seoul_backups),
        "busan_names": [b.get("name", "") for b in busan_backups],
        "seoul_names": [b.get("name", "") for b in seoul_backups],
        "threshold": swap_threshold,
    }
    public_cfg: Dict[str, Any] = {
        "strict_trip_only": strict_trip_only,
        "poll_interval_hours": cfg.get("poll_interval_hours", 3),
        "drop_alert_cny": cfg.get("drop_alert_cny", 40),
        "sold_out_swap_threshold": swap_threshold,
        "push_mode": cfg.get("push_mode", "always"),
        "dashboard_url": secrets["dashboard_url"],
        "pushplus_configured": bool(secrets["pushplus_token"]),
        "serverchan_configured": bool(secrets["serverchan_sendkey"]),
        "pushplus_token": secrets["pushplus_token"] if include_secrets else "",
        "pushplus_topic": secrets["pushplus_topic"] if include_secrets else "",
        "serverchan_sendkey": secrets["serverchan_sendkey"] if include_secrets else "",
    }
    return {
        "project_title": cfg.get("project_title") or "2027 韩国冬日选房 & 携程系追价看板",
        "generated_at": now_shanghai().strftime("%Y-%m-%d %H:%M:%S"),
        "snapshot_count": len(snapshots),
        "trip_live_count": trip_live_count,
        "no_trip_count": no_trip_count,
        "fallback_count": fallback_count,
        "latest_snapshot": latest_snap,
        "latest_swaps": latest_swaps,
        "recent_swaps": recent_swaps[:3],
        "backup_summary": backup_summary,
        "snapshots": snapshots,
        "config": public_cfg,
        "hotels": hotels_out,
    }


# ---------------------------------------------------------------------------
# Crisp 1120x1480 Mobile-Friendly Dual Line-Chart PNG Renderer (Pillow 2x AA)
# ---------------------------------------------------------------------------

def _hex_to_rgb(hex_color: str) -> Tuple[int, int, int]:
    h = hex_color.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _blend(c1: Tuple[int, int, int], c2: Tuple[int, int, int], alpha: float) -> Tuple[int, int, int]:
    return (
        int(round(c1[0] * alpha + c2[0] * (1 - alpha))),
        int(round(c1[1] * alpha + c2[1] * (1 - alpha))),
        int(round(c1[2] * alpha + c2[2] * (1 - alpha))),
    )


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = (
        [
            r"C:\Windows\Fonts\msyhbd.ttc",
            r"C:\Windows\Fonts\simhei.ttf",
            r"C:\Windows\Fonts\msyh.ttc",
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
            "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
            "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
            "/usr/share/fonts/truetype/arphic/uming.ttc",
        ]
        if bold
        else [
            r"C:\Windows\Fonts\msyh.ttc",
            r"C:\Windows\Fonts\msyhbd.ttc",
            r"C:\Windows\Fonts\simhei.ttf",
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
            "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
            "/usr/share/fonts/truetype/arphic/uming.ttc",
        ]
    )
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def _nice_axis(min_v: float, max_v: float, target_ticks: int = 5, min_span: float = 80.0) -> Tuple[int, int, List[int]]:
    if (max_v - min_v) < min_span:
        mid = (min_v + max_v) / 2.0
        min_v = max(0.0, mid - min_span / 2.0)
        max_v = min_v + min_span
    span = max_v - min_v
    raw_step = span / max(2, target_ticks)
    mag = 10 ** math.floor(math.log10(max(1.0, raw_step)))
    norm = raw_step / mag
    if norm <= 1:
        step = 1 * mag
    elif norm <= 2:
        step = 2 * mag
    elif norm <= 2.5:
        step = 2.5 * mag
    elif norm <= 5:
        step = 5 * mag
    else:
        step = 10 * mag
    start = max(0, int(math.floor(min_v / step) * step))
    end = int(math.ceil(max_v / step) * step)
    ticks = []
    cur = start
    while cur <= end + 0.001:
        ticks.append(int(round(cur)))
        cur += step
    return start, end, ticks


def _draw_dashed_hline(
    draw: ImageDraw.ImageDraw,
    x0: int,
    x1: int,
    y: int,
    color: Tuple[int, int, int],
    width: int,
    dash: int,
    gap: int,
) -> None:
    x = x0
    while x < x1:
        seg_end = min(x1, x + dash)
        draw.line([(x, y), (seg_end, y)], fill=color, width=width)
        x += dash + gap


def _draw_dashed_vline(
    draw: ImageDraw.ImageDraw,
    x: int,
    y0: int,
    y1: int,
    color: Tuple[int, int, int],
    width: int,
    dash: int,
    gap: int,
) -> None:
    y = y0
    while y < y1:
        seg_end = min(y1, y + dash)
        draw.line([(x, y), (x, seg_end)], fill=color, width=width)
        y += dash + gap


def _draw_dashed_polyline(
    draw: ImageDraw.ImageDraw,
    coords: List[Tuple[int, int]],
    color: Tuple[int, int, int],
    width: int,
    dash: int,
    gap: int,
) -> None:
    """Draw uniform dashed segments across a multi-point polyline."""
    if len(coords) < 2:
        return
    pattern = dash + gap
    carry = 0.0
    for (x0, y0), (x1, y1) in zip(coords[:-1], coords[1:]):
        dx = float(x1 - x0)
        dy = float(y1 - y0)
        seg_len = math.hypot(dx, dy)
        if seg_len < 1e-6:
            continue
        ux, uy = dx / seg_len, dy / seg_len
        pos = 0.0
        while pos < seg_len:
            phase = (carry + pos) % pattern
            if phase < dash:
                step = min(dash - phase, seg_len - pos)
                sx0 = x0 + ux * pos
                sy0 = y0 + uy * pos
                sx1 = x0 + ux * (pos + step)
                sy1 = y0 + uy * (pos + step)
                draw.line([(sx0, sy0), (sx1, sy1)], fill=color, width=width)
                pos += step
            else:
                step = min(pattern - phase, seg_len - pos)
                pos += step
        carry = (carry + seg_len) % pattern


def _text_wh(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont) -> Tuple[int, int]:
    bbox = draw.textbbox((0, 0), text, font=font)
    return bbox[2] - bbox[0], bbox[3] - bbox[1]


def _draw_city_panel(
    draw: ImageDraw.ImageDraw,
    S: int,
    y_top: int,
    panel_h: int,
    city_badge: str,
    badge_color: Tuple[int, int, int],
    title_text: str,
    sub_text: str,
    hotels: List[Dict[str, Any]],
    snapshots: List[Dict[str, Any]],
) -> None:
    card_x0, card_y0 = 28 * S, y_top * S
    card_x1, card_y1 = 1092 * S, (y_top + panel_h) * S
    draw.rounded_rectangle(
        [card_x0, card_y0, card_x1, card_y1],
        radius=20 * S,
        fill=(255, 255, 255),
        outline=(203, 213, 225),
        width=max(2, int(1.5 * S)),
    )

    f_badge = _load_font(14 * S, bold=True)
    f_title = _load_font(20 * S, bold=True)
    f_sub = _load_font(13 * S, bold=False)
    f_axis = _load_font(12 * S, bold=False)
    f_tgt = _load_font(11 * S, bold=True)
    compact = len(hotels) > 4
    f_cname = _load_font((13 if compact else 15) * S, bold=True)
    f_cprice = _load_font((17 if compact else 22) * S, bold=True)
    f_csub = _load_font((10 if compact else 11) * S, bold=False)
    f_cpill = _load_font((10 if compact else 11) * S, bold=True)

    # Top bar inside card
    bw, bh = _text_wh(draw, city_badge, f_badge)
    pill_x0, pill_y0 = 50 * S, (y_top + 20) * S
    pill_x1, pill_y1 = pill_x0 + bw + 24 * S, pill_y0 + 30 * S
    draw.rounded_rectangle([pill_x0, pill_y0, pill_x1, pill_y1], radius=15 * S, fill=badge_color)
    draw.text((pill_x0 + 12 * S, pill_y0 + 5 * S), city_badge, font=f_badge, fill=(255, 255, 255))

    draw.text((pill_x1 + 14 * S, (y_top + 21) * S), title_text, font=f_title, fill=(15, 34, 58))
    draw.text((50 * S, (y_top + 56) * S), sub_text, font=f_sub, fill=(96, 117, 140))

    # Right summary pill (cheapest Trip.com in this city)
    trip_vals = [h["primary_rate"] for h in hotels if h.get("primary_is_trip") and h.get("primary_rate") is not None]
    low_txt = f"Trip.com 最低 ¥{int(round(min(trip_vals)))}/晚" if trip_vals else "Trip.com 暂无报价"
    if low_txt:
        lw, _ = _text_wh(draw, low_txt, f_badge)
        rx1 = 1068 * S
        rx0 = rx1 - lw - 24 * S
        draw.rounded_rectangle(
            [rx0, (y_top + 21) * S, rx1, (y_top + 51) * S],
            radius=15 * S,
            fill=(238, 246, 252),
            outline=(203, 221, 238),
            width=max(1, S),
        )
        draw.text((rx0 + 12 * S, (y_top + 26) * S), low_txt, font=f_badge, fill=(14, 116, 144))

    # Divider
    draw.line([(48 * S, (y_top + 84) * S), (1072 * S, (y_top + 84) * S)], fill=(226, 232, 240), width=max(1, S))

    # Plot area
    px0, py0 = 108 * S, (y_top + 104) * S
    px1, py1 = 760 * S, (y_top + panel_h - 68) * S
    pw, ph = px1 - px0, py1 - py0

    # Soft plot background
    draw.rounded_rectangle(
        [px0 - 2 * S, py0 - 6 * S, px1 + 4 * S, py1 + 4 * S],
        radius=12 * S,
        fill=(250, 252, 255),
        outline=(232, 239, 246),
        width=max(1, S),
    )

    # Y-axis range across all Trip.com history + targets (only for hotels with plotted Trip.com points)
    all_y_vals: List[float] = []
    for h in hotels:
        h_pts = [float(pt["primary_rate"]) for pt in (h.get("history") or []) if pt.get("primary_rate") is not None]
        all_y_vals.extend(h_pts)
        if h_pts and h.get("target_price_cny"):
            all_y_vals.append(float(h["target_price_cny"]))

    raw_min = min(all_y_vals) if all_y_vals else 500.0
    raw_max = max(all_y_vals) if all_y_vals else 1400.0
    pad_v = max(55.0, (raw_max - raw_min) * 0.14)
    y_min, y_max, y_ticks = _nice_axis(max(0.0, raw_min - pad_v), raw_max + pad_v, 5)
    y_span = max(1.0, float(y_max - y_min))

    def y_of(val: float) -> int:
        return int(round(py1 - ((val - y_min) / y_span) * ph))

    # Horizontal gridlines & Y labels
    for tv in y_ticks:
        yy = y_of(float(tv))
        draw.line([(px0, yy), (px1, yy)], fill=(234, 240, 247), width=max(1, S))
        ylbl = f"¥{tv:,}"
        tw, th = _text_wh(draw, ylbl, f_axis)
        draw.text((px0 - 12 * S - tw, yy - th // 2 - S), ylbl, font=f_axis, fill=(100, 116, 139))

    # Dashed target lines (only for hotels with plotted Trip.com points)
    tgt_groups: List[Dict[str, Any]] = []
    for h in hotels:
        tv = h.get("target_price_cny")
        has_trip_pts = any(pt.get("primary_rate") is not None for pt in (h.get("history") or []))
        if not tv or not has_trip_pts:
            continue
        yy = y_of(float(tv))
        found = None
        for g in tgt_groups:
            if abs(g["y"] - yy) < 16 * S:
                found = g
                break
        short = h["name"].split(" ")[0]
        if found:
            found["names"].append(short)
            found["tvs"].append(int(round(tv)))
            found["y"] = int(round((found["y"] + yy) / 2))
            found["live_rates"].append(h.get("primary_rate"))
        else:
            tgt_groups.append(
                {
                    "y": yy,
                    "tvs": [int(round(tv))],
                    "rgb": _hex_to_rgb(h["color"]),
                    "names": [short],
                    "live_rates": [h.get("primary_rate")],
                }
            )

    for g in tgt_groups:
        soft_col = _blend(g["rgb"], (255, 255, 255), 0.36)
        _draw_dashed_hline(draw, px0 + 4 * S, px1 - 4 * S, g["y"], soft_col, width=max(1, int(1.2 * S)), dash=5 * S, gap=5 * S)

    n_snaps = len(snapshots)
    snap_idx_map = {s["id"]: i for i, s in enumerate(snapshots)}

    def x_of(idx: int) -> int:
        if n_snaps <= 1:
            return px0 + int(pw * 0.64)
        return px0 + 28 * S + int(round((idx / (n_snaps - 1)) * (pw - 52 * S)))

    # Day-1 baseline guidance
    if n_snaps <= 1:
        xm = x_of(0)
        _draw_dashed_vline(draw, xm, py0 + 30 * S, py1 - 6 * S, (195, 211, 228), width=max(1, S), dash=5 * S, gap=5 * S)
        btxt = "首日实时基准 · 每 3 小时自动延展曲线"
        btw, bth = _text_wh(draw, btxt, f_tgt)
        bx0 = xm - btw // 2 - 12 * S
        by0 = py0 + 4 * S
        draw.rounded_rectangle(
            [bx0, by0, bx0 + btw + 24 * S, by0 + bth + 10 * S],
            radius=11 * S,
            fill=(239, 246, 255),
            outline=(191, 219, 254),
            width=max(1, S),
        )
        draw.text((bx0 + 12 * S, by0 + 4 * S), btxt, font=f_tgt, fill=(29, 78, 216))

    # Plot series: PURE SOLID Trip.com curves only (skip hotels without Trip.com points)
    last_anchors: Dict[str, Tuple[int, int]] = {}
    day1_occupied_y: List[int] = []

    for h in hotels:
        rgb = _hex_to_rgb(h["color"])
        pts: List[Tuple[int, int, float]] = []
        for pt in h.get("history") or []:
            pr = pt.get("primary_rate")
            if pr is None:
                continue
            sid = pt["snapshot_id"]
            if sid not in snap_idx_map:
                continue
            pts.append((x_of(snap_idx_map[sid]), y_of(float(pr)), float(pr)))

        if not pts:
            continue

        if len(pts) == 1:
            px, py, _ = pts[0]
            dx = 0
            if n_snaps <= 1 and any(abs(oy - py) < 11 * S for oy in day1_occupied_y):
                dx = (-10 if len(day1_occupied_y) % 2 == 1 else 10) * S
            day1_occupied_y.append(py)
            dot_x = px + dx
            if n_snaps <= 1:
                soft_line = _blend(rgb, (255, 255, 255), 0.40)
                _draw_dashed_hline(draw, px0 + 14 * S, dot_x - 8 * S, py, soft_line, width=max(1, int(2 * S)), dash=4 * S, gap=4 * S)
            halo_col = _blend(rgb, (255, 255, 255), 0.22)
            draw.ellipse([dot_x - 12 * S, py - 12 * S, dot_x + 12 * S, py + 12 * S], fill=halo_col)
            draw.ellipse([dot_x - 7 * S, py - 7 * S, dot_x + 7 * S, py + 7 * S], fill=rgb, outline=(255, 255, 255), width=int(2.4 * S))
            last_anchors[h["id"]] = (dot_x, py)
        else:
            coords = [(p[0], p[1]) for p in pts]
            draw.line(coords, fill=rgb, width=max(2, int(3.2 * S)), joint="curve")
            show_all = len(coords) <= 24
            for i, (cx, cy) in enumerate(coords):
                is_last = i == len(coords) - 1
                if show_all or is_last:
                    r = (6.5 if is_last else 3.8) * S
                    draw.ellipse(
                        [cx - r, cy - r, cx + r, cy + r],
                        fill=rgb,
                        outline=(255, 255, 255),
                        width=int((2.2 if is_last else 1.4) * S),
                    )
            last_anchors[h["id"]] = coords[-1]

    # Draw target label pills ON TOP of horizontal traces (skip noisy target pills when >5 hotels)
    if len(hotels) <= 5:
        for g in tgt_groups:
            uniq_tvs = sorted(set(g["tvs"]))
            tv_txt = f"¥{uniq_tvs[0]}" if len(uniq_tvs) == 1 else f"¥{uniq_tvs[0]}-{uniq_tvs[-1]}"
            lbl = f"目标 {tv_txt}" + (f" ({'/'.join(g['names'])})" if len(g["names"]) > 1 else "")
            tw, th = _text_wh(draw, lbl, f_tgt)
            bx0 = px0 + 8 * S
            valid_live = [float(v) for v in g.get("live_rates", []) if v is not None]
            place_below = bool(valid_live and min(valid_live) >= max(uniq_tvs))
            by0 = (g["y"] + 4 * S) if place_below else (g["y"] - th - 6 * S)
            if by0 + th + 6 * S > py1:
                by0 = g["y"] - th - 6 * S
            if by0 < py0:
                by0 = g["y"] + 4 * S
            draw.rounded_rectangle(
                [bx0, by0, bx0 + tw + 10 * S, by0 + th + 5 * S],
                radius=5 * S,
                fill=(255, 255, 255),
            )
            draw.text((bx0 + 5 * S, by0 + S), lbl, font=f_tgt, fill=_blend(g["rgb"], (30, 41, 59), 0.78))

    # X-axis labels
    if n_snaps > 0:
        max_ticks = 5
        step = max(1, math.ceil(n_snaps / max_ticks))
        idxs = list(range(0, n_snaps, step))
        if idxs[-1] != n_snaps - 1:
            idxs.append(n_snaps - 1)
        for i in idxs:
            xx = x_of(i)
            lbl = snapshots[i]["label"]
            tw, _ = _text_wh(draw, lbl, f_axis)
            draw.text((xx - tw // 2, py1 + 12 * S), lbl, font=f_axis, fill=(100, 116, 139))

    draw.text(
        (48 * S, (y_top + panel_h - 32) * S),
        "单位: CNY 税前均价/晚 · 仅追踪海外 Trip.com 实时报价（绝不混其他平台）· 点击看板直达国内携程双床房",
        font=f_csub,
        fill=(100, 118, 140),
    )

    # Right-side stacked summary cards (Trip.com live sorted DESC, then Trip.com暂无 cleanly at bottom)
    sorted_hotels = sorted(
        hotels,
        key=lambda x: (0 if x.get("primary_rate") is not None else 1, -(x["primary_rate"] if x.get("primary_rate") is not None else -1)),
    )
    lane_x0 = 794 * S
    lane_x1 = 1068 * S
    n_cards = max(1, len(sorted_hotels))
    card_gap = (7 if compact else 12) * S
    avail_h = ph
    card_h = min(96 * S, (avail_h - card_gap * (n_cards - 1)) // n_cards)
    lane_y_start = py0

    for idx, h in enumerate(sorted_hotels):
        rgb = _hex_to_rgb(h["color"])
        has_price = h.get("primary_rate") is not None
        bar_rgb = rgb if has_price else (148, 163, 184)
        cy0 = lane_y_start + idx * (card_h + card_gap)
        cy1 = cy0 + card_h
        cy_mid = (cy0 + cy1) // 2

        if has_price and h["id"] in last_anchors:
            ax, ay = last_anchors[h["id"]]
            mid_x = px1 + (8 + (idx % 6) * 3) * S
            leader_col = _blend(rgb, (255, 255, 255), 0.50)
            draw.line([(ax + 8 * S, ay), (mid_x, ay), (mid_x, cy_mid), (lane_x0 - 2 * S, cy_mid)], fill=leader_col, width=max(1, int(1.4 * S)))
            draw.ellipse([lane_x0 - 5 * S, cy_mid - 3 * S, lane_x0 + 1 * S, cy_mid + 3 * S], fill=rgb)

        card_bg = (248, 250, 253) if has_price else (245, 247, 250)
        card_outline = (203, 213, 225)
        draw.rounded_rectangle(
            [lane_x0, cy0, lane_x1, cy1],
            radius=10 * S,
            fill=card_bg,
            outline=card_outline,
            width=max(1, S),
        )
        draw.rounded_rectangle([lane_x0, cy0, lane_x0 + 6 * S, cy1], radius=4 * S, fill=bar_rgb)

        delta = h.get("prev_delta")
        if not has_price:
            d_txt = "暂无"
            d_bg = (226, 232, 240)
            d_fg = (100, 116, 139)
        elif delta is None:
            d_txt = "新入"
            d_bg = (232, 239, 246)
            d_fg = (71, 85, 105)
        elif round(delta) < 0:
            d_txt = f"-¥{abs(int(round(delta)))}"
            d_bg = (220, 252, 231)
            d_fg = (5, 122, 85)
        elif round(delta) > 0:
            d_txt = f"+¥{int(round(delta))}"
            d_bg = (254, 226, 226)
            d_fg = (185, 28, 28)
        else:
            d_txt = "持平"
            d_bg = (232, 239, 246)
            d_fg = (71, 85, 105)

        dtw, dth = _text_wh(draw, d_txt, f_cpill)
        dp_x1 = lane_x1 - 8 * S
        dp_x0 = dp_x1 - dtw - 12 * S

        pr = h.get("primary_rate")
        price_str = f"¥{int(round(pr)):,}" if pr is not None else "--"
        tot3 = h.get("est_3n_total")
        sub_col = (51, 65, 85) if has_price else (100, 116, 139)

        if compact:
            draw.text((lane_x0 + 13 * S, cy0 + 7 * S), h["name"], font=f_cname, fill=(15, 34, 58) if has_price else (100, 116, 139))
            dp_y0 = cy0 + 7 * S
            draw.rounded_rectangle([dp_x0, dp_y0, dp_x1, dp_y0 + dth + 6 * S], radius=7 * S, fill=d_bg)
            draw.text((dp_x0 + 6 * S, dp_y0 + 2 * S), d_txt, font=f_cpill, fill=d_fg)

            if has_price:
                draw.text((lane_x0 + 13 * S, cy0 + 29 * S), price_str, font=f_cprice, fill=rgb)
                pw_txt, _ = _text_wh(draw, price_str, f_cprice)
                draw.text((lane_x0 + 16 * S + pw_txt, cy0 + 36 * S), "/晚", font=f_csub, fill=(100, 116, 139))
                r_sub = f"3晚含税¥{tot3:,}·Trip.com" if tot3 is not None else "Trip.com"
                rsw, _ = _text_wh(draw, r_sub, f_csub)
                draw.text((lane_x1 - 8 * S - rsw, cy0 + 36 * S), r_sub, font=f_csub, fill=sub_col)
            else:
                draw.text((lane_x0 + 13 * S, cy0 + 34 * S), "Trip.com 暂无报价 · 请点携程直查", font=f_csub, fill=(100, 116, 139))
        else:
            draw.text((lane_x0 + 15 * S, cy0 + 10 * S), h["name"], font=f_cname, fill=(15, 34, 58) if has_price else (100, 116, 139))
            dp_y0 = cy0 + 10 * S
            draw.rounded_rectangle([dp_x0, dp_y0, dp_x1, dp_y0 + dth + 8 * S], radius=8 * S, fill=d_bg)
            draw.text((dp_x0 + 7 * S, dp_y0 + 3 * S), d_txt, font=f_cpill, fill=d_fg)

            draw.text((lane_x0 + 15 * S, cy0 + 35 * S), price_str, font=f_cprice, fill=rgb if has_price else (148, 163, 184))
            if has_price:
                pw_txt, _ = _text_wh(draw, price_str, f_cprice)
                draw.text((lane_x0 + 19 * S + pw_txt, cy0 + 46 * S), "/晚税前", font=f_csub, fill=(100, 116, 139))
            tgt_val = h.get("target_price_cny") or 0
            tgt_txt = f"达标≤¥{int(tgt_val)}" if h.get("is_target_hit") else f"目标 ¥{int(tgt_val)}"
            tgt_col = (5, 150, 105) if h.get("is_target_hit") else (100, 116, 139)
            ttw, _ = _text_wh(draw, tgt_txt, f_cpill)
            draw.text((lane_x1 - 10 * S - ttw, cy0 + 46 * S), tgt_txt, font=f_cpill, fill=tgt_col)

            tax_n = h.get("est_tax_inc_night")
            sub_line = (
                f"含税¥{tax_n:,} · 3晚¥{tot3:,} · Trip.com"
                if (tax_n is not None and tot3 is not None)
                else "Trip.com 暂无报价 · 请点携程直查"
            )
            draw.text((lane_x0 + 15 * S, cy0 + 71 * S), sub_line, font=f_csub, fill=sub_col)


def render_chart_png(payload: Dict[str, Any], out_path: Path) -> None:
    S = 2  # 2x supersampling for crisp anti-aliased lines & text
    hotels = payload.get("hotels") or []
    snapshots = payload.get("snapshots") or []
    busan_hotels = [h for h in hotels if h["city"] == "busan"]
    seoul_hotels = [h for h in hotels if h["city"] == "seoul"]

    max_city_n = max(len(busan_hotels), len(seoul_hotels), 4)
    panel_h = 748 if max_city_n > 4 else 592
    y_busan = 172
    y_seoul = y_busan + panel_h + 22
    y_foot = y_seoul + panel_h + 18
    total_h = y_foot + 82

    W, H = 1120 * S, total_h * S
    img = Image.new("RGB", (W, H), (230, 235, 241))
    draw = ImageDraw.Draw(img)

    # Header card (y: 24..152)
    draw.rounded_rectangle(
        [28 * S, 24 * S, 1092 * S, 152 * S],
        radius=20 * S,
        fill=(15, 34, 58),
    )
    draw.rounded_rectangle(
        [28 * S, 24 * S, 36 * S, 152 * S],
        radius=4 * S,
        fill=(56, 189, 248),
    )

    f_kicker = _load_font(12 * S, bold=True)
    f_h1 = _load_font(27 * S, bold=True)
    f_hsub = _load_font(14 * S, bold=False)
    f_stat_b = _load_font(14 * S, bold=True)
    f_stat_s = _load_font(12 * S, bold=False)

    draw.text((56 * S, 40 * S), f"2027 KOREA WINTER · {len(hotels)} HOTELS · STRICT TRIP.COM ONLY", font=f_kicker, fill=(125, 211, 252))
    draw.text((56 * S, 62 * S), f"2027 韩国冬日 {len(hotels)} 家酒店 3h Trip.com 折线追踪", font=f_h1, fill=(255, 255, 255))
    draw.text(
        (56 * S, 107 * S),
        "仅追踪海外 Trip.com 实时税前均价（绝不混其他平台）· 点击直达国内携程双床房",
        font=f_hsub,
        fill=(186, 208, 232),
    )

    # Right header status panel
    draw.rounded_rectangle(
        [776 * S, 42 * S, 1068 * S, 134 * S],
        radius=14 * S,
        fill=(24, 50, 82),
        outline=(45, 82, 124),
        width=max(1, S),
    )
    latest = payload.get("latest_snapshot") or {}
    upd_txt = (latest.get("fetched_at") or payload.get("generated_at") or "--")[:16]
    tc = len(hotels)
    snaps_cnt = payload.get("snapshot_count", 0)
    trip_cnt = payload.get("trip_live_count", 0)
    no_trip_cnt = max(0, tc - trip_cnt)

    draw.text((796 * S, 52 * S), f"更新: {upd_txt}", font=f_stat_b, fill=(241, 245, 249))
    draw.text((796 * S, 78 * S), f"北京时间 · 第 {snaps_cnt} 次巡检 (每3h)", font=f_stat_s, fill=(156, 186, 219))
    ok_col = (52, 211, 153) if trip_cnt > 0 else (251, 191, 36)
    draw.ellipse([796 * S, 106 * S, 806 * S, 116 * S], fill=ok_col)
    draw.text((814 * S, 102 * S), f"Trip.com 有价 {trip_cnt}/{tc} · {no_trip_cnt} 家暂无", font=f_stat_b, fill=ok_col)

    _draw_city_panel(
        draw=draw,
        S=S,
        y_top=y_busan,
        panel_h=panel_h,
        city_badge=f"釜山 · 海云台（{len(busan_hotels)}家）",
        badge_color=(15, 76, 107),
        title_text="2027/01/24 → 01/27（3 晚）",
        sub_text="精选海云台与东海岸新装候选 · 按各酒店实际税率（+10% / +21%）估算 3 晚含税总价",
        hotels=busan_hotels,
        snapshots=snapshots,
    )

    _draw_city_panel(
        draw=draw,
        S=S,
        y_top=y_seoul,
        panel_h=panel_h,
        city_badge=f"首尔 · 精选（{len(seoul_hotels)}家）",
        badge_color=(49, 46, 129),
        title_text="2027/01/27 → 01/30（3 晚）",
        sub_text="精选明洞 / 江南 / 汝矣岛 / 圣水线新装候选 · 按各酒店实际税率估算 3 晚含税总价",
        hotels=seoul_hotels,
        snapshots=snapshots,
    )

    # Footer strip
    draw.rounded_rectangle(
        [28 * S, y_foot * S, 1092 * S, (y_foot + 64) * S],
        radius=14 * S,
        fill=(218, 227, 238),
    )
    f_fb = _load_font(12 * S, bold=True)
    f_fr = _load_font(11 * S, bold=False)
    draw.text(
        (48 * S, (y_foot + 11) * S),
        "说明：仅追踪海外 Trip.com 实时税前均价（绝不混其他平台，暂无报价酒店标示「暂无」）；点看板卡片一键直达国内携程双床房。",
        font=f_fb,
        fill=(30, 58, 95),
    )
    draw.text(
        (48 * S, (y_foot + 36) * S),
        "每 3 小时自动巡检 (00:05 / 03:05 / 06:05 / 09:05 / 12:05 / 15:05 / 18:05 / 21:05 北京时间) · 数据源 data.xotelo.com",
        font=f_fr,
        fill=(71, 85, 105),
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    final_img = img.resize((1120, total_h), Image.Resampling.LANCZOS)
    final_img.save(out_path, format="PNG", optimize=True)


def _deoverlap_positions(items: List[Dict[str, Any]], min_gap: int, y_lo: int, y_hi: int) -> None:
    """Adjust 'ly' vertically in-place so right-edge labels never overlap."""
    if not items:
        return
    items.sort(key=lambda x: x["y"])
    for it in items:
        it["ly"] = max(y_lo, min(y_hi, it["y"]))
    for _ in range(8):
        for i in range(1, len(items)):
            diff = items[i]["ly"] - items[i - 1]["ly"]
            if diff < min_gap:
                shift = (min_gap - diff) / 2.0
                items[i - 1]["ly"] -= shift
                items[i]["ly"] += shift
        for it in items:
            it["ly"] = max(y_lo, min(y_hi, it["ly"]))
        # Forward & backward clamp passes
        for i in range(1, len(items)):
            if items[i]["ly"] - items[i - 1]["ly"] < min_gap:
                items[i]["ly"] = min(y_hi, items[i - 1]["ly"] + min_gap)
        for i in range(len(items) - 2, -1, -1):
            if items[i + 1]["ly"] - items[i]["ly"] < min_gap:
                items[i]["ly"] = max(y_lo, items[i + 1]["ly"] - min_gap)


def _draw_mobile_city_chart(
    draw: ImageDraw.ImageDraw,
    S: int,
    y_top: int,
    panel_h: int,
    city_badge: str,
    header_color: Tuple[int, int, int],
    date_span: str,
    hotels: List[Dict[str, Any]],
    snapshots: List[Dict[str, Any]],
) -> None:
    """Draws a crisp iPhone-first 868x676 8-line chart panel with bold city banner, 2x4 legend & zero-overlap price pills."""
    cx0, cy0, cx1, cy1 = 16 * S, y_top * S, 884 * S, (y_top + panel_h) * S
    draw.rounded_rectangle([cx0, cy0, cx1, cy1], radius=16 * S, fill=(255, 255, 255), outline=(203, 213, 225), width=max(2, int(1.5 * S)))

    f_hdr = _load_font(18 * S, bold=True)
    f_date = _load_font(14 * S, bold=True)
    f_unit = _load_font(12 * S, bold=False)
    f_leg = _load_font(13 * S, bold=True)
    f_leg_ref = _load_font(11 * S, bold=False)
    f_axis = _load_font(12 * S, bold=True)
    f_pill = _load_font(13 * S, bold=True)

    # Bold full-width colored city header bar inside panel
    hdr_h = 48 * S
    draw.rounded_rectangle([cx0, cy0, cx1, cy0 + hdr_h], radius=16 * S, fill=header_color)
    draw.rectangle([cx0, cy0 + hdr_h - 16 * S, cx1, cy0 + hdr_h], fill=header_color)
    hdr_title = f"{city_badge}（{len(hotels)}家）"
    draw.text((34 * S, cy0 + 12 * S), hdr_title, font=f_hdr, fill=(255, 255, 255))
    hw, _ = _text_wh(draw, hdr_title, f_hdr)
    draw.text((34 * S + hw + 14 * S, cy0 + 16 * S), date_span, font=f_date, fill=(219, 234, 254))

    unit_txt = "税前均价/晚 (CNY)"
    uw, _ = _text_wh(draw, unit_txt, f_unit)
    draw.text((866 * S - uw, cy0 + 17 * S), unit_txt, font=f_unit, fill=(203, 213, 225))

    # 2x4 Legend grid (Trip.com live solid lines first, then Trip.com暂无 cleanly muted)
    sorted_leg = sorted(
        hotels,
        key=lambda x: (0 if x.get("primary_rate") is not None else 1, -(x["primary_rate"] if x.get("primary_rate") is not None else -1)),
    )
    n_rows = max(2, math.ceil(len(sorted_leg) / 2))
    row_step = 27 if n_rows >= 4 else 30
    leg_y0 = y_top + 58
    for i, h in enumerate(sorted_leg):
        col = i % 2
        row = i // 2
        lx = (32 if col == 0 else 458) * S
        ly = (leg_y0 + row * row_step) * S
        rgb = _hex_to_rgb(h["color"])
        pr = h.get("primary_rate")
        has_price = pr is not None
        sw_y = ly + 9 * S
        if has_price:
            draw.line([(lx, sw_y), (lx + 22 * S, sw_y)], fill=rgb, width=max(2, int(3.4 * S)))
        else:
            draw.ellipse([lx + 7 * S, sw_y - 4 * S, lx + 15 * S, sw_y + 4 * S], fill=(148, 163, 184))
        name_x = lx + 28 * S
        draw.text((name_x, ly), h["name"], font=f_leg, fill=(15, 34, 58) if has_price else (100, 116, 139))
        nw, _ = _text_wh(draw, h["name"], f_leg)
        if has_price:
            p_txt = f"¥{int(round(pr)):,}"
            draw.text((name_x + nw + 7 * S, ly), p_txt, font=f_leg, fill=rgb)
        else:
            draw.text((name_x + nw + 7 * S, ly + 2 * S), "Trip.com暂无", font=f_leg_ref, fill=(148, 163, 184))

    # Plot rectangle (keep latest up to 24 snapshots so curves stay clean)
    recent_snaps = snapshots[-24:]
    n_snaps = len(recent_snaps)
    snap_idx_map = {s["id"]: i for i, s in enumerate(recent_snaps)}

    plot_top_px = leg_y0 + n_rows * row_step + 14
    px0, py0 = 88 * S, plot_top_px * S
    px1, py1 = 766 * S, (y_top + panel_h - 48) * S
    pw, ph = px1 - px0, py1 - py0

    draw.rounded_rectangle(
        [px0 - 2 * S, py0 - 6 * S, px1 + 4 * S, py1 + 4 * S],
        radius=12 * S,
        fill=(250, 252, 255),
        outline=(226, 232, 240),
        width=max(1, S),
    )

    all_y_vals: List[float] = []
    for h in hotels:
        h_pts = [
            float(pt["primary_rate"])
            for pt in (h.get("history") or [])
            if pt["snapshot_id"] in snap_idx_map and pt.get("primary_rate") is not None
        ]
        all_y_vals.extend(h_pts)
        if h_pts and h.get("target_price_cny"):
            all_y_vals.append(float(h["target_price_cny"]))

    raw_min = min(all_y_vals) if all_y_vals else 500.0
    raw_max = max(all_y_vals) if all_y_vals else 1600.0
    if (raw_max - raw_min) < 80.0:
        mid = (raw_min + raw_max) / 2.0
        raw_min = max(0.0, mid - 45.0)
        raw_max = raw_min + 90.0
    pad_v = max(25.0, (raw_max - raw_min) * 0.11)
    y_min, y_max, y_ticks = _nice_axis(max(0.0, raw_min - pad_v), raw_max + pad_v, target_ticks=6, min_span=80.0)
    y_span = max(1.0, float(y_max - y_min))

    def y_of(val: float) -> int:
        return int(round(py1 - ((val - y_min) / y_span) * ph))

    def x_of(idx: int) -> int:
        if n_snaps <= 1:
            return px0 + int(pw * 0.62)
        return px0 + 22 * S + int(round((idx / (n_snaps - 1)) * (pw - 42 * S)))

    # Horizontal gridlines & Y ticks
    for tv in y_ticks:
        yy = y_of(float(tv))
        draw.line([(px0, yy), (px1, yy)], fill=(232, 239, 246), width=max(1, S))
        ylbl = f"¥{tv:,}"
        tw, th = _text_wh(draw, ylbl, f_axis)
        draw.text((px0 - 10 * S - tw, yy - th // 2 - S), ylbl, font=f_axis, fill=(100, 116, 139))

    # Very subtle target horizontal reference lines (only for hotels with plotted Trip.com points)
    for h in hotels:
        tv = h.get("target_price_cny")
        has_pts = any(pt["snapshot_id"] in snap_idx_map and pt.get("primary_rate") is not None for pt in (h.get("history") or []))
        if tv and has_pts:
            yy = y_of(float(tv))
            soft_col = _blend(_hex_to_rgb(h["color"]), (255, 255, 255), 0.22)
            _draw_dashed_hline(draw, px0 + 4 * S, px1 - 4 * S, yy, soft_col, width=max(1, S), dash=5 * S, gap=6 * S)

    # Plot PURE SOLID Trip.com curves + collect right-edge price endpoints
    endpoints: List[Dict[str, Any]] = []
    for h in hotels:
        rgb = _hex_to_rgb(h["color"])
        pts: List[Tuple[int, int, float]] = []
        for pt in h.get("history") or []:
            pr = pt.get("primary_rate")
            sid = pt["snapshot_id"]
            if pr is None or sid not in snap_idx_map:
                continue
            pts.append((x_of(snap_idx_map[sid]), y_of(float(pr)), float(pr)))
        if not pts:
            continue

        coords = [(p[0], p[1]) for p in pts]
        if len(coords) >= 2:
            draw.line(coords, fill=rgb, width=max(2, int(3.5 * S)), joint="curve")
        else:
            cx_dot, cy_dot = coords[0]
            halo_col = _blend(rgb, (255, 255, 255), 0.22)
            draw.ellipse([cx_dot - 10 * S, cy_dot - 10 * S, cx_dot + 10 * S, cy_dot + 10 * S], fill=halo_col)

        show_all = len(coords) <= 16
        for i, (cx, cy) in enumerate(coords):
            is_last = i == len(coords) - 1
            if show_all or is_last:
                r = (6.2 if is_last else 3.6) * S
                draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=rgb, outline=(255, 255, 255), width=int((2.2 if is_last else 1.4) * S))

        last_x, last_y, last_val = pts[-1]
        endpoints.append({"x": last_x, "y": last_y, "val": last_val, "rgb": rgb})

    # De-overlapped right-edge endpoint price pills (generous min_gap=30*S guarantees 0 overlap across 8 lines!)
    _deoverlap_positions(endpoints, min_gap=30 * S, y_lo=py0 + 12 * S, y_hi=py1 - 12 * S)
    for ep in endpoints:
        ly = int(round(ep["ly"]))
        rgb = ep["rgb"]
        leader_col = _blend(rgb, (255, 255, 255), 0.52)
        draw.line([(ep["x"] + 7 * S, ep["y"]), (778 * S, ly)], fill=leader_col, width=max(1, int(1.4 * S)))
        ptxt = f"¥{int(round(ep['val'])):,}"
        tw, th = _text_wh(draw, ptxt, f_pill)
        bx0 = 778 * S
        bx1 = min(874 * S, bx0 + tw + 14 * S)
        by0 = ly - th // 2 - 4 * S
        by1 = ly + th // 2 + 5 * S
        pill_bg = _blend(rgb, (255, 255, 255), 0.13)
        pill_out = _blend(rgb, (255, 255, 255), 0.50)
        draw.rounded_rectangle([bx0, by0, bx1, by1], radius=7 * S, fill=pill_bg, outline=pill_out, width=max(1, S))
        draw.text((bx0 + 7 * S, by0 + 3 * S), ptxt, font=f_pill, fill=rgb)

    # Bottom X-axis timestamps (up to 4 cleanly spaced mobile labels)
    if n_snaps > 0:
        max_ticks = 4
        if n_snaps <= max_ticks:
            idxs = list(range(n_snaps))
        else:
            idxs = sorted(set(int(round(i * (n_snaps - 1) / (max_ticks - 1))) for i in range(max_ticks)))
        for i in idxs:
            xx = x_of(i)
            lbl = recent_snaps[i]["label"]
            tw, _ = _text_wh(draw, lbl, f_axis)
            draw.text((xx - tw // 2, py1 + 14 * S), lbl, font=f_axis, fill=(100, 116, 139))


def render_wechat_chart_png(payload: Dict[str, Any], out_path: Path) -> None:
    """Renders crisp iPhone-first 900x1420 dual 8-line chart PNG for WeChat PushPlus."""
    S = 2
    W, H = 900 * S, 1420 * S
    img = Image.new("RGB", (W, H), (230, 235, 241))
    draw = ImageDraw.Draw(img)

    hotels = payload.get("hotels") or []
    snapshots = payload.get("snapshots") or []
    busan = [h for h in hotels if h["city"] == "busan"]
    seoul = [h for h in hotels if h["city"] == "seoul"]

    _draw_mobile_city_chart(draw, S, 14, 676, "釜山 · 海云台", (15, 76, 107), "1/24–01/27 · 3晚", busan, snapshots)
    _draw_mobile_city_chart(draw, S, 706, 676, "首尔 · 精选", (49, 46, 129), "1/27–01/30 · 3晚", seoul, snapshots)

    latest = payload.get("latest_snapshot") or {}
    upd = (latest.get("fetched_at") or payload.get("generated_at") or "--")[5:16]
    f_foot = _load_font(12 * S, bold=False)
    foot_txt = f"仅追踪海外 Trip.com 实时税前均价（绝不混其他平台）· 浅横虚线 = 目标价 · 更新 {upd}"
    fw, _ = _text_wh(draw, foot_txt, f_foot)
    draw.text(((W - fw) // 2, 1393 * S), foot_txt, font=f_foot, fill=(71, 85, 105))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    final_img = img.resize((900, 1420), Image.Resampling.LANCZOS)
    final_img.save(out_path, format="PNG", optimize=True)


# ---------------------------------------------------------------------------
# PushPlus-Safe WeChat HTML Card & ServerChan Markdown Builder
# Verified PushPlus constraints:
#   - Free/verified user content limit: 20,000 chars; title limit: 100 chars
#   - Strips <svg>, <style>, <script>, <iframe>; avoid Base64 bloat
#   - Use pure HTML tables + divs + simple inline style="..." only!
# ---------------------------------------------------------------------------

def build_wechat_title(payload: Dict[str, Any], is_test: bool = False) -> str:
    hotels = payload.get("hotels") or []
    latest_swaps = payload.get("latest_swaps") or []
    hits = [h["name"] for h in hotels if h.get("is_target_hit")]
    drops = [
        f"{h['name']}-¥{abs(int(round(h['prev_delta'])))}"
        for h in hotels
        if h.get("is_drop_alert") and h.get("prev_delta") is not None
    ]
    prefix = "[测试] " if is_test else ""
    if latest_swaps:
        sw = latest_swaps[0]
        title = f"{prefix}🔄 满房自动替换: {sw['old_hotel_name']}→{sw['new_hotel_name']}"
    elif drops:
        title = f"{prefix}Trip.com降价提醒: {' / '.join(drops[:2])}"
    elif hits:
        title = f"{prefix}Trip.com达标提醒: {' / '.join(hits[:2])}"
    else:
        b_min = min((h["primary_rate"] for h in hotels if h["city"] == "busan" and h.get("primary_rate")), default=None)
        s_min = min((h["primary_rate"] for h in hotels if h["city"] == "seoul" and h.get("primary_rate")), default=None)
        b_s = f"釜山¥{int(round(b_min))}" if b_min else "釜山待更新"
        s_s = f"首尔¥{int(round(s_min))}" if s_min else "首尔待更新"
        title = f"{prefix}韩国酒店3h Trip.com行情 · {b_s} / {s_s}"
    return title[:92]


def _rgb_to_hex(rgb: Tuple[int, int, int]) -> str:
    return f"#{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x}"


def _render_wechat_city_block(
    city_label: str,
    date_label: str,
    banner_bg: str,
    hotels: List[Dict[str, Any]],
    with_top_sep: bool = False,
) -> str:
    """Bold colored city banner + crisp 1.5px #CBD5E1 separated white hotel cards (strict Trip.com prices + domestic Ctrip links)."""
    cards_html = []
    for h in sorted(hotels, key=lambda x: x["primary_rate"] if x.get("primary_rate") is not None else 9e9):
        pr = h.get("primary_rate")
        has_price = pr is not None
        color = h["color"]
        top_bar_col = color if has_price else "#94A3B8"
        tagline = h.get("wechat_tagline") or h.get("highlight_title") or ""
        tot3 = h.get("est_3n_total")

        delta = h.get("prev_delta")
        d_int = int(round(delta)) if delta is not None else 0
        so_badge = h.get("sold_out_badge") or ""
        if so_badge:
            so_bg = "#fee2e2" if h.get("sold_out_status") == "exhausted" else "#fef3c7"
            so_fg = "#991b1b" if h.get("sold_out_status") == "exhausted" else "#92400e"
            d_badge = f'<b style="background:{so_bg};color:{so_fg};padding:1px 4px;border-radius:4px">{html_lib.escape(so_badge)}</b> '
        elif has_price and d_int < 0 and h.get("is_target_hit"):
            d_badge = f'<b style="background:#dcfce7;color:#047857;padding:1px 4px;border-radius:4px">↓¥{abs(d_int)}达标</b> '
        elif has_price and d_int < 0:
            d_badge = f'<b style="background:#dcfce7;color:#047857;padding:1px 4px;border-radius:4px">↓¥{abs(d_int)}</b> '
        elif has_price and d_int > 0:
            d_badge = f'<b style="background:#fee2e2;color:#b91c1c;padding:1px 4px;border-radius:4px">↑¥{d_int}</b> '
        elif has_price and h.get("is_target_hit"):
            d_badge = '<b style="background:#dcfce7;color:#047857;padding:1px 4px;border-radius:4px">达标</b> '
        else:
            d_badge = ""

        priv_short = h.get("wechat_privacy") or ("⚠️磨砂门" if h.get("privacy_warn") else "实墙")
        if h.get("privacy_warn"):
            priv_html = f' <small style="background:#fef3c7;color:#92400e;padding:1px 4px;border-radius:4px"><b>{html_lib.escape(priv_short)}</b></small>'
        else:
            priv_html = f' <small style="background:#ecfdf5;color:#065f46;padding:1px 4px;border-radius:4px"><b>{html_lib.escape(priv_short)}</b></small>'

        urls = h.get("twin_booking_urls") or {}
        ctrip_m = urls.get("ctrip_mobile") or urls.get("ctrip_pc") or "#"
        if has_price:
            price_html = f'{d_badge}<b style="font-size:14.5px;color:{color}">¥{int(round(pr)):,}</b><small style="color:#64748b">/晚</small>'
            left_foot = f"3晚含税约¥{tot3:,}" if tot3 else "Trip.com 实时税前"
        else:
            price_html = f'{d_badge}<b style="color:#64748b;background:#f1f5f9;padding:1px 5px;border-radius:4px">Trip.com暂无</b>'
            left_foot = "Trip.com 暂无报价 · 请点携程直查"

        cards_html.append(
            f'<div style="background:#fff;border:1.5px solid #CBD5E1;border-top:3px solid {top_bar_col};border-radius:9px;padding:7px 9px;margin-bottom:8px">'
            f'<div><b style="font-size:13px">{html_lib.escape(h["name"])}</b>{priv_html}'
            f'<span style="float:right">{price_html}</span></div>'
            f'<div style="clear:both;color:#334860;margin:3px 0">{html_lib.escape(tagline)}</div>'
            f'<div style="color:#64748b;overflow:hidden">{left_foot}'
            f'<a href="{html_lib.escape(ctrip_m)}" style="float:right;color:#0e7490;text-decoration:none"><b>去携程查双床 ↗</b></a></div></div>'
        )

    sep_html = '<div style="border-top:2px dashed #CBD5E1;margin:15px 0 11px"></div>' if with_top_sep else ""
    banner_html = (
        f'<div style="background:{banner_bg};color:#fff;border-radius:10px;padding:8px 12px;margin:10px 0 8px;overflow:hidden">'
        f'<b style="font-size:13.5px">{city_label}（{len(hotels)}家）</b>'
        f'<span style="float:right;opacity:.92">{date_label}</span></div>'
    )
    return sep_html + banner_html + "".join(cards_html)


def build_wechat_html_fragment(
    payload: Dict[str, Any],
    dashboard_url: str = "",
    chart_image_url: str = "",
) -> str:
    """
    PushPlus HTML card with REAL dual 8-line Trip.com-only chart image hosted via mainland-China no-VPN CDN
    (cdn.jsdmirror.com) + boldly separated 16-hotel domestic-Ctrip cards (< 18,500 chars guaranteed).
    Zero <svg>, zero <style>, zero <script>, zero Base64, zero fallback OTA names.
    """
    latest = payload.get("latest_snapshot") or {}
    upd_short = (latest.get("fetched_at") or payload.get("generated_at") or "--")[5:16]
    hotels = payload.get("hotels") or []
    tc = len(hotels)
    snaps_cnt = payload.get("snapshot_count", 0)
    trip_cnt = payload.get("trip_live_count", 0)
    no_trip_cnt = max(0, tc - trip_cnt)

    clean_dash = (dashboard_url or (payload.get("config") or {}).get("dashboard_url") or "").strip()
    if clean_dash and not clean_dash.endswith("/"):
        clean_dash = clean_dash + "/"
    has_https_dash = clean_dash.lower().startswith("https://")

    clean_chart_img = (chart_image_url or "").strip()
    chart_block = ""
    if clean_chart_img.lower().startswith("https://"):
        chart_block = (
            '<div style="margin-bottom:10px">'
            f'<img src="{html_lib.escape(clean_chart_img)}" alt="釜山与首尔16家酒店Trip.com价格折线图" '
            'style="width:100%;display:block;border-radius:12px;border:1.5px solid #CBD5E1" />'
            '</div>'
        )

    busan = [h for h in hotels if h["city"] == "busan"]
    seoul = [h for h in hotels if h["city"] == "seoul"]

    latest_swaps = payload.get("latest_swaps") or []
    swap_box = ""
    if latest_swaps:
        sw_lines = []
        for sw in latest_swaps:
            p_s = f" ¥{int(round(sw['new_primary_rate']))}/晚" if sw.get("new_primary_rate") else ""
            sw_lines.append(
                f'🔄 满房自动替换：原「{html_lib.escape(sw["old_hotel_name"])}」{html_lib.escape(sw["reason"])}，'
                f'已自动替补「{html_lib.escape(sw["new_hotel_name"])}」{p_s}'
            )
        swap_box = (
            '<div style="background:#eef2ff;border:1.5px solid #818cf8;border-radius:10px;padding:8px 10px;'
            'margin-bottom:9px;color:#312e81;font-weight:bold">'
            + "<br/>".join(sw_lines)
            + "</div>"
        )

    alerts = []
    for h in hotels:
        if h.get("sold_out_badge"):
            alerts.append(f'{h["name"]} {h["sold_out_badge"]}')
        elif h.get("is_drop_alert") and h.get("prev_delta") is not None:
            alerts.append(f'{h["name"]} ↓¥{abs(int(round(h["prev_delta"])))}/晚')
        elif h.get("is_target_hit") and h.get("primary_rate") is not None:
            alerts.append(f'{h["name"]} 达标¥{int(round(h["primary_rate"]))}')

    alert_box = ""
    if alerts:
        alert_box = (
            '<div style="background:#ecfdf5;border:1.5px solid #6ee7b7;border-radius:10px;padding:7px 10px;'
            'margin-bottom:9px;color:#065f46;font-weight:bold">'
            f'提醒：{"；".join(html_lib.escape(a) for a in alerts)}</div>'
        )

    dash_footer_link = (
        f' · <a href="{html_lib.escape(clean_dash)}" style="color:#475569">开交互看板</a>'
        if has_https_dash
        else ""
    )

    fragment = (
        '<div style="font-family:-apple-system,Microsoft YaHei,sans-serif;font-size:11px;line-height:1.4;background:#E6EBF1;padding:10px;color:#0f2035;max-width:600px;margin:0 auto">'
        '<div style="background:#0f223a;color:#fff;border-radius:12px;padding:11px 13px;margin-bottom:10px">'
        f'<div style="color:#7dd3fc;font-weight:bold">2027 韩国冬日酒店 · 仅海外 Trip.com 实时追踪</div>'
        '<div style="font-size:15.5px;font-weight:bold;margin:2px 0">釜山 3 晚 × 首尔 3 晚折线走势</div>'
        f'<div style="color:#bfd4ea">更新 {upd_short} · 第 {snaps_cnt} 次 · Trip.com有价 {trip_cnt}/{tc}（{no_trip_cnt}家暂无）</div>'
        '</div>'
        f'{swap_box}'
        f'{alert_box}'
        f'{chart_block}'
        f'{_render_wechat_city_block("釜山 · 海云台", "1/24–01/27·3晚", "#0F4C6B", busan, with_top_sep=False)}'
        f'{_render_wechat_city_block("首尔 · 精选", "1/27–01/30·3晚", "#312E81", seoul, with_top_sep=True)}'
        '<div style="color:#64748b;padding:3px 2px">'
        '仅追踪海外Trip.com实时税前均价（绝不混其他平台）· 点击直达国内携程双床房'
        f'{dash_footer_link}。</div></div>'
    )
    return fragment


def write_wechat_preview(
    payload: Dict[str, Any],
    out_path: Path,
    dashboard_url: str = "",
    chart_image_url: str = "",
) -> int:
    fragment = build_wechat_html_fragment(payload, dashboard_url=dashboard_url, chart_image_url=chart_image_url)
    char_len = len(fragment)
    byte_len = len(fragment.encode("utf-8"))
    # In local preview file, show local ./wechat_chart.png if no remote CHART_IMAGE_URL set yet
    preview_frag = (
        fragment
        if chart_image_url
        else build_wechat_html_fragment(payload, dashboard_url=dashboard_url, chart_image_url="https://preview.local/wechat_chart.png").replace(
            "https://preview.local/wechat_chart.png", "./wechat_chart.png"
        )
    )
    preview = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>微信 PushPlus 推送卡片预览（国内免代理真折线图版）</title>
</head>
<body style="margin:0;padding:16px;background:#dce6f0;font-family:'Microsoft YaHei',sans-serif;">
  <div style="max-width:410px;margin:0 auto;">
    <div style="background:#ffffff;border:1px solid #cbd5e1;border-radius:12px;padding:10px 12px;margin-bottom:12px;font-size:12px;color:#334155;">
      <strong>PushPlus 微信推送体检：</strong>
      国内免代理真折线图（cdn.jsdmirror.com）· 零 &lt;svg&gt; / 零 Base64 ·
      正文 <strong>{char_len:,} / 20,000</strong> 字符（{byte_len:,} bytes） ·
      标题：<code>{html_lib.escape(build_wechat_title(payload))}</code>
    </div>
    <div style="border-radius:18px;overflow:hidden;box-shadow:0 12px 32px rgba(15,33,55,0.16);">
      {preview_frag}
    </div>
  </div>
</body>
</html>
"""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(preview, encoding="utf-8")
    return char_len


def build_serverchan_markdown(payload: Dict[str, Any], dashboard_url: str = "") -> str:
    latest = payload.get("latest_snapshot") or {}
    upd = (latest.get("fetched_at") or payload.get("generated_at") or "--")[:16]
    upd_ts = latest.get("fetched_ts") or int(now_shanghai().timestamp())
    clean_dash = (dashboard_url or (payload.get("config") or {}).get("dashboard_url") or "").strip()
    if clean_dash and not clean_dash.endswith("/"):
        clean_dash = clean_dash + "/"
    lines = [
        f"**更新时间**：{upd} (北京时间) · 第 {payload.get('snapshot_count', 0)} 次巡检",
        "",
    ]
    if clean_dash.lower().startswith("https://"):
        lines.extend(
            [
                f"（有代理时可打开[完整交互大折线图]({clean_dash})）",
                "",
            ]
        )
    lines.extend(
        [
            "### 釜山 · 海云台（2027/01/24→27 · 3晚）",
            "| 酒店 | 税前最低/晚 | 预估含税/晚 | 3晚含税 | 最低渠道 | 变动 | 双床链接 |",
            "|---|---:|---:|---:|---|---|---|",
        ]
    )
    for city_key, header in (("busan", None), ("seoul", "### 首尔 · 精选（2027/01/27→30 · 3晚）")):
        if header:
            lines.extend(
                [
                    "",
                    header,
                    "| 酒店 | 税前最低/晚 | 预估含税/晚 | 3晚含税 | 最低渠道 | 变动 | 双床链接 |",
                    "|---|---:|---:|---:|---|---|---|",
                ]
            )
        city_hotels = [h for h in payload.get("hotels") or [] if h["city"] == city_key]
        for h in sorted(city_hotels, key=lambda x: x["primary_rate"] if x.get("primary_rate") is not None else 9e9):
            pr = f"¥{int(round(h['primary_rate']))}" if h.get("primary_rate") is not None else "--"
            ti = f"¥{h['est_tax_inc_night']}" if h.get("est_tax_inc_night") is not None else "--"
            t3 = f"¥{h['est_3n_total']:,}" if h.get("est_3n_total") is not None else "--"
            vd = "Trip.com" if h.get("primary_rate") is not None else "Trip.com暂无"
            d = h.get("prev_delta")
            ds = "--" if h.get("primary_rate") is None else ("新入" if d is None else (f"降¥{abs(int(round(d)))}" if round(d) < 0 else (f"涨¥{int(round(d))}" if round(d) > 0 else "持平")))
            url = (h.get("twin_booking_urls") or {}).get("ctrip_mobile") or (h.get("twin_booking_urls") or {}).get("ctrip_pc") or ""
            link = f"[国内携程]({url})" if url else "-"
            lines.append(f"| {h['name']} | {pr} | {ti} | {t3} | {vd} | {ds} | {link} |")
    lines.append("")
    lines.append("> 注：仅追踪海外 Trip.com 实时税前均价（绝不混其他平台）· 点「国内携程」直达双床房筛选页。")
    return "\n".join(lines)


def send_notifications(
    cfg: Dict[str, Any],
    payload: Dict[str, Any],
    force_test: bool = False,
    force_push: bool = False,
) -> Dict[str, Any]:
    secrets = resolve_runtime_secrets(cfg)
    pp_token = secrets["pushplus_token"]
    pp_topic = secrets["pushplus_topic"]
    sc_key = secrets["serverchan_sendkey"]
    dash_url = secrets["dashboard_url"]
    chart_img_url = secrets["chart_image_url"]
    push_mode_override = (os.environ.get("PUSH_MODE_OVERRIDE") or "").strip()
    push_mode = push_mode_override or (cfg.get("push_mode") or "always").strip()

    has_swap = bool(payload.get("latest_swaps"))
    has_fresh_signal = has_swap or any(
        h.get("is_drop_alert") or h.get("is_new_target_hit") or h.get("is_new_low")
        for h in payload.get("hotels") or []
    )
    has_any_signal = has_fresh_signal or any(
        h.get("is_target_hit") for h in payload.get("hotels") or []
    )
    if not force_test and not force_push:
        if push_mode == "fresh_signal_only" and not has_fresh_signal:
            log_line("Push skipped: push_mode=fresh_signal_only and no fresh drop/new-low/swap triggered.")
            return {"skipped": True, "reason": "fresh_signal_only_no_signal"}
        if push_mode == "drop_only" and not has_any_signal:
            log_line("Push skipped: push_mode=drop_only and no drop/target/new-low/swap triggered.")
            return {"skipped": True, "reason": "drop_only_no_signal"}

    if not pp_token and not sc_key:
        log_line("Push skipped: neither PUSHPLUS_TOKEN nor SERVERCHAN_SENDKEY is configured.")
        return {"skipped": True, "reason": "no_channel_configured"}

    title = build_wechat_title(payload, is_test=force_test)
    results: Dict[str, Any] = {"skipped": False, "title": title}

    if pp_token:
        content_html = build_wechat_html_fragment(payload, dashboard_url=dash_url, chart_image_url=chart_img_url)
        body: Dict[str, Any] = {
            "token": pp_token,
            "title": title,
            "content": content_html,
            "template": "html",
        }
        if pp_topic:
            body["topic"] = pp_topic
        try:
            resp = requests.post(PUSHPLUS_URL, json=body, timeout=20)
            try:
                rj = resp.json()
            except Exception:
                rj = {"raw": resp.text[:300]}
            results["pushplus"] = {
                "http_status": resp.status_code,
                "content_chars": len(content_html),
                "chart_image_url": chart_img_url or None,
                "topic": pp_topic or None,
                "response": rj,
            }
            log_line(f"PushPlus sent (HTTP {resp.status_code}, {len(content_html)} chars, chart={bool(chart_img_url)}): {rj}")
        except Exception as exc:
            results["pushplus"] = {"error": str(exc)}
            log_line(f"PushPlus ERROR: {exc}")

    if sc_key:
        sc_url = f"https://sctapi.ftqq.com/{sc_key}.send"
        md = build_serverchan_markdown(payload, dashboard_url=dash_url)
        try:
            resp = requests.post(sc_url, data={"title": title, "desp": md}, timeout=20)
            try:
                rj = resp.json()
            except Exception:
                rj = {"raw": resp.text[:300]}
            results["serverchan"] = {"http_status": resp.status_code, "response": rj}
            log_line(f"ServerChan sent (HTTP {resp.status_code}): {rj}")
        except Exception as exc:
            results["serverchan"] = {"error": str(exc)}
            log_line(f"ServerChan ERROR: {exc}")

    return results


def render_all_outputs(cfg: Dict[str, Any]) -> Tuple[Dict[str, Any], int]:
    payload = build_state_payload(cfg, include_secrets=False)
    secrets = resolve_runtime_secrets(cfg)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    DOCS_DIR.mkdir(parents=True, exist_ok=True)

    render_chart_png(payload, CHART_PNG_PATH)
    shutil.copy2(CHART_PNG_PATH, DOCS_CHART_PATH)
    render_wechat_chart_png(payload, WECHAT_CHART_PNG_PATH)
    shutil.copy2(WECHAT_CHART_PNG_PATH, DOCS_WECHAT_CHART_PATH)
    if not DOCS_NOJEKYLL_PATH.exists():
        DOCS_NOJEKYLL_PATH.write_text("", encoding="utf-8")

    # Skip Windows-only brain copy path on GitHub Actions or when parent dir does not exist
    copy_path: Optional[Path] = None
    if not os.environ.get("GITHUB_ACTIONS"):
        copy_path_str = (cfg.get("dashboard_copy_path") or "").strip()
        if copy_path_str:
            candidate = Path(copy_path_str)
            if candidate.parent.exists():
                copy_path = candidate

    write_dashboard_files(
        payload,
        out_path=DASHBOARD_HTML_PATH,
        copy_path=copy_path,
        docs_path=DOCS_INDEX_PATH,
        photos_dir=DOCS_DIR / "hotel_photos",
    )
    wechat_chars = write_wechat_preview(
        payload,
        WECHAT_PREVIEW_PATH,
        dashboard_url=secrets["dashboard_url"],
        chart_image_url=secrets["chart_image_url"],
    )

    log_line(
        f"Rendered outputs -> out/{CHART_PNG_PATH.name}, docs/{DOCS_WECHAT_CHART_PATH.name}, "
        f"docs/{DOCS_INDEX_PATH.name} | WeChat fragment: {wechat_chars:,} chars"
    )
    return payload, wechat_chars


def run_fetch_cycle(
    do_fetch: bool = True,
    do_push: bool = True,
    force_test_push: bool = False,
    force_push: bool = False,
    note: str = "",
) -> Dict[str, Any]:
    t0 = time.time()
    cfg = load_config()
    success_count = 0
    total_count = len(cfg.get("hotels") or [])
    snapshot_id = None

    swaps_performed: List[Dict[str, Any]] = []
    if do_fetch:
        log_line(f"Starting live price fetch for {total_count} hotels...")
        snapshot_id, success_count, total_count, swaps_performed = poll_and_store(cfg, note=note)

    payload, wechat_chars = render_all_outputs(cfg)

    push_results = None
    if do_push or force_test_push or force_push or swaps_performed:
        push_results = send_notifications(
            cfg,
            payload,
            force_test=force_test_push,
            force_push=(force_push or bool(swaps_performed)),
        )

    elapsed = round(time.time() - t0, 2)
    return {
        "ok": True,
        "snapshot_id": snapshot_id,
        "success_count": success_count,
        "total_count": total_count,
        "swaps": swaps_performed,
        "wechat_chars": wechat_chars,
        "elapsed_sec": elapsed,
        "push_results": push_results,
        "data": payload,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="2027 Korea Winter Hotel 6h Price Tracker")
    parser.add_argument("--no-push", action="store_true", help="Fetch and render without sending WeChat push")
    parser.add_argument("--test-push", action="store_true", help="Send a [测试]-prefixed test WeChat push")
    parser.add_argument("--force-push", action="store_true", help="Send WeChat push regardless of push_mode=drop_only")
    parser.add_argument("--only-render", action="store_true", help="Skip live fetch; re-render charts & HTML from DB")
    parser.add_argument("--push-only", action="store_true", help="Skip live fetch & render; push latest DB snapshot")
    args = parser.parse_args()

    env_force_push = (os.environ.get("FORCE_PUSH") or "").strip().lower() in ("1", "true", "yes")
    force_push = bool(args.force_push or env_force_push)

    if args.push_only:
        cfg = load_config()
        payload = build_state_payload(cfg, include_secrets=False)
        res = send_notifications(cfg, payload, force_test=args.test_push, force_push=force_push)
        log_line(f"Push-only complete: {res}")
        return 0

    do_fetch = not args.only_render
    if args.test_push and not args.only_render:
        conn = sqlite3.connect(DB_PATH)
        try:
            init_db(conn)
            cnt = conn.execute("SELECT COUNT(*) FROM snapshots").fetchone()[0]
        finally:
            conn.close()
        do_fetch = cnt == 0

    note = "github-actions" if os.environ.get("GITHUB_ACTIONS") else "cli"
    result = run_fetch_cycle(
        do_fetch=do_fetch,
        do_push=(not args.no_push) and (not args.only_render),
        force_test_push=args.test_push,
        force_push=(force_push and not args.no_push),
        note=note,
    )
    log_line(
        f"Cycle complete in {result['elapsed_sec']}s "
        f"(fetched={do_fetch}, ok={result['success_count']}/{result['total_count']}, "
        f"wechat_chars={result['wechat_chars']})"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
