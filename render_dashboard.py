# -*- coding: utf-8 -*-
"""
Generates standalone Nordic-winter mobile-first interactive H5 dashboard HTML
(zero external CDN dependencies; pure inline CSS + interactive SVG charts +
live localhost:8765 API controls for refresh, target prices, and WeChat PushPlus).
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict


def _safe_json_for_script(data: Any) -> str:
    """Serialize JSON safely for embedding inside an HTML <script> tag."""
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return raw.replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


def build_dashboard_html(payload: Dict[str, Any]) -> str:
    data_json = _safe_json_for_script(payload)
    title = payload.get("project_title") or "2027 韩国冬日酒店 6h 价格折线追踪"
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover" />
  <title>{title}</title>
  <style>
    :root {{
      --bg: #eef4f9;
      --surface: #ffffff;
      --surface-soft: #f6f9fc;
      --ink: #0f2137;
      --ink-2: #334a63;
      --muted: #60758c;
      --border: #d9e4ef;
      --border-strong: #c0d2e4;
      --primary: #0e7490;
      --primary-deep: #0b566b;
      --primary-soft: rgba(14, 116, 144, 0.10);
      --accent: #2563eb;
      --good: #059669;
      --good-soft: rgba(5, 150, 105, 0.11);
      --bad: #dc2626;
      --bad-soft: rgba(220, 38, 38, 0.10);
      --warn: #d97706;
      --warn-soft: rgba(217, 119, 6, 0.12);
      --navy: #0f223a;
      --navy-2: #183456;
      --radius-xl: 22px;
      --radius-lg: 16px;
      --radius-md: 12px;
      --shadow-sm: 0 2px 10px rgba(15, 33, 55, 0.05);
      --shadow-md: 0 10px 30px rgba(15, 33, 55, 0.08);
    }}
    * {{ box-sizing: border-box; }}
    html {{ -webkit-text-size-adjust: 100%; scroll-behavior: smooth; }}
    body {{
      margin: 0;
      padding: 0;
      background:
        radial-gradient(900px 500px at 95% -5%, rgba(14, 116, 144, 0.11), transparent 60%),
        radial-gradient(700px 460px at -5% 18%, rgba(37, 99, 235, 0.07), transparent 60%),
        var(--bg);
      color: var(--ink);
      font-family: "Microsoft YaHei UI", "Microsoft YaHei", -apple-system, BlinkMacSystemFont, "PingFang SC", "Segoe UI", sans-serif;
      line-height: 1.5;
      -webkit-font-smoothing: antialiased;
    }}
    .wrap {{
      max-width: 1140px;
      margin: 0 auto;
      padding: 16px 14px 48px;
    }}
    @media (min-width: 640px) {{
      .wrap {{ padding: 24px 22px 60px; }}
    }}
    .tabular {{ font-variant-numeric: tabular-nums; }}

    /* Hero Masthead */
    .hero {{
      background:
        radial-gradient(110% 100% at 100% 0%, rgba(56, 189, 248, 0.22), transparent 55%),
        linear-gradient(135deg, #0c1d33 0%, #132c4c 60%, #153957 100%);
      color: #f8fbff;
      border-radius: var(--radius-xl);
      padding: 20px 18px;
      box-shadow: var(--shadow-md);
      border: 1px solid rgba(148, 197, 240, 0.18);
      margin-bottom: 14px;
    }}
    @media (min-width: 640px) {{
      .hero {{ padding: 26px 28px; }}
    }}
    .hero-top {{
      display: flex;
      flex-wrap: wrap;
      align-items: flex-start;
      justify-content: space-between;
      gap: 14px;
    }}
    .hero-badges {{
      display: flex;
      flex-wrap: wrap;
      gap: 7px;
      margin-bottom: 10px;
    }}
    .pill {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
      font-size: 12px;
      font-weight: 600;
      padding: 4px 10px;
      border-radius: 999px;
      border: 1px solid rgba(255, 255, 255, 0.18);
      background: rgba(255, 255, 255, 0.08);
      color: #dbeafe;
      white-space: nowrap;
    }}
    .pill-live {{
      border-color: rgba(52, 211, 153, 0.45);
      background: rgba(16, 185, 129, 0.18);
      color: #a7f3d0;
    }}
    .pill-offline {{
      border-color: rgba(251, 191, 36, 0.45);
      background: rgba(245, 158, 11, 0.16);
      color: #fde68a;
    }}
    .dot-pulse {{
      width: 7px;
      height: 7px;
      border-radius: 50%;
      background: #34d399;
      box-shadow: 0 0 0 4px rgba(52, 211, 153, 0.22);
      display: inline-block;
    }}
    .dot-offline {{
      width: 7px;
      height: 7px;
      border-radius: 50%;
      background: #fbbf24;
      display: inline-block;
    }}
    .hero h1 {{
      margin: 0;
      font-size: 22px;
      line-height: 1.25;
      letter-spacing: -0.01em;
      font-weight: 700;
    }}
    @media (min-width: 640px) {{
      .hero h1 {{ font-size: 28px; }}
    }}
    .hero-sub {{
      margin: 8px 0 0;
      font-size: 13px;
      color: #bfd4ea;
      max-width: 680px;
    }}
    .hero-stats {{
      display: grid;
      grid-template-columns: repeat(3, minmax(84px, 1fr));
      gap: 8px;
      min-width: 260px;
    }}
    .stat-box {{
      background: rgba(255, 255, 255, 0.08);
      border: 1px solid rgba(255, 255, 255, 0.14);
      border-radius: 13px;
      padding: 9px 11px;
    }}
    .stat-k {{
      font-size: 11px;
      color: #9ec0e0;
    }}
    .stat-v {{
      font-size: 15px;
      font-weight: 700;
      color: #ffffff;
      margin-top: 2px;
    }}
    .hero-actions {{
      display: flex;
      flex-wrap: wrap;
      gap: 9px;
      margin-top: 16px;
      padding-top: 14px;
      border-top: 1px solid rgba(255, 255, 255, 0.12);
    }}
    .btn {{
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 7px;
      border: 1px solid transparent;
      border-radius: 12px;
      padding: 9px 14px;
      font-size: 13px;
      font-weight: 600;
      cursor: pointer;
      text-decoration: none;
      transition: transform 0.12s ease, background 0.16s ease, border-color 0.16s ease, opacity 0.16s ease;
      font-family: inherit;
    }}
    .btn:active {{ transform: scale(0.98); }}
    .btn:disabled {{ opacity: 0.6; cursor: not-allowed; }}
    .btn-primary {{
      background: #38bdf8;
      color: #082032;
      border-color: #7dd3fc;
    }}
    .btn-primary:hover {{ background: #7dd3fc; }}
    .btn-wechat {{
      background: #10b981;
      color: #042f2e;
      border-color: #34d399;
    }}
    .btn-wechat:hover {{ background: #34d399; }}
    .btn-ghost {{
      background: rgba(255, 255, 255, 0.10);
      color: #e6f1fc;
      border-color: rgba(255, 255, 255, 0.22);
    }}
    .btn-ghost:hover {{ background: rgba(255, 255, 255, 0.18); }}
    .btn-light {{
      background: var(--surface);
      color: var(--ink);
      border-color: var(--border);
    }}
    .btn-light:hover {{ border-color: var(--primary); color: var(--primary); }}

    /* Sticky Controls */
    .controls {{
      position: sticky;
      top: 8px;
      z-index: 30;
      background: rgba(255, 255, 255, 0.92);
      backdrop-filter: blur(12px);
      -webkit-backdrop-filter: blur(12px);
      border: 1px solid var(--border);
      border-radius: 18px;
      padding: 10px 12px;
      margin-bottom: 14px;
      box-shadow: var(--shadow-sm);
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
    }}
    .seg {{
      display: inline-flex;
      background: var(--surface-soft);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 3px;
      gap: 3px;
      max-width: 100%;
      overflow-x: auto;
    }}
    .seg-btn {{
      border: 0;
      background: transparent;
      color: var(--muted);
      font-size: 12.5px;
      font-weight: 600;
      padding: 7px 12px;
      border-radius: 9px;
      cursor: pointer;
      white-space: nowrap;
      font-family: inherit;
      transition: all 0.15s ease;
    }}
    .seg-btn.active {{
      background: var(--navy);
      color: #ffffff;
      box-shadow: 0 2px 8px rgba(15, 34, 58, 0.18);
    }}
    .seg-btn.active-teal {{
      background: var(--primary);
      color: #ffffff;
      box-shadow: 0 2px 8px rgba(14, 116, 144, 0.22);
    }}
    .toggle-target {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
      font-size: 12.5px;
      color: var(--ink-2);
      font-weight: 600;
      cursor: pointer;
      user-select: none;
      padding: 4px 8px;
    }}
    .toggle-target input {{ accent-color: var(--primary); width: 15px; height: 15px; cursor: pointer; }}

    /* Summary & Alerts Strip */
    .summary-grid {{
      display: grid;
      grid-template-columns: 1fr;
      gap: 12px;
      margin-bottom: 14px;
    }}
    @media (min-width: 780px) {{
      .summary-grid {{ grid-template-columns: 1.2fr 1fr; }}
    }}
    .card {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius-xl);
      box-shadow: var(--shadow-sm);
    }}
    .alert-card {{
      padding: 14px 16px;
      display: flex;
      flex-direction: column;
      gap: 8px;
    }}
    .card-kicker {{
      font-size: 11.5px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      color: var(--primary);
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
    }}
    .alert-list {{
      display: flex;
      flex-wrap: wrap;
      gap: 7px;
    }}
    .alert-chip {{
      font-size: 12.5px;
      font-weight: 600;
      padding: 5px 10px;
      border-radius: 10px;
      border: 1px solid var(--border);
      background: var(--surface-soft);
      color: var(--ink-2);
    }}
    .alert-chip.good {{
      background: var(--good-soft);
      border-color: rgba(5, 150, 105, 0.30);
      color: #065f46;
    }}
    .alert-chip.warn {{
      background: var(--warn-soft);
      border-color: rgba(217, 119, 6, 0.30);
      color: #92400e;
    }}
    .combo-row {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 8px;
    }}
    .combo-mini {{
      background: var(--surface-soft);
      border: 1px solid var(--border);
      border-radius: 13px;
      padding: 10px 12px;
    }}
    .combo-mini-title {{ font-size: 11.5px; color: var(--muted); font-weight: 600; }}
    .combo-mini-val {{ font-size: 18px; font-weight: 700; color: var(--ink); margin-top: 2px; }}
    .combo-mini-sub {{ font-size: 11.5px; color: var(--ink-2); margin-top: 2px; }}

    /* Chart Section */
    .charts-stack {{
      display: grid;
      grid-template-columns: 1fr;
      gap: 16px;
      margin-bottom: 18px;
    }}
    .chart-card {{
      padding: 16px 16px 14px;
      position: relative;
      overflow: hidden;
    }}
    @media (min-width: 640px) {{
      .chart-card {{ padding: 20px 22px 18px; }}
    }}
    .chart-head {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      margin-bottom: 10px;
    }}
    .city-tag {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
      font-size: 12px;
      font-weight: 700;
      padding: 4px 10px;
      border-radius: 999px;
      color: #fff;
    }}
    .chart-title {{
      margin: 0;
      font-size: 18px;
      font-weight: 700;
      display: inline-flex;
      align-items: center;
      flex-wrap: wrap;
      gap: 8px;
    }}
    .chart-meta {{
      font-size: 12px;
      color: var(--muted);
    }}
    .legend-bar {{
      display: flex;
      flex-wrap: wrap;
      gap: 7px;
      margin-bottom: 10px;
    }}
    .legend-chip {{
      display: inline-flex;
      align-items: center;
      gap: 7px;
      padding: 6px 10px;
      border-radius: 11px;
      border: 1px solid var(--border);
      background: var(--surface-soft);
      font-size: 12px;
      font-weight: 600;
      color: var(--ink);
      cursor: pointer;
      transition: all 0.14s ease;
    }}
    .legend-chip:hover {{ border-color: var(--border-strong); }}
    .legend-chip.dim {{ opacity: 0.38; }}
    .legend-chip.focused {{
      background: #ffffff;
      box-shadow: 0 3px 12px rgba(15, 33, 55, 0.10);
      border-color: var(--ink);
    }}
    .swatch {{
      width: 10px;
      height: 10px;
      border-radius: 50%;
      flex-shrink: 0;
    }}
    .swatch-line {{
      width: 16px;
      height: 0;
      border-top: 3px solid currentColor;
      flex-shrink: 0;
      border-radius: 2px;
    }}
    .swatch-line.dashed {{
      border-top-style: dashed;
    }}
    .legend-ref-tag {{
      font-size: 10px;
      padding: 1px 5px;
      border-radius: 6px;
      background: var(--warn-soft);
      color: #92400e;
      font-weight: 700;
    }}
    .mini-badge.trip {{
      background: rgba(2, 132, 199, 0.12);
      border-color: rgba(2, 132, 199, 0.32);
      color: #0369a1;
    }}
    .svg-box {{
      position: relative;
      width: 100%;
      background: linear-gradient(180deg, #fafcff 0%, #ffffff 100%);
      border: 1px solid #e6eef6;
      border-radius: 15px;
      padding: 6px 4px 4px;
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
      background: rgba(15, 34, 58, 0.95);
      color: #f8fbff;
      border: 1px solid rgba(148, 197, 240, 0.25);
      border-radius: 13px;
      padding: 10px 12px;
      font-size: 12px;
      min-width: 210px;
      max-width: 270px;
      box-shadow: 0 12px 30px rgba(10, 22, 40, 0.26);
      display: none;
    }}
    .tt-time {{
      font-size: 11.5px;
      color: #93c5fd;
      font-weight: 700;
      margin-bottom: 6px;
      padding-bottom: 5px;
      border-bottom: 1px solid rgba(255, 255, 255, 0.12);
    }}
    .tt-row {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      padding: 3px 0;
    }}
    .tt-name {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
      min-width: 0;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }}
    .tt-val {{ font-weight: 700; white-space: nowrap; }}
    .tt-ota {{ font-size: 10.5px; color: #94a3b8; margin-left: 4px; font-weight: 400; }}

    /* Hotel Cards */
    .section-head {{
      display: flex;
      align-items: baseline;
      justify-content: space-between;
      gap: 10px;
      margin: 22px 2px 10px;
    }}
    .section-head h2 {{
      margin: 0;
      font-size: 18px;
      font-weight: 700;
    }}
    .section-head span {{
      font-size: 12.5px;
      color: var(--muted);
    }}
    .cards-grid {{
      display: grid;
      grid-template-columns: 1fr;
      gap: 12px;
    }}
    @media (min-width: 780px) {{
      .cards-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
    }}
    .hcard {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius-lg);
      padding: 15px 16px;
      box-shadow: var(--shadow-sm);
      border-left: 5px solid var(--primary);
      display: flex;
      flex-direction: column;
      gap: 11px;
    }}
    .hcard-top {{
      display: flex;
      align-items: flex-start;
      justify-content: space-between;
      gap: 10px;
    }}
    .hcard-name {{
      font-size: 16.5px;
      font-weight: 700;
      color: var(--ink);
      margin: 0;
    }}
    .hcard-en {{
      font-size: 12px;
      color: var(--muted);
      margin-top: 2px;
    }}
    .hcard-badges {{
      display: flex;
      flex-wrap: wrap;
      gap: 5px;
      margin-top: 6px;
    }}
    .mini-badge {{
      font-size: 11px;
      font-weight: 600;
      padding: 2px 8px;
      border-radius: 999px;
      background: var(--surface-soft);
      border: 1px solid var(--border);
      color: var(--ink-2);
    }}
    .mini-badge.good {{ background: var(--good-soft); border-color: rgba(5,150,105,.32); color: #065f46; }}
    .mini-badge.bad {{ background: var(--bad-soft); border-color: rgba(220,38,38,.30); color: #991b1b; }}
    .mini-badge.warn {{ background: var(--warn-soft); border-color: rgba(217,119,6,.32); color: #92400e; }}

    .price-block {{
      text-align: right;
      flex-shrink: 0;
    }}
    .price-main {{
      font-size: 24px;
      font-weight: 800;
      line-height: 1.1;
      letter-spacing: -0.02em;
    }}
    .price-unit {{
      font-size: 11.5px;
      color: var(--muted);
      margin-top: 2px;
    }}
    .price-subgrid {{
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 6px;
      background: var(--surface-soft);
      border: 1px solid #e6eef6;
      border-radius: 12px;
      padding: 8px 10px;
      font-size: 11.5px;
    }}
    .ps-k {{ color: var(--muted); }}
    .ps-v {{ font-weight: 700; color: var(--ink); margin-top: 1px; }}

    .ota-wrap {{
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
    }}
    .ota-chip {{
      font-size: 11.5px;
      padding: 4px 8px;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: #ffffff;
      color: var(--ink-2);
    }}
    .ota-chip.best {{
      background: var(--good-soft);
      border-color: rgba(5, 150, 105, 0.35);
      color: #065f46;
      font-weight: 700;
    }}
    .twin-box {{
      background: #f8fbff;
      border: 1px dashed #bcd3e8;
      border-radius: 11px;
      padding: 8px 10px;
      font-size: 12px;
      color: var(--ink-2);
    }}
    .twin-box strong {{ color: var(--primary-deep); }}
    .links-row {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 6px;
    }}
    .link-group {{
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
    }}
    .ota-link {{
      display: inline-flex;
      align-items: center;
      gap: 4px;
      font-size: 12px;
      font-weight: 600;
      padding: 6px 10px;
      border-radius: 9px;
      text-decoration: none;
      border: 1px solid var(--border);
      background: var(--surface-soft);
      color: var(--ink);
      transition: all 0.14s ease;
    }}
    .ota-link:hover {{ border-color: var(--primary); color: var(--primary); background: #ffffff; }}
    .ota-link.primary-link {{
      background: var(--primary);
      color: #ffffff;
      border-color: var(--primary);
    }}
    .ota-link.primary-link:hover {{ background: var(--primary-deep); color: #ffffff; }}
    .target-btn {{
      border: 1px solid var(--border);
      background: #ffffff;
      color: var(--ink-2);
      border-radius: 9px;
      padding: 5px 9px;
      font-size: 11.5px;
      font-weight: 600;
      cursor: pointer;
      font-family: inherit;
    }}
    .target-btn:hover {{ border-color: var(--primary); color: var(--primary); }}

    /* Disclaimer Footer */
    .footer-note {{
      margin-top: 24px;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius-lg);
      padding: 15px 18px;
      font-size: 12.5px;
      color: var(--ink-2);
    }}
    .footer-note h3 {{ margin: 0 0 6px; font-size: 14px; color: var(--ink); }}
    .footer-note ul {{ margin: 0; padding-left: 18px; }}
    .footer-note li {{ margin: 4px 0; }}

    /* Modal */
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
      border-radius: 22px;
      width: 100%;
      max-width: 560px;
      max-height: 90vh;
      overflow-y: auto;
      padding: 20px 20px 18px;
      box-shadow: 0 24px 60px rgba(8, 20, 38, 0.34);
    }}
    .modal-head {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      margin-bottom: 12px;
    }}
    .modal-head h3 {{ margin: 0; font-size: 18px; }}
    .close-x {{
      border: 1px solid var(--border);
      background: var(--surface-soft);
      width: 32px;
      height: 32px;
      border-radius: 10px;
      cursor: pointer;
      font-size: 16px;
      color: var(--ink-2);
    }}
    .guide-box {{
      background: #f0f9ff;
      border: 1px solid #bae6fd;
      border-radius: 13px;
      padding: 11px 13px;
      font-size: 12.5px;
      color: #0c4a6e;
      margin-bottom: 14px;
    }}
    .guide-box ol {{ margin: 5px 0 0; padding-left: 18px; }}
    .form-grid {{
      display: grid;
      grid-template-columns: 1fr;
      gap: 11px;
    }}
    @media (min-width: 520px) {{
      .form-row-2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }}
    }}
    .field label {{
      display: block;
      font-size: 12px;
      font-weight: 700;
      color: var(--ink-2);
      margin-bottom: 4px;
    }}
    .field input, .field select {{
      width: 100%;
      padding: 9px 11px;
      border-radius: 10px;
      border: 1px solid var(--border-strong);
      font-size: 13px;
      font-family: inherit;
      color: var(--ink);
      background: #ffffff;
    }}
    .field input:focus, .field select:focus {{
      outline: none;
      border-color: var(--primary);
      box-shadow: 0 0 0 3px rgba(14, 116, 144, 0.14);
    }}
    .field-hint {{
      font-size: 11.5px;
      color: var(--muted);
      margin-top: 3px;
    }}
    .modal-actions {{
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-top: 14px;
    }}
    .resp-box {{
      margin-top: 12px;
      padding: 10px 12px;
      border-radius: 11px;
      font-size: 12px;
      font-family: Consolas, Menlo, monospace;
      white-space: pre-wrap;
      word-break: break-all;
      background: #0f172a;
      color: #e2e8f0;
      display: none;
    }}
    .target-grid {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 8px;
      margin-top: 8px;
    }}
    .toast {{
      position: fixed;
      bottom: 20px;
      left: 50%;
      transform: translateX(-50%);
      background: rgba(15, 34, 58, 0.96);
      color: #ffffff;
      padding: 10px 16px;
      border-radius: 999px;
      font-size: 13px;
      font-weight: 600;
      z-index: 80;
      box-shadow: 0 12px 28px rgba(0, 0, 0, 0.25);
      display: none;
      max-width: 92vw;
      text-align: center;
    }}
    .toast.show {{ display: block; }}
  </style>
</head>
<body>
  <div class="wrap">
    <!-- Hero -->
    <header class="hero">
      <div class="hero-top">
        <div style="flex:1;min-width:250px;">
          <div class="hero-badges">
            <span class="pill">2027/01/24 – 01/30 · 2成人1间 · CNY</span>
            <span class="pill">每 3 小时巡检 (00/03/06/09/12/15/18/21:05)</span>
            <span id="server-pill" class="pill pill-offline"><span class="dot-offline"></span><span>检测运行模式中...</span></span>
          </div>
          <h1>2027 韩国冬日酒店 3h 携程系价格折线看板</h1>
          <p class="hero-sub">
            主线追踪携程系 <strong>Trip.com (CtripTA)</strong> 实时税前均价（实线）；暂缺 Trip.com 报价的酒店以<strong>虚线</strong>标注参考平台底价；点每家卡片「<strong>国内携程</strong>」按钮一键跳转中国携程核会员价与双床房型。
          </p>
        </div>
        <div class="hero-stats">
          <div class="stat-box">
            <div class="stat-k">最近更新</div>
            <div id="stat-updated" class="stat-v tabular">--</div>
          </div>
          <div class="stat-box">
            <div class="stat-k">在线抓取</div>
            <div id="stat-health" class="stat-v tabular">--</div>
          </div>
          <div class="stat-box">
            <div class="stat-k">累计采样</div>
            <div id="stat-snaps" class="stat-v tabular">--</div>
          </div>
        </div>
      </div>

      <div class="hero-actions" id="hero-actions">
        <button id="btn-refresh" type="button" class="btn btn-primary local-only" onclick="triggerLiveRefresh()">立即抓取最新报价</button>
        <button id="btn-wechat" type="button" class="btn btn-wechat local-only" onclick="openModal('wechat-modal')">绑定微信 PushPlus 并测试推送</button>
        <button id="btn-targets" type="button" class="btn btn-ghost local-only" onclick="openModal('targets-modal')">调整 8 家目标提醒价</button>
        <a id="link-png" class="btn btn-ghost" href="./latest_chart.png" target="_blank" style="display:none;">查看高清折线长图 PNG</a>
        <a id="link-wxpreview" class="btn btn-ghost local-only" href="/wechat_preview" target="_blank" style="display:none;">预览微信推送卡片</a>
      </div>
    </header>

    <!-- Sticky Control Bar -->
    <div class="controls">
      <div class="seg" role="tablist" aria-label="价格口径切换">
        <button type="button" class="seg-btn active" data-mode="pretax" onclick="setPriceMode('pretax')">税前每晚</button>
        <button type="button" class="seg-btn" data-mode="taxinc" onclick="setPriceMode('taxinc')">预估含税每晚</button>
        <button type="button" class="seg-btn" data-mode="total3n" onclick="setPriceMode('total3n')">3 晚含税总价</button>
      </div>

      <div class="seg" role="tablist" aria-label="城市视图切换">
        <button type="button" class="seg-btn active-teal" data-city="all" onclick="setCityTab('all')">全部 8 家</button>
        <button type="button" class="seg-btn" data-city="busan" onclick="setCityTab('busan')">釜山 · 海云台</button>
        <button type="button" class="seg-btn" data-city="seoul" onclick="setCityTab('seoul')">首尔 · 精选</button>
      </div>

      <label class="toggle-target">
        <input id="chk-targets" type="checkbox" checked onchange="toggleTargets()" />
        <span>显示目标价虚线</span>
      </label>
    </div>

    <!-- Alert & Combo Strip -->
    <section class="summary-grid">
      <div class="card alert-card">
        <div class="card-kicker">
          <span>降价与目标价信号</span>
          <span id="alert-threshold-label" style="color:var(--muted);font-weight:600;text-transform:none;"></span>
        </div>
        <div id="alert-list" class="alert-list"></div>
      </div>

      <div class="card alert-card">
        <div class="card-kicker">
          <span>当前 6 晚组合实价参考（预估含税）</span>
          <span style="color:var(--muted);font-weight:600;text-transform:none;">釜山3晚 + 首尔3晚</span>
        </div>
        <div id="combo-summary" class="combo-row"></div>
      </div>
    </section>

    <!-- Interactive Dual Line Charts -->
    <section id="charts-stack" class="charts-stack"></section>

    <!-- Hotel Cards Container -->
    <section id="hotels-container"></section>

    <!-- Methodology & Caveat Footer -->
    <footer class="footer-note">
      <h3>数据口径与国内携程双床房核验说明</h3>
      <ul>
        <li><strong>主线携程系追踪（实线 vs 虚线）：</strong>中国国内携程（<code>hotels.ctrip.com</code> / <code>m.ctrip.com</code>）对未登录自动读取启用了反爬加密与滑块校验。本看板严格零绕过，通过 <code>data.xotelo.com</code> 主线追踪同集团 <strong>Trip.com (CtripTA)</strong> 实时 2 成人 1 间税前均价（<strong>实线</strong>）；当日暂缺 Trip.com 报价的酒店（如 L7 海云台、威斯汀朝鲜）自动回退最低可用 OTA 并以<strong>虚线</strong>与黄色标签明确标注参考平台底价。</li>
        <li><strong>预估税费口径：</strong>釜山 L7 / Shilla Stay 及首尔 4 家按韩国常规 <strong>+10% 增值税 (×1.10)</strong> 估算；釜山 Grand Josun 与威斯汀朝鲜按五星级常规 <strong>+21%（10% 服务费 + 10% 增值税复利，×1.21）</strong> 估算。</li>
        <li><strong>1 键跳转中国国内携程：</strong>每家卡片首位均提供预填 2027 年日期与中文酒店名的<strong>国内携程（手机 H5 / 电脑版）</strong>直达链接，点击即可登录核验国内携程会员价、领券价及 Twin 双床库存。</li>
      </ul>
    </footer>
  </div>

  <!-- WeChat PushPlus Binding Modal -->
  <div id="wechat-modal" class="modal-backdrop" onclick="backdropClose(event, 'wechat-modal')">
    <div class="modal">
      <div class="modal-head">
        <h3>绑定微信推送（PushPlus / Server酱）</h3>
        <button type="button" class="close-x" onclick="closeModal('wechat-modal')">×</button>
      </div>
      <div class="guide-box">
        <strong>30 秒免费绑定微信推送（支持女朋友一起收）：</strong>
        <ol>
          <li>微信搜索关注「<strong>pushplus 推送加</strong>」公众号，登录后免费复制你的 <code>Token</code>。</li>
          <li>想让女朋友微信也同步收到：在 PushPlus 后台点「一对多推送」新建群组，填下方 <code>群组编码 Topic</code>，让女朋友扫码加入即可。</li>
          <li>填好后点「保存并发送微信测试卡」，微信 3 秒内即收到今日 8 家酒店报价卡片！</li>
        </ol>
      </div>
      <div class="form-grid">
        <div class="field">
          <label for="inp-pp-token">PushPlus Token（推荐 · 免费）</label>
          <input id="inp-pp-token" type="text" placeholder="粘贴 32 位 PushPlus Token" autocomplete="off" />
        </div>
        <div class="field">
          <label for="inp-pp-topic">PushPlus 群组编码 Topic（选填 · 双人微信同步收）</label>
          <input id="inp-pp-topic" type="text" placeholder="留空仅发给自己；填群组编码则群内全员收到" autocomplete="off" />
        </div>
        <div class="field">
          <label for="inp-sc-key">Server酱 SendKey（备选 · 选填）</label>
          <input id="inp-sc-key" type="text" placeholder="例如 SCT123456...（留空则不启用）" autocomplete="off" />
        </div>
        <div class="form-row-2">
          <div class="field">
            <label for="inp-drop-cny">降价提醒阈值（税前 CNY/晚）</label>
            <input id="inp-drop-cny" type="number" min="5" max="500" step="5" value="40" />
          </div>
          <div class="field">
            <label for="inp-push-mode">定时 3h 推送策略</label>
            <select id="inp-push-mode">
              <option value="always">每次 3h 巡检都推行情卡</option>
              <option value="drop_only">仅降价 / 新低 / 达标时推送</option>
            </select>
          </div>
        </div>
      </div>
      <div class="modal-actions">
        <button type="button" class="btn btn-light" onclick="saveWeChatConfig(false)">仅保存配置</button>
        <button id="btn-send-test" type="button" class="btn btn-wechat" onclick="saveWeChatConfig(true)">保存并发送微信测试卡</button>
      </div>
      <div id="push-resp-box" class="resp-box"></div>
    </div>
  </div>

  <!-- Target Price Modal -->
  <div id="targets-modal" class="modal-backdrop" onclick="backdropClose(event, 'targets-modal')">
    <div class="modal">
      <div class="modal-head">
        <h3>设置 8 家酒店目标价（税前 CNY/晚）</h3>
        <button type="button" class="close-x" onclick="closeModal('targets-modal')">×</button>
      </div>
      <p style="margin:0 0 8px;font-size:12.5px;color:var(--muted);">
        当实时税前最低价跌破或等于设定目标价时，折线图虚线高亮，微信推送标题自动标出「达标」。
      </p>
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
    let RUNTIME_MODE = 'offline'; // 'local' | 'cloud' | 'offline'
    const STATE = {{
      priceMode: 'pretax', // 'pretax' | 'taxinc' | 'total3n'
      cityTab: 'all',      // 'all' | 'busan' | 'seoul'
      showTargets: true,
      focusedHotel: {{ busan: null, seoul: null }}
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

    function modeMultiplier(hotel) {{
      if (STATE.priceMode === 'taxinc') return hotel.tax_rate || 1.1;
      if (STATE.priceMode === 'total3n') return (hotel.tax_rate || 1.1) * (hotel.nights || 3);
      return 1;
    }}

    function modeUnitLabel() {{
      if (STATE.priceMode === 'taxinc') return '预估含税/晚';
      if (STATE.priceMode === 'total3n') return '3晚含税总价';
      return '税前均价/晚';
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
      window.__toastTimer = setTimeout(() => el.classList.remove('show'), 3200);
    }}

    function openModal(id) {{
      if (id === 'wechat-modal') populateWeChatForm();
      if (id === 'targets-modal') populateTargetsForm();
      document.getElementById(id).classList.add('open');
    }}

    function closeModal(id) {{
      document.getElementById(id).classList.remove('open');
    }}

    function backdropClose(e, id) {{
      if (e.target && e.target.id === id) closeModal(id);
    }}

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

    function toggleTargets() {{
      STATE.showTargets = !!document.getElementById('chk-targets').checked;
      renderCharts();
    }}

    function toggleFocusHotel(city, hotelId) {{
      STATE.focusedHotel[city] = STATE.focusedHotel[city] === hotelId ? null : hotelId;
      renderCharts();
    }}

    function isLocalHostOrigin() {{
      const h = (location.hostname || '').toLowerCase();
      return location.protocol.startsWith('http') && (h === '127.0.0.1' || h === 'localhost' || h === '::1');
    }}

    function updateRuntimeUI(mode) {{
      RUNTIME_MODE = mode;
      SERVER_ONLINE = (mode === 'local');
      const pill = document.getElementById('server-pill');
      const linkPng = document.getElementById('link-png');
      const linkWx = document.getElementById('link-wxpreview');
      const localEls = document.querySelectorAll('.local-only');

      if (mode === 'local') {{
        pill.className = 'pill pill-live';
        pill.innerHTML = '<span class="dot-pulse"></span><span>本地服务在线 :8765</span>';
        localEls.forEach(el => {{ el.style.display = ''; }});
        linkPng.style.display = 'inline-flex';
        linkWx.style.display = 'inline-flex';
      }} else if (mode === 'cloud') {{
        pill.className = 'pill pill-live';
        pill.innerHTML = '<span class="dot-pulse"></span><span>云端每 3 小时自动更新 · GitHub Actions</span>';
        localEls.forEach(el => {{ el.style.display = 'none'; }});
        linkPng.style.display = 'inline-flex';
        linkWx.style.display = 'none';
      }} else {{
        pill.className = 'pill pill-offline';
        pill.innerHTML = '<span class="dot-offline"></span><span>离线静态快照（可双击 bat 本地运行或访问 GitHub Pages）</span>';
        localEls.forEach(el => {{ el.style.display = ''; }});
        linkPng.style.display = 'none';
        linkWx.style.display = 'none';
      }}
      document.querySelectorAll('.card-target-edit').forEach(el => {{
        el.style.display = (mode === 'cloud') ? 'none' : '';
      }});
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
      if (!SERVER_ONLINE) {{
        showToast('当前为离线静态页面，请双击项目文件夹中的「打开价格折线图看板.bat」启用实时抓价');
        return;
      }}
      const btn = document.getElementById('btn-refresh');
      btn.disabled = true;
      btn.textContent = '正在实时抓取 8 家酒店报价...';
      try {{
        const res = await fetch('/api/refresh', {{ method: 'POST' }});
        const out = await res.json();
        if (!res.ok || !out.ok) {{
          throw new Error(out.error || '抓价失败');
        }}
        DATA = out.data;
        renderAll();
        showToast('抓价完成：' + out.success_count + '/' + out.total_count + ' 家成功，耗时 ' + out.elapsed_sec + 's');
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
      const wrap = document.getElementById('targets-form');
      wrap.innerHTML = (DATA.hotels || []).map(h => `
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
      if (!SERVER_ONLINE) {{
        showToast('请双击「打开价格折线图看板.bat」通过 http://127.0.0.1:8765 打开后再绑定推送');
        return;
      }}
      const body = {{
        pushplus_token: document.getElementById('inp-pp-token').value.trim(),
        pushplus_topic: document.getElementById('inp-pp-topic').value.trim(),
        serverchan_sendkey: document.getElementById('inp-sc-key').value.trim(),
        drop_alert_cny: Number(document.getElementById('inp-drop-cny').value) || 40,
        push_mode: document.getElementById('inp-push-mode').value
      }};
      const respBox = document.getElementById('push-resp-box');
      const btn = document.getElementById('btn-send-test');
      btn.disabled = true;
      try {{
        const endpoint = sendTest ? '/api/test-push' : '/api/config';
        const res = await fetch(endpoint, {{
          method: 'POST',
          headers: {{ 'Content-Type': 'application/json' }},
          body: JSON.stringify(body)
        }});
        const out = await res.json();
        if (out.data) {{
          DATA = out.data;
          renderAll();
        }}
        respBox.style.display = 'block';
        respBox.textContent = JSON.stringify(sendTest ? out.push_results || out : out, null, 2);
        if (out.ok) {{
          showToast(sendTest ? '配置已保存并已发出测试推送，请查看微信！' : '推送配置已保存至 config.json');
        }} else {{
          showToast(out.error || '操作未完全成功，请查看下方返回详情');
        }}
      }} catch (err) {{
        respBox.style.display = 'block';
        respBox.textContent = '请求失败: ' + err.message;
      }} finally {{
        btn.disabled = false;
      }}
    }}

    async function saveTargetsConfig() {{
      if (!SERVER_ONLINE) {{
        showToast('请通过 http://127.0.0.1:8765 打开看板后再保存目标价');
        return;
      }}
      const targets = {{}};
      (DATA.hotels || []).forEach(h => {{
        const el = document.getElementById('tgt-' + h.id);
        if (el) targets[h.id] = Math.max(0, Math.round(Number(el.value) || 0));
      }});
      try {{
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
          showToast('8 家酒店目标价已更新并重绘图表');
        }} else {{
          showToast(out.error || '保存失败');
        }}
      }} catch (err) {{
        showToast('保存出错：' + err.message);
      }}
    }}

    function renderHeaderStats() {{
      const latest = DATA.latest_snapshot || {{}};
      const shortTime = latest.fetched_at ? latest.fetched_at.slice(5, 16) : '--';
      document.getElementById('stat-updated').textContent = shortTime;
      const tripCnt = DATA.trip_live_count != null ? DATA.trip_live_count : 0;
      const totCnt = latest.total_count || (DATA.hotels || []).length || 8;
      document.getElementById('stat-health').textContent = 'Trip ' + tripCnt + '/' + totCnt + ' (余参考)';
      document.getElementById('stat-snaps').textContent = (DATA.snapshot_count || 0) + ' 次';
      document.getElementById('alert-threshold-label').textContent =
        '降价阈值 ≥ ¥' + ((DATA.config && DATA.config.drop_alert_cny) || 40) + '/晚';
    }}

    function renderAlertsAndCombos() {{
      const hotels = DATA.hotels || [];
      const alerts = [];
      hotels.forEach(h => {{
        const pr = h.primary_rate != null ? h.primary_rate : h.min_rate;
        if (h.is_target_hit && pr != null) {{
          alerts.push(`<span class="alert-chip good">达标 · ${{esc(h.name)}} 现价 ${{fmtCny(transformVal(pr, h))}} (目标税前 ¥${{h.target_price_cny}})</span>`);
        }}
        if (h.is_drop_alert && h.prev_delta != null) {{
          alerts.push(`<span class="alert-chip good">大降 · ${{esc(h.name)}} 较上次降 ¥${{Math.abs(Math.round(h.prev_delta))}}/晚</span>`);
        }} else if (h.is_new_low && (DATA.snapshot_count || 0) >= 2) {{
          alerts.push(`<span class="alert-chip good">新低 · ${{esc(h.name)}} 创追踪期新低 ${{fmtCny(transformVal(pr, h))}}</span>`);
        }}
      }});
      const alertEl = document.getElementById('alert-list');
      if (alerts.length) {{
        alertEl.innerHTML = alerts.join('');
      }} else if ((DATA.snapshot_count || 0) <= 1) {{
        alertEl.innerHTML = `<span class="alert-chip warn">首日基准已建立：系统将在每 3 小时节点自动追加折线并监测降价。</span>`;
      }} else {{
        alertEl.innerHTML = `<span class="alert-chip">暂无单次跌超 ¥${{(DATA.config && DATA.config.drop_alert_cny) || 40}} 或触发目标价的酒店，持续每 3 小时云端监控中。</span>`;
      }}

      const busan = hotels.filter(h => h.city === 'busan' && h.est_3n_total != null);
      const seoul = hotels.filter(h => h.city === 'seoul' && h.est_3n_total != null);
      const minB = busan.slice().sort((a, b) => a.est_3n_total - b.est_3n_total)[0];
      const minS = seoul.slice().sort((a, b) => a.est_3n_total - b.est_3n_total)[0];
      const l7 = hotels.find(h => h.id === 'l7');
      const rokaus = hotels.find(h => h.id === 'rokaus');

      let html = '';
      if (minB && minS) {{
        html += `
          <div class="combo-mini">
            <div class="combo-mini-title">全场最低 6 晚实价</div>
            <div class="combo-mini-val tabular" style="color:var(--good);">${{fmtCny(minB.est_3n_total + minS.est_3n_total)}}</div>
            <div class="combo-mini-sub">${{esc(minB.name)}} + ${{esc(minS.name)}}</div>
          </div>
        `;
      }}
      if (l7 && rokaus && l7.est_3n_total != null && rokaus.est_3n_total != null) {{
        html += `
          <div class="combo-mini">
            <div class="combo-mini-title">推荐组合：L7 + ROKAUS</div>
            <div class="combo-mini-val tabular" style="color:var(--primary);">${{fmtCny(l7.est_3n_total + rokaus.est_3n_total)}}</div>
            <div class="combo-mini-sub">釜山 ${{fmtCny(l7.est_3n_total)}} + 首尔 ${{fmtCny(rokaus.est_3n_total)}}</div>
          </div>
        `;
      }}
      document.getElementById('combo-summary').innerHTML = html || '<div class="combo-mini">暂无有效组合数据</div>';
    }}

    function niceTicks(minV, maxV, count) {{
      if (maxV <= minV) {{
        minV = Math.max(0, minV - 100);
        maxV = maxV + 100;
      }}
      const span = maxV - minV;
      const rawStep = span / Math.max(2, count);
      const mag = Math.pow(10, Math.floor(Math.log10(rawStep)));
      const norm = rawStep / mag;
      let step = mag;
      if (norm <= 1) step = 1 * mag;
      else if (norm <= 2) step = 2 * mag;
      else if (norm <= 2.5) step = 2.5 * mag;
      else if (norm <= 5) step = 5 * mag;
      else step = 10 * mag;
      const start = Math.max(0, Math.floor(minV / step) * step);
      const end = Math.ceil(maxV / step) * step;
      const ticks = [];
      for (let v = start; v <= end + 0.001; v += step) {{
        ticks.push(Math.round(v));
      }}
      return {{ min: start, max: end, ticks }};
    }}

    function buildCityChartHTML(city, cityTitle, dateSpan, taxSummary, pillColor) {{
      const hotels = (DATA.hotels || []).filter(h => h.city === city);
      const snaps = DATA.snapshots || [];
      const focusId = STATE.focusedHotel[city];
      const W = 820, H = 328;
      const padL = 72, padR = 26, padT = 22, padB = 42;
      const plotW = W - padL - padR;
      const plotH = H - padT - padB;

      // Gather Y range (primary_rate = Trip.com first, fallback reference OTA)
      const vals = [];
      hotels.forEach(h => {{
        (h.history || []).forEach(pt => {{
          const rawP = pt.primary_rate != null ? pt.primary_rate : pt.min_rate;
          const tv = transformVal(rawP, h);
          if (tv != null) vals.push(tv);
        }});
        if (STATE.showTargets && h.target_price_cny > 0) {{
          vals.push(transformVal(h.target_price_cny, h));
        }}
      }});
      const rawMin = vals.length ? Math.min.apply(null, vals) : 500;
      const rawMax = vals.length ? Math.max.apply(null, vals) : 1500;
      const padSpan = Math.max(40, (rawMax - rawMin) * 0.14);
      const yAxis = niceTicks(Math.max(0, rawMin - padSpan), rawMax + padSpan, 5);
      const yRange = Math.max(1, yAxis.max - yAxis.min);
      const yOf = v => padT + plotH - ((v - yAxis.min) / yRange) * plotH;

      const nSnaps = snaps.length;
      const xOf = idx => {{
        if (nSnaps <= 1) return padL + plotW * 0.56;
        return padL + 22 + (idx / (nSnaps - 1)) * (plotW - 44);
      }};

      let svgParts = [];

      // Grid lines & Y labels
      yAxis.ticks.forEach(t => {{
        const y = yOf(t);
        svgParts.push(`<line x1="${{padL}}" y1="${{y.toFixed(1)}}" x2="${{W - padR}}" y2="${{y.toFixed(1)}}" stroke="#e6eef6" stroke-width="1" />`);
        svgParts.push(`<text x="${{padL - 10}}" y="${{(y + 4).toFixed(1)}}" text-anchor="end" fill="#64748b" font-size="11.5" font-weight="600">${{fmtCny(t)}}</text>`);
      }});

      // Dashed Target Price lines (deduplicated labels when targets overlap)
      if (STATE.showTargets) {{
        const targetGroups = [];
        hotels.forEach(h => {{
          if (!h.target_price_cny) return;
          if (focusId && focusId !== h.id) return;
          const tv = transformVal(h.target_price_cny, h);
          const y = yOf(tv);
          let grp = targetGroups.find(g => Math.abs(g.y - y) < 12);
          if (grp) {{
            grp.names.push(h.name.split(' ')[0]);
          }} else {{
            targetGroups.push({{ y, tv, color: h.color, names: [h.name.split(' ')[0]] }});
          }}
        }});
        targetGroups.forEach(g => {{
          svgParts.push(`<line x1="${{padL}}" y1="${{g.y.toFixed(1)}}" x2="${{W - padR}}" y2="${{g.y.toFixed(1)}}" stroke="${{g.color}}" stroke-opacity="0.45" stroke-width="1.3" stroke-dasharray="5 5" />`);
          const lbl = '目标 ' + fmtCny(g.tv) + (g.names.length > 1 ? ' (' + g.names.join('/') + ')' : '');
          svgParts.push(`<rect x="${{padL + 6}}" y="${{(g.y - 16).toFixed(1)}}" width="${{Math.max(72, lbl.length * 7.8 + 14)}}" height="16" rx="4" fill="#ffffff" fill-opacity="0.90" />`);
          svgParts.push(`<text x="${{padL + 11}}" y="${{(g.y - 4).toFixed(1)}}" fill="${{g.color}}" font-size="10.5" font-weight="700">${{esc(lbl)}}</text>`);
        }});
      }}

      // Day-1 subtle guide banner
      if (nSnaps <= 1) {{
        const xm = xOf(0);
        svgParts.push(`<line x1="${{xm.toFixed(1)}}" y1="${{padT}}" x2="${{xm.toFixed(1)}}" y2="${{H - padB}}" stroke="#cbd5e1" stroke-width="1.2" stroke-dasharray="4 4" />`);
        svgParts.push(`<rect x="${{(xm - 118).toFixed(1)}}" y="${{padT + 4}}" width="236" height="22" rx="11" fill="#eff6ff" stroke="#bfdbfe" />`);
        svgParts.push(`<text x="${{xm.toFixed(1)}}" y="${{padT + 19}}" text-anchor="middle" fill="#1d4ed8" font-size="11" font-weight="700">首日基准快照 · 每 3 小时自动延展折线</text>`);
      }}

      // Series lines & dots: SOLID for Trip.com (携程系), DASHED (6 4) for fallback reference OTA
      const snapIndexMap = {{}};
      snaps.forEach((s, i) => {{ snapIndexMap[s.id] = i; }});

      const dotBuckets = {{}};
      hotels.forEach((h) => {{
        const isDim = focusId && focusId !== h.id;
        const opacity = isDim ? 0.16 : 1;
        const isTrip = !!h.primary_is_trip;
        const pts = (h.history || [])
          .filter(pt => (pt.primary_rate != null || pt.min_rate != null) && snapIndexMap[pt.snapshot_id] != null)
          .map(pt => {{
            const sIdx = snapIndexMap[pt.snapshot_id];
            const rawP = pt.primary_rate != null ? pt.primary_rate : pt.min_rate;
            const val = transformVal(rawP, h);
            return {{ sIdx, x: xOf(sIdx), y: yOf(val), val, pt }};
          }});

        if (pts.length === 1) {{
          const p = pts[0];
          const bKey = String(p.sIdx);
          dotBuckets[bKey] = dotBuckets[bKey] || [];
          let dx = 0;
          if (dotBuckets[bKey].some(yy => Math.abs(yy - p.y) < 9)) {{
            dx = (dotBuckets[bKey].length % 2 === 0 ? -1 : 1) * 8;
          }}
          dotBuckets[bKey].push(p.y);
          const px = p.x + dx;
          svgParts.push(`<line x1="${{padL + 10}}" y1="${{p.y.toFixed(1)}}" x2="${{px.toFixed(1)}}" y2="${{p.y.toFixed(1)}}" stroke="${{h.color}}" stroke-opacity="${{(opacity * 0.35).toFixed(2)}}" stroke-width="2" stroke-dasharray="3 4" />`);
          svgParts.push(`<circle cx="${{px.toFixed(1)}}" cy="${{p.y.toFixed(1)}}" r="8.5" fill="${{h.color}}" fill-opacity="${{(opacity * 0.18).toFixed(2)}}" />`);
          svgParts.push(`<circle cx="${{px.toFixed(1)}}" cy="${{p.y.toFixed(1)}}" r="5.5" fill="${{isTrip ? h.color : '#ffffff'}}" stroke="${{isTrip ? '#ffffff' : h.color}}" stroke-width="2.4" opacity="${{opacity}}" />`);
        }} else if (pts.length >= 2) {{
          const d = pts.map((p, i) => (i === 0 ? 'M' : 'L') + p.x.toFixed(1) + ',' + p.y.toFixed(1)).join(' ');
          const dashAttr = isTrip ? '' : ' stroke-dasharray="6 4"';
          svgParts.push(`<path d="${{d}}" fill="none" stroke="${{h.color}}" stroke-width="${{focusId === h.id ? 3.5 : 2.7}}"${{dashAttr}} stroke-linecap="round" stroke-linejoin="round" opacity="${{opacity}}" />`);
          const showAllDots = pts.length <= 28;
          pts.forEach((p, idx) => {{
            if (showAllDots || idx === pts.length - 1) {{
              const isLast = idx === pts.length - 1;
              if (isTrip) {{
                svgParts.push(`<circle cx="${{p.x.toFixed(1)}}" cy="${{p.y.toFixed(1)}}" r="${{isLast ? 5.2 : 3.4}}" fill="${{h.color}}" stroke="#ffffff" stroke-width="${{isLast ? 2 : 1.4}}" opacity="${{opacity}}" />`);
              }} else {{
                svgParts.push(`<circle cx="${{p.x.toFixed(1)}}" cy="${{p.y.toFixed(1)}}" r="${{isLast ? 5.2 : 3.4}}" fill="#ffffff" stroke="${{h.color}}" stroke-width="${{isLast ? 2.4 : 1.8}}" opacity="${{opacity}}" />`);
              }}
            }}
          }});
        }}
      }});

      // X-axis tick labels
      if (nSnaps > 0) {{
        const maxTicks = 6;
        const step = Math.max(1, Math.ceil(nSnaps / maxTicks));
        const idxs = [];
        for (let i = 0; i < nSnaps; i += step) idxs.push(i);
        if (idxs[idxs.length - 1] !== nSnaps - 1) idxs.push(nSnaps - 1);
        idxs.forEach(i => {{
          const x = xOf(i);
          const lbl = snaps[i].label || (snaps[i].fetched_at || '').slice(5, 16);
          svgParts.push(`<text x="${{x.toFixed(1)}}" y="${{H - 14}}" text-anchor="middle" fill="#64748b" font-size="11" font-weight="600">${{esc(lbl)}}</text>`);
        }});
      }}

      // Hover crosshair placeholder + invisible hit columns
      svgParts.push(`<line id="crosshair-${{city}}" x1="0" y1="${{padT}}" x2="0" y2="${{H - padB}}" stroke="#0f223a" stroke-opacity="0.35" stroke-width="1.2" stroke-dasharray="3 3" style="display:none;" />`);
      if (nSnaps > 0) {{
        snaps.forEach((s, i) => {{
          const cx = xOf(i);
          const halfW = nSnaps <= 1 ? plotW / 2 : Math.max(12, (plotW - 44) / Math.max(1, nSnaps - 1) / 2);
          const rx = Math.max(padL, cx - halfW);
          const rw = Math.min(W - padR, cx + halfW) - rx;
          svgParts.push(`<rect x="${{rx.toFixed(1)}}" y="${{padT}}" width="${{Math.max(8, rw).toFixed(1)}}" height="${{plotH}}" fill="transparent" style="cursor:crosshair;" onmouseenter="showChartTip('${{city}}',${{i}},${{cx.toFixed(1)}},event)" onmousemove="moveChartTip('${{city}}',event)" onclick="showChartTip('${{city}}',${{i}},${{cx.toFixed(1)}},event)" />`);
        }});
      }}

      const legendHTML = hotels.map(h => {{
        const isFocused = focusId === h.id;
        const isDim = focusId && focusId !== h.id;
        const rawP = h.primary_rate != null ? h.primary_rate : h.min_rate;
        const curVal = transformVal(rawP, h);
        const isTrip = !!h.primary_is_trip;
        const refTag = isTrip ? '' : `<span class="legend-ref-tag">参考${{esc((h.primary_source || 'OTA').replace('.com',''))}}</span>`;
        return `
          <button type="button" class="legend-chip ${{isFocused ? 'focused' : ''}} ${{isDim ? 'dim' : ''}}" onclick="toggleFocusHotel('${{city}}','${{esc(h.id)}}')">
            <span class="swatch-line ${{isTrip ? '' : 'dashed'}}" style="color:${{esc(h.color)}};"></span>
            <span>${{esc(h.name)}}</span>
            <strong class="tabular" style="color:${{esc(h.color)}};">${{fmtCny(curVal)}}</strong>
            ${{refTag}}
          </button>
        `;
      }}).join('');

      return `
        <article class="card chart-card">
          <div class="chart-head">
            <div>
              <h2 class="chart-title">
                <span class="city-tag" style="background:${{pillColor}};">${{cityTitle}}</span>
                <span>${{dateSpan}}</span>
              </h2>
              <div class="chart-meta">${{taxSummary}} · <strong>实线=Trip.com(携程系) / 虚线=参考底价</strong> · 当前口径：<strong>${{modeUnitLabel()}}</strong></div>
            </div>
          </div>
          <div class="legend-bar">${{legendHTML}}</div>
          <div class="svg-box" id="svgbox-${{city}}" onmouseleave="hideChartTip('${{city}}')">
            <svg viewBox="0 0 ${{W}} ${{H}}" role="img" aria-label="${{cityTitle}}酒店价格折线图">
              ${{svgParts.join('')}}
            </svg>
            <div id="tip-${{city}}" class="chart-tooltip"></div>
          </div>
        </article>
      `;
    }}

    function showChartTip(city, snapIdx, cx, evt) {{
      const snaps = DATA.snapshots || [];
      const snap = snaps[snapIdx];
      if (!snap) return;
      const line = document.getElementById('crosshair-' + city);
      if (line) {{
        line.setAttribute('x1', cx);
        line.setAttribute('x2', cx);
        line.style.display = 'block';
      }}
      const hotels = (DATA.hotels || []).filter(h => h.city === city);
      const rows = hotels.map(h => {{
        const pt = (h.history || []).find(p => p.snapshot_id === snap.id);
        const rawP = pt ? (pt.primary_rate != null ? pt.primary_rate : pt.min_rate) : null;
        const val = pt ? transformVal(rawP, h) : null;
        const src = pt ? (pt.primary_is_trip ? 'Trip.com' : ('缺Trip·参考' + (pt.primary_source || pt.min_vendor || 'OTA').replace('.com',''))) : '';
        return {{ h, pt, val, src }};
      }}).sort((a, b) => (a.val == null ? 9e9 : a.val) - (b.val == null ? 9e9 : b.val));

      const tip = document.getElementById('tip-' + city);
      tip.innerHTML = `
        <div class="tt-time">${{esc(snap.fetched_at)}} · ${{modeUnitLabel()}}</div>
        ${{rows.map(r => `
          <div class="tt-row">
            <span class="tt-name"><span class="swatch-line ${{r.h.primary_is_trip ? '' : 'dashed'}}" style="color:${{esc(r.h.color)}};width:12px;"></span>${{esc(r.h.name)}}</span>
            <span class="tt-val tabular">${{fmtCny(r.val)}}<span class="tt-ota">${{esc(r.src)}}</span></span>
          </div>
        `).join('')}}
      `;
      tip.style.display = 'block';
      positionTip(city, evt);
    }}

    function moveChartTip(city, evt) {{
      positionTip(city, evt);
    }}

    function positionTip(city, evt) {{
      const box = document.getElementById('svgbox-' + city);
      const tip = document.getElementById('tip-' + city);
      if (!box || !tip || tip.style.display === 'none') return;
      const rect = box.getBoundingClientRect();
      const relX = (evt.clientX || rect.left + rect.width / 2) - rect.left;
      const relY = (evt.clientY || rect.top + 60) - rect.top;
      const tipW = tip.offsetWidth || 230;
      const tipH = tip.offsetHeight || 130;
      let left = relX + 14;
      if (left + tipW > rect.width - 8) left = Math.max(8, relX - tipW - 14);
      let top = Math.max(8, Math.min(rect.height - tipH - 8, relY - 24));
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
        html += buildCityChartHTML(
          'busan',
          '釜山 · 海云台',
          '2027/01/24 → 01/27（3 晚）',
          'L7 / Shilla 预估 +10% 税 · Grand Josun / 威斯汀预估 +21% 税费',
          '#0e7490'
        );
      }}
      if (STATE.cityTab === 'all' || STATE.cityTab === 'seoul') {{
        html += buildCityChartHTML(
          'seoul',
          '首尔 · 精选',
          '2027/01/27 → 01/30（3 晚）',
          '首尔 4 家按韩国常规 +10% 增值税估算',
          '#1d4ed8'
        );
      }}
      stack.innerHTML = html;
    }}

    function renderHotelCard(h) {{
      const rawP = h.primary_rate != null ? h.primary_rate : h.min_rate;
      const mainVal = transformVal(rawP, h);
      const isTrip = !!h.primary_is_trip;
      const srcBadge = isTrip
        ? '<span class="mini-badge trip">Trip.com (携程系实线)</span>'
        : `<span class="mini-badge warn">缺 Trip.com · 参考 ${{esc((h.primary_source || 'OTA').replace('.com',''))}} (虚线)</span>`;

      const delta = h.prev_delta;
      let deltaBadge = '<span class="mini-badge">首日基准</span>';
      if (delta != null) {{
        const d = Math.round(delta);
        if (d < 0) deltaBadge = `<span class="mini-badge good">较上次降 ¥${{Math.abs(d)}}/晚</span>`;
        else if (d > 0) deltaBadge = `<span class="mini-badge bad">较上次涨 ¥${{d}}/晚</span>`;
        else deltaBadge = '<span class="mini-badge">较上次持平</span>';
      }}
      const targetBadge = h.is_target_hit
        ? '<span class="mini-badge good">已达目标价</span>'
        : `<span class="mini-badge">目标税前 ¥${{h.target_price_cny}}</span>`;
      const newLowBadge = (h.is_new_low && (DATA.snapshot_count || 0) >= 2)
        ? '<span class="mini-badge good">追踪期新低</span>'
        : '';

      const rates = (h.all_rates || []).slice(0, 7);
      const otaHTML = rates.length
        ? rates.map((r, i) => {{
            const isTripOta = /trip|ctrip/i.test((r.code || '') + ' ' + (r.name || ''));
            const cls = isTripOta ? 'best' : '';
            return `
              <span class="ota-chip tabular ${{cls}}">
                ${{esc(r.name || r.code)}}${{isTripOta ? ' ★主线' : ''}} · ${{fmtCny(transformVal(r.rate, h))}}
              </span>
            `;
          }}).join('')
        : '<span class="ota-chip">本次暂未返回 OTA 报价</span>';

      const urls = h.twin_booking_urls || {{}};
      return `
        <article class="hcard" style="border-left-color:${{esc(h.color)}};${{isTrip ? '' : 'border-left-style:dashed;'}}">
          <div class="hcard-top">
            <div style="min-width:0;">
              <h3 class="hcard-name">${{esc(h.name)}}</h3>
              <div class="hcard-en">${{esc(h.name_en)}} · ${{esc(h.tier_tag || '')}}</div>
              <div class="hcard-badges">
                ${{srcBadge}}
                ${{deltaBadge}}
                ${{targetBadge}}
                ${{newLowBadge}}
                <span class="mini-badge">${{esc(h.tax_label || '')}}</span>
              </div>
            </div>
            <div class="price-block">
              <div class="price-main tabular" style="color:${{esc(h.color)}};">${{fmtCny(mainVal)}}</div>
              <div class="price-unit">${{modeUnitLabel()}} · ${{isTrip ? 'Trip.com' : '参考 ' + esc((h.primary_source || '--').replace('.com',''))}}</div>
            </div>
          </div>

          <div class="price-subgrid tabular">
            <div>
              <div class="ps-k">${{isTrip ? 'Trip.com 税前/晚' : '参考税前/晚'}}</div>
              <div class="ps-v">${{fmtCny(rawP)}}</div>
            </div>
            <div>
              <div class="ps-k">预估含税/晚</div>
              <div class="ps-v">${{fmtCny(h.est_tax_inc_night)}}</div>
            </div>
            <div>
              <div class="ps-k">3 晚含税总价</div>
              <div class="ps-v" style="color:var(--primary-deep);">${{fmtCny(h.est_3n_total)}}</div>
            </div>
          </div>

          <div>
            <div style="font-size:11.5px;color:var(--muted);font-weight:600;margin-bottom:5px;">
              实时 OTA 参考（${{h.ota_count || 0}} 家渠道 · 按当前「${{modeUnitLabel()}}」显示）
            </div>
            <div class="ota-wrap">${{otaHTML}}</div>
          </div>

          <div class="twin-box">
            <strong>必搜双床房型：</strong>${{esc(h.twin_room_hint || 'Twin Room (2 Single)')}}
            <div style="font-size:11px;color:var(--muted);margin-top:2px;">
              注：点下方首位「国内携程」一键跳中国携程核验会员券后价与双床房库存。
            </div>
          </div>

          <div class="links-row">
            <div class="link-group">
              ${{urls.ctrip_mobile ? `<a class="ota-link primary-link" href="${{esc(urls.ctrip_mobile)}}" target="_blank" rel="noopener">国内携程(手机)</a>` : ''}}
              ${{urls.ctrip_pc ? `<a class="ota-link" href="${{esc(urls.ctrip_pc)}}" target="_blank" rel="noopener">携程电脑版</a>` : ''}}
              ${{urls.trip ? `<a class="ota-link" href="${{esc(urls.trip)}}" target="_blank" rel="noopener">Trip.com</a>` : ''}}
              ${{urls.booking ? `<a class="ota-link" href="${{esc(urls.booking)}}" target="_blank" rel="noopener">Booking</a>` : ''}}
              ${{urls.agoda ? `<a class="ota-link" href="${{esc(urls.agoda)}}" target="_blank" rel="noopener">Agoda</a>` : ''}}
              ${{urls.official ? `<a class="ota-link" href="${{esc(urls.official)}}" target="_blank" rel="noopener">官网</a>` : ''}}
            </div>
            <button type="button" class="target-btn card-target-edit" style="${{RUNTIME_MODE === 'cloud' ? 'display:none;' : ''}}" onclick="openModal('targets-modal')">改目标价</button>
          </div>
        </article>
      `;
    }}

    function renderHotels() {{
      const container = document.getElementById('hotels-container');
      const hotels = DATA.hotels || [];
      let html = '';
      if (STATE.cityTab === 'all' || STATE.cityTab === 'busan') {{
        const list = hotels.filter(h => h.city === 'busan');
        html += `
          <div class="section-head">
            <h2>釜山 · 海云台 4 家实时比价</h2>
            <span>入住 2027-01-24 → 退房 2027-01-27（3 晚 · 2 成人 1 间）</span>
          </div>
          <div class="cards-grid">${{list.map(renderHotelCard).join('')}}</div>
        `;
      }}
      if (STATE.cityTab === 'all' || STATE.cityTab === 'seoul') {{
        const list = hotels.filter(h => h.city === 'seoul');
        html += `
          <div class="section-head">
            <h2>首尔 · 精选 4 家实时比价</h2>
            <span>入住 2027-01-27 → 退房 2027-01-30（3 晚 · 2 成人 1 间）</span>
          </div>
          <div class="cards-grid">${{list.map(renderHotelCard).join('')}}</div>
        `;
      }}
      container.innerHTML = html;
    }}

    function renderAll() {{
      renderHeaderStats();
      renderAlertsAndCombos();
      renderCharts();
      renderHotels();
    }}

    renderAll();
    probeServer();
  </script>
</body>
</html>
"""


def write_dashboard_files(
    payload: Dict[str, Any],
    out_path: Path,
    copy_path: Path | None = None,
    docs_path: Path | None = None,
) -> None:
    html = build_dashboard_html(payload)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html, encoding="utf-8")
    if docs_path:
        docs_path.parent.mkdir(parents=True, exist_ok=True)
        docs_path.write_text(html, encoding="utf-8")
    if copy_path and copy_path.parent.exists():
        copy_path.write_text(html, encoding="utf-8")
