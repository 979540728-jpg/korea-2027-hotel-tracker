# -*- coding: utf-8 -*-
"""
Lightweight local HTTP server (127.0.0.1:8765) for the 2027 Korea Hotel Price Tracker.
Serves the interactive dashboard + live /api/status, /api/refresh, /api/config, /api/test-push.
"""
from __future__ import annotations

import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict
from urllib.parse import urlparse

from fetch_prices import (
    CHART_PNG_PATH,
    DASHBOARD_HTML_PATH,
    OUT_DIR,
    WECHAT_CHART_PNG_PATH,
    WECHAT_PREVIEW_PATH,
    build_state_payload,
    load_config,
    log_line,
    now_shanghai,
    render_all_outputs,
    run_fetch_cycle,
    save_config,
    send_notifications,
)

LOCK = threading.Lock()


def _background_3h_scheduler(stop_event: threading.Event) -> None:
    """Fallback in-process 3h poller while server.py is open; skips if DB already polled recently."""
    while not stop_event.wait(60.0):
        try:
            cfg = load_config()
            interval_sec = max(1, int(cfg.get("poll_interval_hours") or 3)) * 3600
            payload = build_state_payload(cfg)
            latest = payload.get("latest_snapshot")
            now_ts = int(now_shanghai().timestamp())
            last_ts = int(latest["fetched_ts"]) if latest else 0
            # Trigger on 3h wall-clock slots (00/03/06/09/12/15/18/21:05) or if >3h overdue
            dt = now_shanghai()
            is_slot = (dt.hour in (0, 3, 6, 9, 12, 15, 18, 21)) and (5 <= dt.minute <= 10)
            if (is_slot and (now_ts - last_ts) >= 1800) or (last_ts > 0 and (now_ts - last_ts) >= interval_sec):
                with LOCK:
                    log_line("Background server 3h scheduler triggering poll...")
                    run_fetch_cycle(do_fetch=True, do_push=True, note="server-3h-timer")
        except Exception as exc:
            log_line(f"Background 3h scheduler error: {exc}")


def _apply_config_updates(cfg: Dict[str, Any], body: Dict[str, Any]) -> Dict[str, Any]:
    for key in ("pushplus_token", "pushplus_topic", "serverchan_sendkey", "push_mode"):
        if key in body and body[key] is not None:
            cfg[key] = str(body[key]).strip()
    if "drop_alert_cny" in body and body["drop_alert_cny"] is not None:
        try:
            cfg["drop_alert_cny"] = max(1, int(round(float(body["drop_alert_cny"]))))
        except Exception:
            pass
    if isinstance(body.get("target_prices"), dict):
        tp = body["target_prices"]
        for h in cfg.get("hotels") or []:
            if h["id"] in tp:
                try:
                    h["target_price_cny"] = max(0, int(round(float(tp[h["id"]]))))
                except Exception:
                    pass
    save_config(cfg)
    return cfg


