# 2027 韩国冬日酒店 6h 价格折线追踪器（GitHub Actions 24/7 云端版）

零验证码（Zero-CAPTCHA）、全自动每 6 小时追踪釜山海云台 4 家（2027/01/24→27 · 3 晚）与首尔精选 4 家（2027/01/27→30 · 3 晚）的实时 OTA 报价折线图，并通过 **PushPlus（推送加）** 自动推送至微信（支持一对多群组让伴侣同步收到），配合 **GitHub Pages** 随时在手机微信内查看完整交互式折线看板。

## 追踪酒店清单（2 成人 · 1 间 · CNY）
- **釜山 · 海云台 (`2027-01-24 → 2027-01-27`, 3 晚)**：L7 海云台 (+10% 税)、Shilla Stay 海云台 (+10% 税)、Grand Josun 釜山 (+21% 税费)、威斯汀朝鲜 釜山 (+21% 税费)
- **首尔 · 精选 (`2027-01-27 → 2027-01-30`, 3 晚)**：voco 江南新沙、龙山 ROKAUS、明洞九树 2 号店、Hotel28 明洞（均 +10% 税）

> **口径说明**：数据源为 `data.xotelo.com/api/rates`，追踪各 OTA 最低基础房型（2 成人 1 间）的税前均价作为实时行情趋势；实际订双床房（Twin）请点击看板或微信卡片内的预填日期直达链接核验房型与含税结算价。

---

## 3 分钟部署到 GitHub Actions（电脑关机也 24/7 运行）

### 1. 推送本仓库到 GitHub
在 GitHub 新建一个仓库（例如 `korea-2027-hotel-tracker`，若希望在微信直接内嵌折线长图 + 在线交互看板，建议设为 **Public** 仓库并启用 GitHub Pages；若设为 Private 仓库不启 Pages，微信依然会收到完整的纯内联 HTML 行情对比卡片）：
```bash
git remote add origin https://github.com/<你的用户名>/<仓库名>.git
git push -u origin main
```

### 2. 开启 GitHub Pages（推荐 · 启用后微信卡片自动带折线长图）
进入仓库 **Settings → Pages**：
- **Source**：`Deploy from a branch`
- **Branch**：`main` / `/docs` → 点击 **Save**
- 等待约 30 秒，获得公开网址：`https://<你的用户名>.github.io/<仓库名>/`

### 3. 配置 GitHub Secrets（安全存放微信推送密钥）
进入仓库 **Settings → Secrets and variables → Actions → New repository secret**：
- `PUSHPLUS_TOKEN`：**必填**，微信关注「pushplus 推送加」公众号免费领取的 Token。
- `PUSHPLUS_TOPIC`：选填，在 PushPlus 新建「一对多群组」后的群组编码（伴侣扫码进群即可同步收到微信推送）。
- `DASHBOARD_URL`：选填（开启 Pages 后强烈推荐填 `https://<你的用户名>.github.io/<仓库名>/`），配置后微信卡片顶部自动展示最新折线图 + 交互看板直达按钮！
- `SERVERCHAN_SENDKEY`：选填，备选 Server酱 SendKey。

> **安全提示**：请勿将真实 Token 写入 `config.json` 提交到 Git！环境变量（Secrets）始终优先于 `config.json`。

### 4. 一键手动测试运行
进入仓库 **Actions → Korea 2027 Hotel 6h Price Tracker → Run workflow**，勾选 `force_push` 点击运行，约 1 分钟内微信即可收到首条云端推送！之后每天 **00:05 / 06:05 / 12:05 / 18:05（北京时间）** 自动巡检。

---

## 本地 Windows 运行（可选）
- 双击 `打开价格折线图看板.bat`：启动 `http://127.0.0.1:8765` 交互看板（支持手动实时抓价、本地调目标价与微信测试推送）。
- 双击 `立即抓价一次.bat`：手动抓价并刷新 `out/` 与 `docs/`。
- 双击 `安装6小时定时任务.bat`：如需本地 Windows 定时巡检，按 UAC 提示点「是」注册任务计划。
