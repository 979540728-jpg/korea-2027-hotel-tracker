# 2027 韩国冬日酒店 3h 携程系价格折线追踪器（GitHub Actions 24/7 云端版）

零验证码（Zero-CAPTCHA）、全自动 **每 3 小时** 追踪釜山海云台 4 家（2027/01/24→27 · 3 晚）与首尔精选 4 家（2027/01/27→30 · 3 晚）的 **携程系 Trip.com（CtripTA）** 实时报价折线图；暂缺 Trip.com 报价的酒店自动以 **虚线** 标注其他平台参考底价，并在每家卡片首位提供 **1 键跳转中国国内携程**（预填日期与酒店名）核验会员价与双床房型！

- **在线交互式折线图看板**：https://979540728-jpg.github.io/korea-2027-hotel-tracker/
- **最新高清折线长图 PNG**：https://979540728-jpg.github.io/korea-2027-hotel-tracker/latest_chart.png

## 追踪口径说明（100% 透明）
- **为什么主线用携程系 `Trip.com (CtripTA)` 而非直接抓取国内携程网页？**
  中国国内携程（`hotels.ctrip.com` / `m.ctrip.com`）对未登录自动化读取开启了反爬加密与滑块校验（`spiderDefenceSdk` / 价格掩码为 `?`）。本工具坚持零绕过原则，通过公开接口 `data.xotelo.com/api/rates` 实时追踪同集团国际版 **Trip.com (`CtripTA`)** 的 2 成人 1 间税前均价作为价格趋势主线（实线），并在卡片首位提供国内携程一键直达按钮核验实时会员券后价与双床（Twin）房型。
- **实线 vs 虚线区别**：
  - **实线**：携程系 `Trip.com (CtripTA)` 实时报价（当前 6/8 家在线）
  - **虚线**：当日暂缺 Trip.com 报价的酒店（如 L7 海云台、威斯汀朝鲜 釜山），自动以虚线标注当前最低其他 OTA 参考底价，并明确显示 `缺 Trip.com · 参考 {渠道}`。
- **自动巡检频率**：GitHub Actions 每天 **8 次**（每 3 小时）：北京时间 `00:05 / 03:05 / 06:05 / 09:05 / 12:05 / 15:05 / 18:05 / 21:05`（`cron: '5 1,4,7,10,13,16,19,22 * * *'` UTC）。

## 启用微信 PushPlus 3h 自动推送（1 步完成）
1. 打开仓库 **Settings → Secrets and variables → Actions → New repository secret**：
   - `PUSHPLUS_TOKEN`：微信关注「pushplus 推送加」公众号免费领取的 Token。
   - `PUSHPLUS_TOPIC`（选填）：PushPlus 一对多群组编码，填后伴侣扫码入群即可同步收到微信推送。
   - `DASHBOARD_URL`：已配置为 `https://979540728-jpg.github.io/korea-2027-hotel-tracker/`（微信卡片顶部自动嵌入最新折线图 + 交互看板入口）。
2. 进入仓库 **Actions → Korea 2027 Hotel 3h Price Tracker → Run workflow** 即可立即测试推送。
