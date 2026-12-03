# 明鉴即时看盘台 · 台股实时版

- 数据源：台湾证券交易所 mis 实时行情（免登录）。
- GitHub Actions 每 5 分钟抓一次写进 `data.json`；页面每 30 秒重取，标题栏显示数据时间。
- 打开网页即看最新行情，不用开任何本地程序。

页面 `index.html` ｜ 抓取 `fetch_twse.py` ｜ 定时 `.github/workflows/update.yml`