class TrackerHandler(BaseHTTPRequestHandler):
    server_version = "Korea2027HotelTracker/1.0"

    def log_message(self, fmt: str, *args: Any) -> None:
        # Keep silent under pythonw.exe; log API calls concisely
        if args and str(args[0]).startswith(("POST ", "GET /api/")):
            log_line(f"HTTP {self.address_string()} {fmt % args}")

    def _send_bytes(self, status: int, content_type: str, data: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
        self.end_headers()
        self.wfile.write(data)

    def _send_json(self, status: int, obj: Any) -> None:
        raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self._send_bytes(status, "application/json; charset=utf-8", raw)

    def _read_json_body(self) -> Dict[str, Any]:
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0:
            return {}
        raw = self.rfile.read(min(length, 1024 * 1024))
        try:
            parsed = json.loads(raw.decode("utf-8"))
            return parsed if isinstance(parsed, dict) else {}
        except Exception:
            return {}

    def _serve_file(self, path: Path, content_type: str) -> None:
        if not path.exists():
            cfg = load_config()
            with LOCK:
                render_all_outputs(cfg)
        if not path.exists():
            self._send_json(404, {"ok": False, "error": f"File not found: {path.name}"})
            return
        self._send_bytes(200, content_type, path.read_bytes())

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        p = parsed.path

        if p in ("/", "/index.html", "/hotel_price_dashboard.html"):
            self._serve_file(DASHBOARD_HTML_PATH, "text/html; charset=utf-8")
            return
        if p == "/latest_chart.png":
            self._serve_file(CHART_PNG_PATH, "image/png")
            return
        if p == "/wechat_chart.png":
            self._serve_file(WECHAT_CHART_PNG_PATH, "image/png")
            return
        if p.startswith("/hotel_photos/"):
            fname = Path(p).name
            if fname and fname.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
                self._serve_file(OUT_DIR / "hotel_photos" / fname, "image/jpeg")
                return
        if p in ("/wechat_preview", "/wechat_card_preview.html"):
            self._serve_file(WECHAT_PREVIEW_PATH, "text/html; charset=utf-8")
            return
        if p == "/api/status":
            cfg = load_config()
            payload = build_state_payload(cfg, include_secrets=True)
            self._send_json(200, payload)
            return

        self._send_json(404, {"ok": False, "error": "Not found"})

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        p = parsed.path

        if p == "/api/refresh":
            with LOCK:
                try:
                    res = run_fetch_cycle(do_fetch=True, do_push=False, force_test_push=False, note="ui-refresh")
                    self._send_json(200, res)
                except Exception as exc:
                    log_line(f"/api/refresh error: {exc}")
                    self._send_json(500, {"ok": False, "error": str(exc)})
            return

        if p == "/api/config":
            body = self._read_json_body()
            with LOCK:
                try:
                    cfg = _apply_config_updates(load_config(), body)
                    _, wechat_chars = render_all_outputs(cfg)
                    payload = build_state_payload(cfg, include_secrets=True)
                    self._send_json(200, {"ok": True, "wechat_chars": wechat_chars, "data": payload})
                except Exception as exc:
                    log_line(f"/api/config error: {exc}")
                    self._send_json(500, {"ok": False, "error": str(exc)})
            return

        if p == "/api/test-push":
            body = self._read_json_body()
            with LOCK:
                try:
                    cfg = _apply_config_updates(load_config(), body) if body else load_config()
                    if not (cfg.get("pushplus_token") or "").strip() and not (cfg.get("serverchan_sendkey") or "").strip():
                        self._send_json(
                            400,
                            {
                                "ok": False,
                                "error": "请先填写 PushPlus Token 或 Server酱 SendKey",
                                "push_results": {"skipped": True, "reason": "no_channel_configured"},
                            },
                        )
                        return
                    payload, _ = render_all_outputs(cfg)
                    if payload.get("snapshot_count", 0) == 0:
                        res = run_fetch_cycle(do_fetch=True, do_push=False, note="pre-test-push")
                        payload = res["data"]
                    push_res = send_notifications(cfg, payload, force_test=True)
                    local_payload = build_state_payload(cfg, include_secrets=True)
                    ok = not push_res.get("skipped")
                    pp = push_res.get("pushplus") or {}
                    if isinstance(pp.get("response"), dict) and pp["response"].get("code") not in (None, 200):
                        ok = False
                    self._send_json(
                        200 if ok else 400,
                        {"ok": ok, "push_results": push_res, "data": local_payload},
                    )
                except Exception as exc:
                    log_line(f"/api/test-push error: {exc}")
                    self._send_json(500, {"ok": False, "error": str(exc)})
            return

        self._send_json(404, {"ok": False, "error": "Not found"})


def main() -> int:
    cfg = load_config()
    host = str(cfg.get("server_host") or "127.0.0.1")
    port = int(cfg.get("server_port") or 8765)

    # Ensure dashboard HTML exists on startup
    if not DASHBOARD_HTML_PATH.exists():
        render_all_outputs(cfg)

    httpd = ThreadingHTTPServer((host, port), TrackerHandler)
    stop_event = threading.Event()
    sched_thread = threading.Thread(target=_background_3h_scheduler, args=(stop_event,), daemon=True)
    sched_thread.start()
    log_line(f"Dashboard server listening on http://{host}:{port}")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        stop_event.set()
        httpd.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
