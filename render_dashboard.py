# -*- coding: utf-8 -*-
"""
Generates a calm, minimalist Nordic-winter H5 dashboard (zero external CDN):
- Clean interactive SVG dual line charts (Trip.com solid / fallback dashed)
- Clutter-free editorial hotel cards focused on 「特色 / 为什么选它 / 双床与取舍」
- Single responsive 「去携程查双床房 ↗」 button per card (m.ctrip.com on mobile, hotels.ctrip.com on desktop)
- Localhost-only controls hidden cleanly on cloud GitHub Pages
"""
from __future__ import annotations

import base64
import json
from pathlib import Path
from typing import Any, Dict


def _safe_json_for_script(data: Any) -> str:
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return raw.replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


def build_dashboard_html(payload: Dict[str, Any]) -> str:
    data_json = _safe_json_for_script(payload)
    title = payload.get("project_title") or "2027 韩国冬日选房 & 携程系追价看板"
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover" />
  <title>{title}</title>
  <style>
    :root {{
      --bg: #E6EBF1;
      --surface: #FFFFFF;
      --surface-soft: #F5F8FC;
      --ink: #0f2035;
      --ink-2: #334860;
      --muted: #64788f;
      --border: #CBD5E1;
      --border-strong: #94A3B8;
      --primary: #0e7490;
      --primary-deep: #0b586e;
      --good: #059669;
      --good-soft: rgba(5, 150, 105, 0.11);
      --bad: #dc2626;
      --bad-soft: rgba(220, 38, 38, 0.10);
      --warn: #b45309;
      --warn-soft: rgba(217, 119, 6, 0.12);
      --navy: #0f223a;
      --radius-xl: 22px;
      --radius-lg: 18px;
      --shadow-sm: 0 4px 14px rgba(15, 23, 42, 0.06);
      --shadow-card: 0 8px 24px rgba(15, 23, 42, 0.09);
      --shadow-md: 0 12px 30px rgba(15, 23, 42, 0.12);
    }}
    * {{ box-sizing: border-box; }}
    html {{ -webkit-text-size-adjust: 100%; scroll-behavior: smooth; }}
    body {{
      margin: 0;
      padding: 0;
      background:
        radial-gradient(860px 460px at 95% -5%, rgba(14, 116, 144, 0.09), transparent 60%),
        var(--bg);
      color: var(--ink);
      font-family: "Microsoft YaHei UI", "Microsoft YaHei", -apple-system, BlinkMacSystemFont, "PingFang SC", "Segoe UI", sans-serif;
      line-height: 1.55;
      -webkit-font-smoothing: antialiased;
    }}
    .wrap {{
      max-width: 1120px;
      margin: 0 auto;
      padding: 16px 14px 44px;
    }}
    @media (min-width: 640px) {{
      .wrap {{ padding: 24px 22px 56px; }}
    }}
    .tabular {{ font-variant-numeric: tabular-nums; }}

    /* Compact Editorial Hero */
    .hero {{
      background: linear-gradient(135deg, #0d1f36 0%, #143050 65%, #163d5b 100%);
      color: #f8fbff;
      border-radius: var(--radius-xl);
      padding: 20px 18px;
      box-shadow: var(--shadow-md);
      margin-bottom: 14px;
    }}
    @media (min-width: 640px) {{
      .hero {{ padding: 24px 28px; }}
    }}
    .hero-row {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 14px;
    }}
    .hero-meta {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 8px;
      margin-bottom: 8px;
      font-size: 12px;
      color: #bdd4ec;
    }}
    .live-pill {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 3px 10px;
      border-radius: 999px;
      font-weight: 600;
      font-size: 11.5px;
      background: rgba(16, 185, 129, 0.18);
      border: 1px solid rgba(52, 211, 153, 0.42);
      color: #a7f3d0;
    }}
    .live-pill.offline {{
      background: rgba(245, 158, 11, 0.16);
      border-color: rgba(251, 191, 36, 0.42);
      color: #fde68a;
    }}
    .dot-pulse {{
      width: 6px;
      height: 6px;
      border-radius: 50%;
      background: #34d399;
      display: inline-block;
    }}
    .hero h1 {{
      margin: 0;
      font-size: 21px;
      line-height: 1.25;
      font-weight: 700;
      letter-spacing: -0.01em;
    }}
    @media (min-width: 640px) {{
      .hero h1 {{ font-size: 26px; }}
    }}
    .hero-sub {{
      margin: 7px 0 0;
      font-size: 13px;
      color: #c2d6eb;
    }}
    .hero-sub a {{
      color: #7dd3fc;
      text-decoration: none;
      margin-left: 10px;
      font-weight: 600;
      white-space: nowrap;
    }}
    .hero-sub a:hover {{ text-decoration: underline; }}
    .hero-stat-strip {{
      display: flex;
      align-items: center;
      gap: 16px;
      background: rgba(255, 255, 255, 0.08);
      border: 1px solid rgba(255, 255, 255, 0.13);
      border-radius: 14px;
      padding: 10px 15px;
      flex-shrink: 0;
    }}
    .hs-k {{ font-size: 11px; color: #9ec0e0; }}
    .hs-v {{ font-size: 14px; font-weight: 700; color: #ffffff; margin-top: 1px; }}
    .hs-div {{ width: 1px; height: 26px; background: rgba(255, 255, 255, 0.16); }}

    .local-bar {{
      display: none;
      flex-wrap: wrap;
      gap: 8px;
      margin-top: 14px;
      padding-top: 12px;
      border-top: 1px solid rgba(255, 255, 255, 0.12);
    }}
    .btn {{
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 6px;
      border: 1px solid transparent;
      border-radius: 11px;
      padding: 8px 13px;
      font-size: 12.5px;
      font-weight: 600;
      cursor: pointer;
      text-decoration: none;
      font-family: inherit;
      transition: transform 0.12s ease, background 0.15s ease;
    }}
    .btn:active {{ transform: scale(0.98); }}
    .btn:disabled {{ opacity: 0.6; cursor: not-allowed; }}
    .btn-primary {{ background: #38bdf8; color: #082032; }}
    .btn-wechat {{ background: #10b981; color: #042f2e; }}
    .btn-ghost {{ background: rgba(255,255,255,0.10); color: #e6f1fc; border-color: rgba(255,255,255,0.22); }}
    .btn-light {{ background: var(--surface); color: var(--ink); border-color: var(--border); }}

    /* Minimal Sticky Controls */
    .controls {{
      position: sticky;
      top: 8px;
      z-index: 30;
      background: rgba(255, 255, 255, 0.92);
      backdrop-filter: blur(12px);
      -webkit-backdrop-filter: blur(12px);
      border: 1px solid var(--border);
      border-radius: 16px;
      padding: 8px 10px;
      margin-bottom: 14px;
      box-shadow: var(--shadow-sm);
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
    }}
    .seg {{
      display: inline-flex;
      background: var(--surface-soft);
      border: 1px solid var(--border);
      border-radius: 11px;
      padding: 3px;
      gap: 3px;
    }}
    .seg-btn {{
      border: 0;
      background: transparent;
      color: var(--muted);
      font-size: 12.5px;
      font-weight: 600;
      padding: 6px 12px;
      border-radius: 8px;
      cursor: pointer;
      white-space: nowrap;
      font-family: inherit;
      transition: all 0.14s ease;
    }}
    .seg-btn.active {{
      background: var(--navy);
      color: #ffffff;
    }}
    .seg-btn.active-teal {{
      background: var(--primary);
      color: #ffffff;
    }}

    /* Optional Single-Line Signal Strip (only rendered when drop/target triggers) */
    .swap-strip {{
      display: none;
      margin-bottom: 12px;
      background: #eef2ff;
      border: 1px solid #a5b4fc;
      color: #312e81;
      border-radius: 14px;
      padding: 11px 14px;
      font-size: 13px;
      font-weight: 700;
      line-height: 1.55;
    }}
    .signal-strip {{
      display: none;
      margin-bottom: 14px;
      background: #ecfdf5;
      border: 1px solid #a7f3d0;
      color: #065f46;
      border-radius: 14px;
      padding: 10px 14px;
      font-size: 13px;
      font-weight: 600;
    }}

    /* Clean Chart Cards */
    .card {{
      background: var(--surface);
      border: 1.5px solid #CBD5E1;
      border-radius: var(--radius-xl);
      box-shadow: var(--shadow-card);
    }}
    .charts-stack {{
      display: grid;
      grid-template-columns: 1fr;
      gap: 22px;
      margin-bottom: 28px;
    }}
    .chart-card {{
      padding: 16px 16px 14px;
    }}
    @media (min-width: 640px) {{
      .chart-card {{ padding: 18px 22px 16px; }}
    }}
    .chart-head {{
      display: flex;
      flex-wrap: wrap;
      align-items: baseline;
      justify-content: space-between;
      gap: 8px;
      margin-bottom: 10px;
    }}
    .chart-title {{
      margin: 0;
      font-size: 17px;
      font-weight: 700;
      display: inline-flex;
      align-items: center;
      gap: 8px;
    }}
    .city-tag {{
      font-size: 11.5px;
      font-weight: 700;
      padding: 3px 9px;
      border-radius: 999px;
      color: #fff;
    }}
    .chart-meta {{
      font-size: 12px;
      color: var(--muted);
    }}
    .legend-bar {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 7px;
      margin-bottom: 12px;
    }}
    .legend-chip {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 5px 10px;
      border-radius: 10px;
      border: 1px solid #CBD5E1;
      background: var(--surface-soft);
      font-size: 12px;
      font-weight: 600;
      color: var(--ink);
      cursor: pointer;
      font-family: inherit;
      transition: opacity 0.14s ease, border-color 0.14s ease, background 0.14s ease;
    }}
    .legend-chip:hover {{ border-color: #94A3B8; background: #FFFFFF; }}
    .legend-chip.dim {{ opacity: 0.34; }}
    .legend-chip.focused {{ background: #FFFFFF; border-color: var(--ink); box-shadow: 0 2px 8px rgba(15, 23, 42, 0.10); }}
    .legend-reset {{
      display: inline-flex;
      align-items: center;
      padding: 5px 11px;
      border-radius: 10px;
      border: 1px solid #CBD5E1;
      background: #FFFFFF;
      color: var(--ink-2);
      font-size: 12px;
      font-weight: 700;
      cursor: pointer;
      font-family: inherit;
      transition: all 0.14s ease;
    }}
    .legend-reset.all-active {{
      background: var(--navy);
      border-color: var(--navy);
      color: #FFFFFF;
    }}
    .legend-reset.can-reset {{
      background: #EEF2FF;
      border-color: #818CF8;
      color: #312E81;
    }}
    .swatch {{
      width: 10px;
      height: 10px;
      border-radius: 50%;
      flex-shrink: 0;
    }}
    .swatch-line {{
      width: 15px;
      height: 0;
      border-top: 2.6px solid currentColor;
      flex-shrink: 0;
    }}
    .swatch-muted {{
      width: 8px;
      height: 8px;
      border-radius: 50%;
      background: #94a3b8;
      flex-shrink: 0;
    }}
    .no-trip-cap {{
      font-size: 10.5px;
      color: #64748b;
      font-weight: 600;
    }}
    .legend-chip.no-quote {{
      background: #f1f5f9;
      color: #64748b;
      cursor: default;
      opacity: 0.82;
    }}
    .no-trip-badge {{
      display: inline-block;
      margin-top: 4px;
      font-size: 11px;
      font-weight: 600;
      padding: 3px 8px;
      border-radius: 8px;
      background: #f1f5f9;
      color: #475569;
      border: 1px solid #cbd5e1;
      white-space: nowrap;
    }}
    .svg-box {{
      position: relative;
      width: 100%;
      background: #fbfdff;
      border: 1px solid #e7eef6;
      border-radius: 14px;
      padding: 6px 4px 2px;
    }}
    .svg-box svg {{
      display: block;
      width: 100%;
      height: auto;
      touch-action: manipulation;
    }}
    .chart-tooltip {{
      position: absolute;
      pointer-events: none;
      z-index: 20;
      background: rgba(15, 34, 58, 0.96);
      color: #f8fbff;
      border-radius: 12px;
      padding: 8px 11px;
      font-size: 11.5px;
      min-width: 210px;
      max-width: 275px;
      box-shadow: 0 10px 26px rgba(10, 22, 40, 0.28);
      display: none;
    }}
    .tt-time {{
      font-size: 11px;
      color: #93c5fd;
      font-weight: 700;
      margin-bottom: 4px;
      padding-bottom: 4px;
      border-bottom: 1px solid rgba(255, 255, 255, 0.12);
    }}
    .tt-row {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      padding: 1.5px 0;
    }}
    .tt-row.tt-dim {{ opacity: 0.42; }}
    .tt-name {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
      white-space: nowrap;
    }}
    .tt-val {{ font-weight: 700; white-space: nowrap; }}
    .tt-ota {{ font-size: 10.5px; color: #94a3b8; margin-left: 4px; font-weight: 400; }}

    /* Bold City Section Banners & High-Contrast Card Separation */
    .city-divider-rule {{
      border: 0;
      border-top: 2px dashed #CBD5E1;
      margin: 48px 0 -20px;
    }}
    .city-banner {{
      margin-top: 52px;
      margin-bottom: 24px;
      padding: 16px 22px;
      border-radius: 14px;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      color: #FFFFFF;
      box-shadow: 0 10px 24px rgba(15, 23, 42, 0.14);
    }}
    .city-banner.first-city {{
      margin-top: 24px;
    }}
    .city-banner.busan {{
      background: linear-gradient(135deg, #0F4C6B 0%, #155E75 100%);
    }}
    .city-banner.seoul {{
      background: linear-gradient(135deg, #312E81 0%, #4338CA 100%);
    }}
    .city-banner h2 {{
      margin: 0;
      font-size: 18px;
      font-weight: 800;
      color: #FFFFFF;
      letter-spacing: 0.01em;
    }}
    .city-banner-date {{
      background: rgba(255, 255, 255, 0.16);
      border: 1px solid rgba(255, 255, 255, 0.30);
      backdrop-filter: blur(8px);
      -webkit-backdrop-filter: blur(8px);
      color: #FFFFFF;
      font-size: 12.5px;
      font-weight: 700;
      padding: 5px 13px;
      border-radius: 999px;
      white-space: nowrap;
    }}
    .cards-grid {{
      display: grid;
      grid-template-columns: 1fr;
      gap: 28px 26px;
    }}
    @media (min-width: 780px) {{
      .cards-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
    }}
    .hcard {{
      background: #FFFFFF;
      border: 1.5px solid #CBD5E1;
      border-radius: var(--radius-lg);
      box-shadow: 0 8px 24px rgba(15, 23, 42, 0.09);
      overflow: hidden;
      display: flex;
      flex-direction: column;
      transition: transform 0.18s ease, box-shadow 0.18s ease;
    }}
    .hcard:hover {{
      transform: translateY(-2px);
      box-shadow: 0 14px 30px rgba(15, 23, 42, 0.13);
    }}
    .hcard-accent {{
      height: 4px;
      width: 100%;
      flex-shrink: 0;
    }}
    .hcard-photo-wrap {{
      position: relative;
      width: 100%;
      aspect-ratio: 16 / 10;
      background: #e6eef6;
      overflow: hidden;
      border-bottom: 1px solid #E2E8F0;
    }}
    .hcard-photo {{
      width: 100%;
      height: 100%;
      object-fit: cover;
      display: block;
      transition: transform 0.35s ease;
    }}
    .hcard:hover .hcard-photo {{
      transform: scale(1.02);
    }}
    .hcard-photo-scrim {{
      position: absolute;
      inset: auto 0 0 0;
      height: 46%;
      background: linear-gradient(180deg, rgba(10, 22, 38, 0) 0%, rgba(10, 22, 38, 0.56) 100%);
      pointer-events: none;
    }}
    .hcard-photo-cap {{
      position: absolute;
      left: 12px;
      bottom: 10px;
      background: rgba(12, 26, 44, 0.68);
      backdrop-filter: blur(6px);
      -webkit-backdrop-filter: blur(6px);
      color: #f8fbff;
      font-size: 11.5px;
      font-weight: 600;
      padding: 3px 9px;
      border-radius: 999px;
      border: 1px solid rgba(255, 255, 255, 0.16);
      letter-spacing: 0.01em;
    }}
    .hcard-body {{
      padding: 16px 18px 16px;
      display: flex;
      flex-direction: column;
      gap: 12px;
      flex: 1;
    }}
    .hcard-top {{
      display: flex;
      align-items: flex-start;
      justify-content: space-between;
      gap: 12px;
    }}
    .hcard-name {{
      font-size: 18px;
      font-weight: 700;
      color: var(--ink);
      margin: 0;
      line-height: 1.25;
    }}
    .hcard-en {{
      font-size: 11.5px;
      color: var(--muted);
      margin-top: 2px;
    }}
    .hcard-privacy {{
      display: inline-block;
      margin-top: 6px;
      font-size: 11.5px;
      font-weight: 700;
      padding: 3px 9px;
      border-radius: 999px;
      background: var(--good-soft);
      color: #065f46;
      border: 1px solid rgba(5, 150, 105, 0.25);
    }}
    .hcard-privacy.warn {{
      background: var(--warn-soft);
      color: #92400e;
      border-color: rgba(217, 119, 6, 0.34);
    }}
    .hcard-highlight {{
      margin-top: 7px;
      font-size: 13.5px;
      font-weight: 700;
      color: var(--ink);
      line-height: 1.4;
    }}
    .price-col {{
      text-align: right;
      flex-shrink: 0;
    }}
    .price-main {{
      font-size: 25px;
      font-weight: 800;
      line-height: 1.05;
      letter-spacing: -0.02em;
    }}
    .price-unit {{
      font-size: 11.5px;
      color: var(--muted);
      margin-top: 3px;
    }}
    .price-alt {{
      font-size: 11.5px;
      color: var(--ink-2);
      margin-top: 2px;
      font-weight: 600;
    }}
    .price-flags {{
      display: flex;
      flex-wrap: wrap;
      justify-content: flex-end;
      gap: 5px;
      margin-top: 5px;
    }}
    .delta-pill {{
      font-size: 11px;
      font-weight: 700;
      padding: 2px 7px;
      border-radius: 999px;
    }}
    .delta-pill.good {{ background: var(--good-soft); color: #065f46; }}
    .delta-pill.bad {{ background: var(--bad-soft); color: #991b1b; }}
    .delta-pill.warn {{ background: var(--warn-soft); color: #92400e; }}

    .editorial-why {{
      font-size: 13.5px;
      color: var(--ink-2);
      line-height: 1.65;
    }}
    .editorial-label {{
      display: inline-block;
      font-size: 11.5px;
      font-weight: 700;
      color: var(--primary-deep);
      margin-right: 6px;
    }}
    .editorial-tradeoff {{
      background: var(--surface-soft);
      border: 1px solid #e6edf5;
      border-radius: 12px;
      padding: 10px 12px;
      font-size: 12.5px;
      color: var(--ink-2);
      line-height: 1.6;
    }}
    .editorial-tradeoff .editorial-label {{
      color: var(--ink);
    }}

    .card-action {{
      margin-top: auto;
      padding-top: 2px;
    }}
    .ctrip-cta {{
      display: flex;
      align-items: center;
      justify-content: center;
      width: 100%;
      padding: 10px 14px;
      border-radius: 12px;
      background: var(--navy);
      color: #ffffff;
      font-size: 13.5px;
      font-weight: 600;
      text-decoration: none;
      transition: background 0.15s ease, transform 0.12s ease;
    }}
    .ctrip-cta:hover {{ background: var(--primary-deep); }}
    .ctrip-cta:active {{ transform: scale(0.99); }}

    /* Sleek 1-line Footnote */
    .footnote {{
      margin-top: 26px;
      text-align: center;
      font-size: 12px;
      color: var(--muted);
      line-height: 1.6;
      padding: 0 8px;
    }}

    /* Modals (localhost-only) */
    .modal-backdrop {{
      position: fixed;
      inset: 0;
      background: rgba(10, 22, 40, 0.56);
      backdrop-filter: blur(4px);
      z-index: 60;
      display: none;
      align-items: center;
      justify-content: center;
      padding: 14px;
    }}
    .modal-backdrop.open {{ display: flex; }}
    .modal {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 20px;
      width: 100%;
      max-width: 520px;
      max-height: 90vh;
      overflow-y: auto;
      padding: 20px;
      box-shadow: 0 24px 60px rgba(8, 20, 38, 0.32);
    }}
    .modal-head {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      margin-bottom: 12px;
    }}
    .modal-head h3 {{ margin: 0; font-size: 17px; }}
    .close-x {{
      border: 1px solid var(--border);
      background: var(--surface-soft);
      width: 30px;
      height: 30px;
      border-radius: 9px;
      cursor: pointer;
      font-size: 16px;
    }}
    .form-grid {{ display: grid; gap: 10px; }}
    .field label {{ display: block; font-size: 12px; font-weight: 700; color: var(--ink-2); margin-bottom: 4px; }}
    .field input, .field select {{
      width: 100%;
      padding: 8px 10px;
      border-radius: 9px;
      border: 1px solid var(--border-strong);
      font-size: 13px;
      font-family: inherit;
    }}
    .modal-actions {{ display: flex; flex-wrap: wrap; gap: 8px; margin-top: 14px; }}
    .resp-box {{
      margin-top: 10px;
      padding: 10px;
      border-radius: 10px;
      font-size: 12px;
      font-family: Consolas, monospace;
      white-space: pre-wrap;
      word-break: break-all;
      background: #0f172a;
      color: #e2e8f0;
      display: none;
    }}
    .target-grid {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; }}
    .toast {{
      position: fixed;
      bottom: 20px;
      left: 50%;
      transform: translateX(-50%);
      background: rgba(15, 34, 58, 0.96);
      color: #ffffff;
      padding: 9px 15px;
      border-radius: 999px;
      font-size: 12.5px;
      font-weight: 600;
      z-index: 80;
      display: none;
    }}
    .toast.show {{ display: block; }}
  </style>
</head>
<body>
  <div class="wrap">
    <!-- Compact Hero -->
    <header class="hero">
      <div class="hero-row">
        <div style="min-width:0;flex:1;">
          <div class="hero-meta">
            <span>2027/01/24 – 01/30 · 釜山 3 晚 × 首尔 3 晚 · 2 成人 1 间双床</span>
            <span id="server-pill" class="live-pill"><span class="dot-pulse"></span><span>云端每 3 小时自动更新</span></span>
          </div>
          <h1>2027 韩国冬日选房 &amp; 携程系追价看板</h1>
          <p class="hero-sub">
            <span id="hero-hotel-count">16</span> 家精选候选 · 仅追踪海外 Trip.com 实时税前均价（绝不混其他平台）· 点击直达国内携程双床房
            <a id="link-png" href="./latest_chart.png" target="_blank" style="display:none;">查看高清长图 ↗</a>
          </p>
        </div>
        <div class="hero-stat-strip tabular">
          <div>
            <div class="hs-k">最近更新</div>
            <div id="stat-updated" class="hs-v">--</div>
          </div>
          <div class="hs-div"></div>
          <div>
            <div class="hs-k">累计采样</div>
            <div id="stat-snaps" class="hs-v">--</div>
          </div>
        </div>
      </div>

      <!-- Localhost-only controls (hidden completely on GitHub Pages) -->
      <div id="local-bar" class="local-bar">
        <button id="btn-refresh" type="button" class="btn btn-primary" onclick="triggerLiveRefresh()">立即抓取最新报价</button>
        <button type="button" class="btn btn-wechat" onclick="openModal('wechat-modal')">绑定微信 PushPlus</button>
        <button type="button" class="btn btn-ghost" onclick="openModal('targets-modal')">调整目标价</button>
        <a class="btn btn-ghost" href="/wechat_preview" target="_blank">预览微信卡片</a>
      </div>
    </header>

    <!-- Minimal Sticky Control Bar -->
    <div class="controls">
      <div class="seg" role="tablist" aria-label="价格口径">
        <button type="button" class="seg-btn active" data-mode="pretax" onclick="setPriceMode('pretax')">每晚税前</button>
        <button type="button" class="seg-btn" data-mode="total3n" onclick="setPriceMode('total3n')">预估 3 晚含税</button>
      </div>
      <div class="seg" role="tablist" aria-label="城市筛选">
        <button type="button" class="seg-btn active-teal" data-city="all" onclick="setCityTab('all')">全部</button>
        <button type="button" class="seg-btn" data-city="busan" onclick="setCityTab('busan')">釜山</button>
        <button type="button" class="seg-btn" data-city="seoul" onclick="setCityTab('seoul')">首尔</button>
      </div>
    </div>

    <!-- Auto-Swap Banner (visible when a sold-out auto-replacement occurred) -->
    <div id="swap-strip" class="swap-strip"></div>

    <!-- Optional Signal Strip (only visible if drop/target alert exists) -->
    <div id="signal-strip" class="signal-strip"></div>

    <!-- Interactive Dual Line Charts -->
    <section id="charts-stack" class="charts-stack"></section>

    <!-- Editorial Hotel Cards -->
    <section id="hotels-container"></section>

    <!-- Reserve Backup Pool Note -->
    <div id="reserve-note" class="footnote" style="margin-top:22px;color:var(--ink-2);font-weight:600;"></div>

    <!-- Sleek 1-Line Footnote -->
    <footer class="footnote" style="margin-top:8px;">
      仅追踪海外 Trip.com 实时税前均价（绝不混其他平台，浅横虚线为目标价）· 点击卡片直达国内携程双床房 · GitHub Actions 每 3 小时自动巡检
    </footer>
  </div>

  <!-- Localhost-only Modals -->
  <div id="wechat-modal" class="modal-backdrop" onclick="backdropClose(event, 'wechat-modal')">
    <div class="modal">
      <div class="modal-head">
        <h3>绑定微信推送（PushPlus / Server酱）</h3>
        <button type="button" class="close-x" onclick="closeModal('wechat-modal')">×</button>
      </div>
      <div class="form-grid">
        <div class="field"><label for="inp-pp-token">PushPlus Token</label><input id="inp-pp-token" type="text" autocomplete="off" /></div>
        <div class="field"><label for="inp-pp-topic">PushPlus 群组编码 Topic（选填）</label><input id="inp-pp-topic" type="text" autocomplete="off" /></div>
        <div class="field"><label for="inp-sc-key">Server酱 SendKey（选填）</label><input id="inp-sc-key" type="text" autocomplete="off" /></div>
        <div class="field"><label for="inp-drop-cny">降价提醒阈值（税前 CNY/晚）</label><input id="inp-drop-cny" type="number" value="40" /></div>
        <div class="field">
          <label for="inp-push-mode">定时 3h 推送策略</label>
          <select id="inp-push-mode">
            <option value="always">每次 3h 巡检都推行情卡</option>
            <option value="drop_only">仅降价 / 达标时推送</option>
          </select>
        </div>
      </div>
      <div class="modal-actions">
        <button type="button" class="btn btn-light" onclick="saveWeChatConfig(false)">保存配置</button>
        <button id="btn-send-test" type="button" class="btn btn-wechat" onclick="saveWeChatConfig(true)">保存并发送测试卡</button>
      </div>
      <div id="push-resp-box" class="resp-box"></div>
    </div>
  </div>

  <div id="targets-modal" class="modal-backdrop" onclick="backdropClose(event, 'targets-modal')">
    <div class="modal">
      <div class="modal-head">
        <h3>调整候选目标价（税前 CNY/晚）</h3>
        <button type="button" class="close-x" onclick="closeModal('targets-modal')">×</button>
      </div>
      <div id="targets-form" class="target-grid"></div>
      <div class="modal-actions">
        <button type="button" class="btn btn-primary" onclick="saveTargetsConfig()">保存全部目标价</button>
        <button type="button" class="btn btn-light" onclick="closeModal('targets-modal')">取消</button>
      </div>
    </div>
  </div>

  <div id="toast" class="toast"></div>

  <script>
    let DATA = {data_json};
    let SERVER_ONLINE = false;
    const STATE = {{
      priceMode: 'pretax', // 'pretax' | 'total3n'
      cityTab: 'all',      // 'all' | 'busan' | 'seoul'
      selectedHotels: {{ busan: [], seoul: [] }}
    }};

    function esc(s) {{
      return String(s == null ? '' : s)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;');
    }}

    function fmtCny(v) {{
      if (v == null || isNaN(v)) return '--';
      return '¥' + Math.round(v).toLocaleString('zh-CN');
    }}

    function isMobileViewport() {{
      const ua = navigator.userAgent || '';
      return window.innerWidth < 768 || /MicroMessenger|Mobile|Android|iPhone|iPad|iPod/i.test(ua);
    }}

    function getCtripUrl(h) {{
      const urls = h.twin_booking_urls || {{}};
      if (isMobileViewport()) return urls.ctrip_mobile || urls.ctrip_pc || '#';
      return urls.ctrip_pc || urls.ctrip_mobile || '#';
    }}

    function modeMultiplier(hotel) {{
      if (STATE.priceMode === 'total3n') return (hotel.tax_rate || 1.1) * (hotel.nights || 3);
      return 1;
    }}

    function modeUnitLabel() {{
      return STATE.priceMode === 'total3n' ? '预估 3 晚含税' : '每晚税前';
    }}

    function transformVal(val, hotel) {{
      if (val == null || isNaN(val)) return null;
      return Math.round(val * modeMultiplier(hotel));
    }}

    function showToast(msg) {{
      const el = document.getElementById('toast');
      el.textContent = msg;
      el.classList.add('show');
      clearTimeout(window.__toastTimer);
      window.__toastTimer = setTimeout(() => el.classList.remove('show'), 3000);
    }}

    function openModal(id) {{
      if (id === 'wechat-modal') populateWeChatForm();
      if (id === 'targets-modal') populateTargetsForm();
      document.getElementById(id).classList.add('open');
    }}

    function closeModal(id) {{ document.getElementById(id).classList.remove('open'); }}
    function backdropClose(e, id) {{ if (e.target && e.target.id === id) closeModal(id); }}

    function setPriceMode(mode) {{
      STATE.priceMode = mode;
      document.querySelectorAll('[data-mode]').forEach(b => {{
        b.classList.toggle('active', b.getAttribute('data-mode') === mode);
      }});
      renderAll();
    }}

    function setCityTab(city) {{
      STATE.cityTab = city;
      document.querySelectorAll('[data-city]').forEach(b => {{
        b.classList.toggle('active-teal', b.getAttribute('data-city') === city);
      }});
      renderAll();
    }}

    function toggleSelectHotel(city, hotelId) {{
      const arr = STATE.selectedHotels[city] || [];
      const idx = arr.indexOf(hotelId);
      if (idx >= 0) arr.splice(idx, 1);
      else arr.push(hotelId);
      const cityCount = (DATA.hotels || []).filter(h => h.city === city && h.primary_rate != null).length;
      if (cityCount > 0 && arr.length >= cityCount) {{
        STATE.selectedHotels[city] = [];
      }} else {{
        STATE.selectedHotels[city] = arr;
      }}
      renderCharts();
    }}

    function resetSelectHotels(city) {{
      STATE.selectedHotels[city] = [];
      renderCharts();
    }}

    function isLocalHostOrigin() {{
      const h = (location.hostname || '').toLowerCase();
      return location.protocol.startsWith('http') && (h === '127.0.0.1' || h === 'localhost' || h === '::1');
    }}

    function updateRuntimeUI(mode) {{
      SERVER_ONLINE = (mode === 'local');
      const pill = document.getElementById('server-pill');
      const localBar = document.getElementById('local-bar');
      const linkPng = document.getElementById('link-png');

      if (mode === 'local') {{
        pill.className = 'live-pill';
        pill.innerHTML = '<span class="dot-pulse"></span><span>本地服务在线 :8765</span>';
        localBar.style.display = 'flex';
        linkPng.style.display = 'inline';
      }} else if (mode === 'cloud') {{
        pill.className = 'live-pill';
        pill.innerHTML = '<span class="dot-pulse"></span><span>云端每 3 小时自动更新 · GitHub Actions</span>';
        localBar.style.display = 'none';
        linkPng.style.display = 'inline';
      }} else {{
        pill.className = 'live-pill offline';
        pill.innerHTML = '<span>静态快照</span>';
        localBar.style.display = 'none';
        linkPng.style.display = 'none';
      }}
    }}

    async function probeServer() {{
      if (location.protocol === 'file:') {{
        updateRuntimeUI('offline');
        return;
      }}
      if (!isLocalHostOrigin()) {{
        updateRuntimeUI('cloud');
        return;
      }}
      try {{
        const res = await fetch('/api/status', {{ cache: 'no-store' }});
        if (!res.ok) throw new Error('HTTP ' + res.status);
        const fresh = await res.json();
        if (fresh && Array.isArray(fresh.hotels)) {{
          DATA = fresh;
          updateRuntimeUI('local');
          renderAll();
          return;
        }}
      }} catch (err) {{
        updateRuntimeUI('offline');
      }}
    }}

    async function triggerLiveRefresh() {{
      if (!SERVER_ONLINE) return;
      const btn = document.getElementById('btn-refresh');
      btn.disabled = true;
      btn.textContent = '抓取中...';
      try {{
        const res = await fetch('/api/refresh', {{ method: 'POST' }});
        const out = await res.json();
        if (!res.ok || !out.ok) throw new Error(out.error || '抓价失败');
        DATA = out.data;
        renderAll();
        showToast('已更新 ' + out.success_count + '/' + out.total_count + ' 家报价');
      }} catch (err) {{
        showToast('抓价出错：' + err.message);
      }} finally {{
        btn.disabled = false;
        btn.textContent = '立即抓取最新报价';
      }}
    }}

    function populateWeChatForm() {{
      const cfg = DATA.config || {{}};
      document.getElementById('inp-pp-token').value = cfg.pushplus_token || '';
      document.getElementById('inp-pp-topic').value = cfg.pushplus_topic || '';
      document.getElementById('inp-sc-key').value = cfg.serverchan_sendkey || '';
      document.getElementById('inp-drop-cny').value = cfg.drop_alert_cny != null ? cfg.drop_alert_cny : 40;
      document.getElementById('inp-push-mode').value = cfg.push_mode || 'always';
      const box = document.getElementById('push-resp-box');
      box.style.display = 'none';
      box.textContent = '';
    }}

    function populateTargetsForm() {{
      document.getElementById('targets-form').innerHTML = (DATA.hotels || []).map(h => `
        <div class="field">
          <label for="tgt-${{esc(h.id)}}" style="display:flex;align-items:center;gap:6px;">
            <span class="swatch" style="background:${{esc(h.color)}};"></span>
            <span>${{esc(h.name)}}</span>
          </label>
          <input id="tgt-${{esc(h.id)}}" type="number" min="100" max="5000" step="10" value="${{h.target_price_cny || 0}}" />
        </div>
      `).join('');
    }}

    async function saveWeChatConfig(sendTest) {{
      if (!SERVER_ONLINE) return;
      const body = {{
        pushplus_token: document.getElementById('inp-pp-token').value.trim(),
        pushplus_topic: document.getElementById('inp-pp-topic').value.trim(),
        serverchan_sendkey: document.getElementById('inp-sc-key').value.trim(),
        drop_alert_cny: Number(document.getElementById('inp-drop-cny').value) || 40,
        push_mode: document.getElementById('inp-push-mode').value
      }};
      const respBox = document.getElementById('push-resp-box');
      try {{
        const res = await fetch(sendTest ? '/api/test-push' : '/api/config', {{
          method: 'POST',
          headers: {{ 'Content-Type': 'application/json' }},
          body: JSON.stringify(body)
        }});
        const out = await res.json();
        if (out.data) {{ DATA = out.data; renderAll(); }}
        respBox.style.display = 'block';
        respBox.textContent = JSON.stringify(sendTest ? out.push_results || out : out, null, 2);
        showToast(out.ok ? (sendTest ? '测试卡已发送，请查看微信' : '配置已保存') : (out.error || '操作失败'));
      }} catch (err) {{
        respBox.style.display = 'block';
        respBox.textContent = '请求失败: ' + err.message;
      }}
    }}

    async function saveTargetsConfig() {{
      if (!SERVER_ONLINE) return;
      const targets = {{}};
      (DATA.hotels || []).forEach(h => {{
        const el = document.getElementById('tgt-' + h.id);
        if (el) targets[h.id] = Math.max(0, Math.round(Number(el.value) || 0));
      }});
      const res = await fetch('/api/config', {{
        method: 'POST',
        headers: {{ 'Content-Type': 'application/json' }},
        body: JSON.stringify({{ target_prices: targets }})
      }});
      const out = await res.json();
      if (out.ok && out.data) {{
        DATA = out.data;
        renderAll();
        closeModal('targets-modal');
        showToast('目标价已更新');
      }}
    }}

    function renderHeaderAndSignal() {{
      const latest = DATA.latest_snapshot || {{}};
      document.getElementById('stat-updated').textContent = latest.fetched_at ? latest.fetched_at.slice(5, 16) : '--';
      document.getElementById('stat-snaps').textContent = (DATA.snapshot_count || 0) + ' 次';
      const hcEl = document.getElementById('hero-hotel-count');
      if (hcEl) hcEl.textContent = String((DATA.hotels || []).length || 16);

      const swaps = DATA.recent_swaps || [];
      const swapStrip = document.getElementById('swap-strip');
      if (swaps.length) {{
        swapStrip.innerHTML = swaps.map(sw => {{
          const pTxt = sw.new_primary_rate != null ? (' ' + fmtCny(sw.new_primary_rate) + '/晚') : '';
          return `<div>🔄 满房自动替换：原「${{esc(sw.old_hotel_name)}}」${{esc(sw.reason || '连续2轮无房已自动替换')}}，已自动替补「${{esc(sw.new_hotel_name)}}」${{pTxt}}</div>`;
        }}).join('');
        swapStrip.style.display = 'block';
      }} else {{
        swapStrip.style.display = 'none';
      }}

      const signals = [];
      (DATA.hotels || []).forEach(h => {{
        const pr = h.primary_rate;
        if (h.sold_out_badge) {{
          signals.push(`${{h.name}} ${{h.sold_out_badge}}`);
        }} else if (pr != null && h.is_drop_alert && h.prev_delta != null) {{
          signals.push(`${{h.name}} 较上次降 ¥${{Math.abs(Math.round(h.prev_delta))}}/晚${{h.is_target_hit ? '（已达目标价）' : ''}}`);
        }} else if (pr != null && h.is_target_hit) {{
          signals.push(`${{h.name}} Trip.com 现价 ${{fmtCny(transformVal(pr, h))}} 已达目标价`);
        }}
      }});
      const strip = document.getElementById('signal-strip');
      if (signals.length) {{
        strip.textContent = '价格与房态提醒：' + signals.join(' · ');
        strip.style.display = 'block';
      }} else {{
        strip.style.display = 'none';
      }}

      const bs = DATA.backup_summary || {{}};
      const resEl = document.getElementById('reserve-note');
      if (resEl) {{
        const bc = bs.busan_count || 0;
        const sc = bs.seoul_count || 0;
        const th = bs.threshold || 2;
        if (bc > 0 || sc > 0) {{
          const bList = (bs.busan_names || []).join(' / ');
          const sList = (bs.seoul_names || []).join(' / ');
          resEl.textContent = `备选替补池：釜山 ${{bc}} 家${{bList ? '（' + bList + '）' : ''}} · 首尔 ${{sc}} 家${{sList ? '（' + sList + '）' : ''}}，任一酒店连续 ${{th}} 轮无房自动顶上`;
          resEl.style.display = 'block';
        }} else {{
          resEl.style.display = 'none';
        }}
      }}
    }}

    function niceTicks(minV, maxV, count) {{
      const minSpan = STATE.priceMode === 'total3n' ? 240 : 80;
      if ((maxV - minV) < minSpan) {{
        const mid = (minV + maxV) / 2;
        minV = Math.max(0, mid - minSpan / 2);
        maxV = minV + minSpan;
      }}
      const rawStep = (maxV - minV) / Math.max(2, count);
      const mag = Math.pow(10, Math.floor(Math.log10(rawStep)));
      const norm = rawStep / mag;
      let step = mag;
      if (norm <= 1) step = mag;
      else if (norm <= 2) step = 2 * mag;
      else if (norm <= 2.5) step = 2.5 * mag;
      else if (norm <= 5) step = 5 * mag;
      else step = 10 * mag;
      const start = Math.max(0, Math.floor(minV / step) * step);
      const end = Math.ceil(maxV / step) * step;
      const ticks = [];
      for (let v = start; v <= end + 0.001; v += step) ticks.push(Math.round(v));
      return {{ min: start, max: end, ticks }};
    }}

    function buildCityChartHTML(city, cityTitle, dateSpan, pillColor) {{
      const hotels = (DATA.hotels || []).filter(h => h.city === city);
      const snaps = DATA.snapshots || [];
      const selected = STATE.selectedHotels[city] || [];
      const hasFilter = selected.length > 0;
      const W = 860, H = 360;
      const padL = 72, padR = 26, padT = 22, padB = 40;
      const plotW = W - padL - padR;
      const plotH = H - padT - padB;

      const vals = [];
      hotels.forEach(h => {{
        if (hasFilter && !selected.includes(h.id)) return;
        let hasPts = false;
        (h.history || []).forEach(pt => {{
          const rawP = pt.trip_rate != null ? pt.trip_rate : pt.primary_rate;
          const tv = transformVal(rawP, h);
          if (tv != null) {{
            vals.push(tv);
            hasPts = true;
          }}
        }});
        if (hasPts && h.target_price_cny > 0) vals.push(transformVal(h.target_price_cny, h));
      }});
      if (!vals.length) {{
        hotels.forEach(h => {{
          (h.history || []).forEach(pt => {{
            const rawP = pt.trip_rate != null ? pt.trip_rate : pt.primary_rate;
            const tv = transformVal(rawP, h);
            if (tv != null) vals.push(tv);
          }});
        }});
      }}
      const rawMin = vals.length ? Math.min.apply(null, vals) : 500;
      const rawMax = vals.length ? Math.max.apply(null, vals) : 1600;
      const padSpan = Math.max(40, (rawMax - rawMin) * 0.13);
      const yAxis = niceTicks(Math.max(0, rawMin - padSpan), rawMax + padSpan, 6);
      const yRange = Math.max(1, yAxis.max - yAxis.min);
      const yOf = v => padT + plotH - ((v - yAxis.min) / yRange) * plotH;

      const nSnaps = snaps.length;
      const xOf = idx => nSnaps <= 1 ? padL + plotW * 0.56 : padL + 22 + (idx / (nSnaps - 1)) * (plotW - 44);

      const svgParts = [];
      yAxis.ticks.forEach(t => {{
        const y = yOf(t);
        svgParts.push(`<line x1="${{padL}}" y1="${{y.toFixed(1)}}" x2="${{W - padR}}" y2="${{y.toFixed(1)}}" stroke="#e4ecf4" stroke-width="1" />`);
        svgParts.push(`<text x="${{padL - 10}}" y="${{(y + 4).toFixed(1)}}" text-anchor="end" fill="#64748b" font-size="11.5" font-weight="600">${{fmtCny(t)}}</text>`);
      }});

      // Subtle dashed target reference lines (only for hotels with plotted Trip.com data)
      hotels.forEach(h => {{
        if (!h.target_price_cny) return;
        const hasTripPts = (h.history || []).some(pt => (pt.trip_rate != null || pt.primary_rate != null));
        if (!hasTripPts) return;
        if (hasFilter && !selected.includes(h.id)) return;
        const y = yOf(transformVal(h.target_price_cny, h));
        if (y < padT || y > H - padB) return;
        const op = hasFilter ? '0.46' : '0.20';
        svgParts.push(`<line x1="${{padL}}" y1="${{y.toFixed(1)}}" x2="${{W - padR}}" y2="${{y.toFixed(1)}}" stroke="${{h.color}}" stroke-opacity="${{op}}" stroke-width="1.2" stroke-dasharray="4 5" />`);
      }});

      const snapIndexMap = {{}};
      snaps.forEach((s, i) => {{ snapIndexMap[s.id] = i; }});

      // Draw dimmed curves first, then highlighted curves on top (PURE SOLID Trip.com curves only!)
      const ordered = hotels.slice().sort((a, b) => {{
        const aSel = !hasFilter || selected.includes(a.id) ? 1 : 0;
        const bSel = !hasFilter || selected.includes(b.id) ? 1 : 0;
        return aSel - bSel;
      }});

      ordered.forEach(h => {{
        const isSel = !hasFilter || selected.includes(h.id);
        const opacity = isSel ? 1 : 0.13;
        const pts = (h.history || [])
          .filter(pt => (pt.trip_rate != null || pt.primary_rate != null) && snapIndexMap[pt.snapshot_id] != null)
          .map(pt => {{
            const sIdx = snapIndexMap[pt.snapshot_id];
            const rawP = pt.trip_rate != null ? pt.trip_rate : pt.primary_rate;
            return {{ sIdx, x: xOf(sIdx), y: yOf(transformVal(rawP, h)), pt }};
          }});

        if (pts.length === 1) {{
          const p = pts[0];
          svgParts.push(`<circle cx="${{p.x.toFixed(1)}}" cy="${{p.y.toFixed(1)}}" r="9" fill="${{h.color}}" fill-opacity="0.18" opacity="${{opacity}}" />`);
          svgParts.push(`<circle cx="${{p.x.toFixed(1)}}" cy="${{p.y.toFixed(1)}}" r="5.4" fill="${{h.color}}" stroke="#ffffff" stroke-width="2.3" opacity="${{opacity}}" />`);
        }} else if (pts.length >= 2) {{
          const d = pts.map((p, i) => (i === 0 ? 'M' : 'L') + p.x.toFixed(1) + ',' + p.y.toFixed(1)).join(' ');
          const sw = (hasFilter && isSel) ? 3.4 : (isSel ? 2.5 : 1.8);
          svgParts.push(`<path d="${{d}}" fill="none" stroke="${{h.color}}" stroke-width="${{sw}}" stroke-linecap="round" stroke-linejoin="round" opacity="${{opacity}}" />`);
          const showAllDots = pts.length <= 28;
          pts.forEach((p, idx) => {{
            if (showAllDots || idx === pts.length - 1) {{
              const isLast = idx === pts.length - 1;
              svgParts.push(`<circle cx="${{p.x.toFixed(1)}}" cy="${{p.y.toFixed(1)}}" r="${{isLast ? 4.8 : 3.0}}" fill="${{h.color}}" stroke="#ffffff" stroke-width="${{isLast ? 2 : 1.2}}" opacity="${{opacity}}" />`);
            }}
          }});
        }}
      }});

      if (nSnaps > 0) {{
        const step = Math.max(1, Math.ceil(nSnaps / 6));
        const idxs = [];
        for (let i = 0; i < nSnaps; i += step) idxs.push(i);
        if (idxs[idxs.length - 1] !== nSnaps - 1) idxs.push(nSnaps - 1);
        idxs.forEach(i => {{
          const lbl = snaps[i].label || (snaps[i].fetched_at || '').slice(5, 16);
          svgParts.push(`<text x="${{xOf(i).toFixed(1)}}" y="${{H - 12}}" text-anchor="middle" fill="#64748b" font-size="11" font-weight="600">${{esc(lbl)}}</text>`);
        }});
      }}

      svgParts.push(`<line id="crosshair-${{city}}" x1="0" y1="${{padT}}" x2="0" y2="${{H - padB}}" stroke="#0f223a" stroke-opacity="0.32" stroke-width="1.2" stroke-dasharray="3 3" style="display:none;" />`);
      if (nSnaps > 0) {{
        snaps.forEach((s, i) => {{
          const cx = xOf(i);
          const halfW = nSnaps <= 1 ? plotW / 2 : Math.max(12, (plotW - 44) / Math.max(1, nSnaps - 1) / 2);
          const rx = Math.max(padL, cx - halfW);
          const rw = Math.min(W - padR, cx + halfW) - rx;
          svgParts.push(`<rect x="${{rx.toFixed(1)}}" y="${{padT}}" width="${{Math.max(8, rw).toFixed(1)}}" height="${{plotH}}" fill="transparent" style="cursor:crosshair;" onmouseenter="showChartTip('${{city}}',${{i}},${{cx.toFixed(1)}},event)" onmousemove="moveChartTip('${{city}}',event)" onclick="showChartTip('${{city}}',${{i}},${{cx.toFixed(1)}},event)" />`);
        }});
      }}

      const tripHotelsCount = hotels.filter(h => h.primary_rate != null).length;
      const resetBtn = `<button type="button" class="legend-reset ${{hasFilter ? 'can-reset' : 'all-active'}}" onclick="resetSelectHotels('${{city}}')">全部显示${{hasFilter ? ' (' + selected.length + '/' + tripHotelsCount + ')' : ''}}</button>`;
      const sortedLegend = hotels.slice().sort((a, b) => {{
        const av = a.primary_rate != null ? a.primary_rate : 9e9;
        const bv = b.primary_rate != null ? b.primary_rate : 9e9;
        return av - bv;
      }});
      const legendHTML = resetBtn + sortedLegend.map(h => {{
        const rawP = h.primary_rate;
        const hasTrip = rawP != null;
        if (!hasTrip) {{
          return `
            <span class="legend-chip no-quote" title="海外 Trip.com 暂无实时报价，请点击下方卡片直达国内携程双床房">
              <span class="swatch-muted"></span>
              <span>${{esc(h.name)}}</span>
              <span class="no-trip-cap">Trip.com暂无</span>
            </span>
          `;
        }}
        const isFocused = hasFilter && selected.includes(h.id);
        const isDim = hasFilter && !selected.includes(h.id);
        return `
          <button type="button" class="legend-chip ${{isFocused ? 'focused' : ''}} ${{isDim ? 'dim' : ''}}" onclick="toggleSelectHotel('${{city}}','${{esc(h.id)}}')">
            <span class="swatch-line" style="color:${{esc(h.color)}};"></span>
            <span>${{esc(h.name)}}</span>
            <strong class="tabular" style="color:${{esc(h.color)}};">${{fmtCny(transformVal(rawP, h))}}</strong>
          </button>
        `;
      }}).join('');

      return `
        <article class="card chart-card">
          <div class="chart-head">
            <h2 class="chart-title">
              <span class="city-tag" style="background:${{pillColor}};">${{cityTitle}} · ${{hotels.length}} 家</span>
              <span>${{dateSpan}}</span>
            </h2>
            <span class="chart-meta">${{modeUnitLabel()}} · 仅海外 Trip.com 实线 · 点酒店名高亮/多选对比</span>
          </div>
          <div class="legend-bar">${{legendHTML}}</div>
          <div class="svg-box" id="svgbox-${{city}}" onmouseleave="hideChartTip('${{city}}')">
            <svg viewBox="0 0 ${{W}} ${{H}}" role="img" aria-label="${{cityTitle}}酒店Trip.com价格折线图">
              ${{svgParts.join('')}}
            </svg>
            <div id="tip-${{city}}" class="chart-tooltip"></div>
          </div>
        </article>
      `;
    }}

    function showChartTip(city, snapIdx, cx, evt) {{
      const snap = (DATA.snapshots || [])[snapIdx];
      if (!snap) return;
      const line = document.getElementById('crosshair-' + city);
      if (line) {{
        line.setAttribute('x1', cx);
        line.setAttribute('x2', cx);
        line.style.display = 'block';
      }}
      const rows = (DATA.hotels || []).filter(h => h.city === city).map(h => {{
        const pt = (h.history || []).find(p => p.snapshot_id === snap.id);
        const rawP = pt ? (pt.trip_rate != null ? pt.trip_rate : pt.primary_rate) : null;
        return {{ h, val: rawP != null ? transformVal(rawP, h) : null }};
      }}).filter(r => r.val != null).sort((a, b) => a.val - b.val);

      const selected = STATE.selectedHotels[city] || [];
      const hasFilter = selected.length > 0;
      const tip = document.getElementById('tip-' + city);
      tip.innerHTML = `
        <div class="tt-time">${{esc(snap.fetched_at.slice(5, 16))}} · Trip.com · ${{modeUnitLabel()}}</div>
        ${{rows.length ? rows.map(r => `
          <div class="tt-row ${{hasFilter && !selected.includes(r.h.id) ? 'tt-dim' : ''}}">
            <span class="tt-name"><span class="swatch-line" style="color:${{esc(r.h.color)}};width:12px;"></span>${{esc(r.h.name)}}</span>
            <span class="tt-val tabular">${{fmtCny(r.val)}}</span>
          </div>
        `).join('') : '<div class="tt-row"><span class="tt-name">该时刻暂无 Trip.com 报价</span></div>'}}
      `;
      tip.style.display = 'block';
      positionTip(city, evt);
    }}

    function moveChartTip(city, evt) {{ positionTip(city, evt); }}

    function positionTip(city, evt) {{
      const box = document.getElementById('svgbox-' + city);
      const tip = document.getElementById('tip-' + city);
      if (!box || !tip || tip.style.display === 'none') return;
      const rect = box.getBoundingClientRect();
      const relX = (evt.clientX || rect.left + rect.width / 2) - rect.left;
      const relY = (evt.clientY || rect.top + 60) - rect.top;
      const tipW = tip.offsetWidth || 220;
      const tipH = tip.offsetHeight || 120;
      let left = relX + 14;
      if (left + tipW > rect.width - 8) left = Math.max(8, relX - tipW - 14);
      let top = Math.max(8, Math.min(rect.height - tipH - 8, relY - 20));
      tip.style.left = left + 'px';
      tip.style.top = top + 'px';
    }}

    function hideChartTip(city) {{
      const line = document.getElementById('crosshair-' + city);
      if (line) line.style.display = 'none';
      const tip = document.getElementById('tip-' + city);
      if (tip) tip.style.display = 'none';
    }}

    function renderCharts() {{
      const stack = document.getElementById('charts-stack');
      let html = '';
      if (STATE.cityTab === 'all' || STATE.cityTab === 'busan') {{
        html += buildCityChartHTML('busan', '釜山 · 海云台', '1/24 – 1/27（3 晚）', '#0e7490');
      }}
      if (STATE.cityTab === 'all' || STATE.cityTab === 'seoul') {{
        html += buildCityChartHTML('seoul', '首尔 · 精选', '1/27 – 1/30（3 晚）', '#1d4ed8');
      }}
      stack.innerHTML = html;
    }}

    function renderHotelCard(h) {{
      const rawP = h.primary_rate;
      const hasPrice = rawP != null;
      const mainVal = hasPrice ? transformVal(rawP, h) : null;
      const altText = !hasPrice
        ? ''
        : (STATE.priceMode === 'total3n'
          ? `税前 ${{fmtCny(rawP)}}/晚`
          : `3 晚含税约 ${{fmtCny(h.est_3n_total)}}`);

      const flags = [];
      if (h.sold_out_badge) {{
        const cls = h.sold_out_status === 'exhausted' ? 'bad' : 'warn';
        flags.push(`<span class="delta-pill ${{cls}}">${{esc(h.sold_out_badge)}}</span>`);
      }} else if (hasPrice) {{
        const d = h.prev_delta != null ? Math.round(h.prev_delta) : 0;
        if (d < 0 && h.is_target_hit) {{
          flags.push(`<span class="delta-pill good">降 ¥${{Math.abs(d)}} · 达标</span>`);
        }} else if (d < 0) {{
          flags.push(`<span class="delta-pill good">降 ¥${{Math.abs(d)}}</span>`);
        }} else if (d > 0) {{
          flags.push(`<span class="delta-pill bad">涨 ¥${{d}}</span>`);
        }} else if (h.is_target_hit) {{
          flags.push(`<span class="delta-pill good">达目标价</span>`);
        }}
      }}

      const priceColInner = hasPrice
        ? `
          <div class="price-main tabular" style="color:${{esc(h.color)}};">${{fmtCny(mainVal)}}</div>
          <div class="price-unit">${{STATE.priceMode === 'total3n' ? 'Trip.com · 预估 3 晚含税' : 'Trip.com · 每晚税前'}}</div>
          <div class="price-alt tabular">${{altText}}</div>
          ${{flags.length ? `<div class="price-flags">${{flags.join('')}}</div>` : ''}}
        `
        : `
          <div class="price-main tabular" style="color:#94a3b8;">--</div>
          <div class="no-trip-badge">Trip.com 暂无报价 · 请点携程直查</div>
          ${{flags.length ? `<div class="price-flags">${{flags.join('')}}</div>` : ''}}
        `;

      const photoFile = h.photo_file || (h.id + '.jpg');
      const photoSrc = h.photo_data_uri || ('./hotel_photos/' + photoFile);
      const photoCap = h.photo_caption || (h.name + ' · 客房实拍');
      const privBadge = h.privacy_badge
        ? `<div class="hcard-privacy ${{h.privacy_warn ? 'warn' : ''}}">${{esc(h.privacy_badge)}}</div>`
        : '';

      return `
        <article class="hcard">
          <div class="hcard-accent" style="background:${{esc(h.color)}};"></div>
          <div class="hcard-photo-wrap">
            <img class="hcard-photo" src="${{esc(photoSrc)}}" alt="${{esc(h.name)}} 实拍双床房" loading="lazy" onerror="this.parentElement.style.display='none'" />
            <div class="hcard-photo-scrim"></div>
            <span class="hcard-photo-cap">${{esc(photoCap)}}</span>
          </div>
          <div class="hcard-body">
            <div class="hcard-top">
              <div style="min-width:0;flex:1;">
                <h3 class="hcard-name">${{esc(h.name)}}</h3>
                <div class="hcard-en">${{esc(h.name_en)}}</div>
                ${{privBadge}}
                <div class="hcard-highlight">${{esc(h.highlight_title || '')}}</div>
              </div>
              <div class="price-col">
                ${{priceColInner}}
              </div>
            </div>

            <div class="editorial-why">
              <span class="editorial-label">为什么选它</span>${{esc(h.why_pick || '')}}
            </div>

            <div class="editorial-tradeoff">
              <span class="editorial-label">双床与取舍</span>${{esc(h.twin_tradeoff || '')}}
            </div>

            <div class="card-action">
              <a class="ctrip-cta" data-hotel-id="${{esc(h.id)}}" href="${{esc(getCtripUrl(h))}}" target="_blank" rel="noopener">去携程查双床房 ↗</a>
            </div>
          </div>
        </article>
      `;
    }}

    function renderHotels() {{
      const container = document.getElementById('hotels-container');
      const hotels = DATA.hotels || [];
      let html = '';
      const showBusan = STATE.cityTab === 'all' || STATE.cityTab === 'busan';
      const showSeoul = STATE.cityTab === 'all' || STATE.cityTab === 'seoul';
      if (showBusan) {{
        const list = hotels.filter(h => h.city === 'busan');
        html += `
          <div class="city-banner busan first-city">
            <h2>釜山 · 海云台（${{list.length}} 家候选）</h2>
            <span class="city-banner-date">2027/01/24 – 01/27 · 3 晚</span>
          </div>
          <div class="cards-grid">${{list.map(renderHotelCard).join('')}}</div>
        `;
      }}
      if (showSeoul) {{
        const list = hotels.filter(h => h.city === 'seoul');
        const sepRule = showBusan ? '<hr class="city-divider-rule" />' : '';
        const firstCls = showBusan ? '' : ' first-city';
        html += `
          ${{sepRule}}
          <div class="city-banner seoul${{firstCls}}">
            <h2>首尔 · 精选（${{list.length}} 家候选）</h2>
            <span class="city-banner-date">2027/01/27 – 01/30 · 3 晚</span>
          </div>
          <div class="cards-grid">${{list.map(renderHotelCard).join('')}}</div>
        `;
      }}
      container.innerHTML = html;
    }}

    function refreshCtripLinksForViewport() {{
      const map = {{}};
      (DATA.hotels || []).forEach(h => {{ map[h.id] = h; }});
      document.querySelectorAll('.ctrip-cta[data-hotel-id]').forEach(a => {{
        const h = map[a.getAttribute('data-hotel-id')];
        if (h) a.setAttribute('href', getCtripUrl(h));
      }});
    }}

    function renderAll() {{
      renderHeaderAndSignal();
      renderCharts();
      renderHotels();
    }}

    window.addEventListener('resize', refreshCtripLinksForViewport);
    renderAll();
    probeServer();
  </script>
</body>
</html>
"""


def _payload_with_inlined_photos(payload: Dict[str, Any], photos_dir: Path | None) -> Dict[str, Any]:
    if not photos_dir or not photos_dir.exists():
        return payload
    cloned = dict(payload)
    hotels = []
    for h in payload.get("hotels") or []:
        hc = dict(h)
        fname = hc.get("photo_file") or f"{hc.get('id', '')}.jpg"
        fp = photos_dir / fname
        if fp.exists() and fp.is_file():
            b64 = base64.b64encode(fp.read_bytes()).decode("ascii")
            hc["photo_data_uri"] = f"data:image/jpeg;base64,{b64}"
        hotels.append(hc)
    cloned["hotels"] = hotels
    return cloned


def write_dashboard_files(
    payload: Dict[str, Any],
    out_path: Path,
    copy_path: Path | None = None,
    docs_path: Path | None = None,
    photos_dir: Path | None = None,
) -> None:
    # Keep docs/index.html & out/hotel_price_dashboard.html ultra-lightweight using ./hotel_photos/*.jpg
    html = build_dashboard_html(payload)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html, encoding="utf-8")
    if docs_path:
        docs_path.parent.mkdir(parents=True, exist_ok=True)
        docs_path.write_text(html, encoding="utf-8")
    # For standalone brain artifact copy (no sibling hotel_photos folder), inline data URIs cleanly
    if copy_path and copy_path.parent.exists():
        standalone_html = build_dashboard_html(_payload_with_inlined_photos(payload, photos_dir))
        copy_path.write_text(standalone_html, encoding="utf-8")
