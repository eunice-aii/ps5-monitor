# PS5 光碟版監控

每 5 分鐘由 GitHub Actions 啟動，每 60 秒查 PChome 24h、Yahoo購物中心、誠品線上、東森購物、Costco、巴哈商城、宏碁遊戲，找到「PS5 光碟版或數位版主機（不含 Pro）、≤ NT$22,000、可購買」就推播到手機（ntfy）。

- 改價格上限：`.github/workflows/monitor.yml` 的 `MAX_PRICE`
- 通知管道設在 repo 的 Settings → Secrets：`NTFY_TOPIC`、`TELEGRAM_BOT_TOKEN`、`TELEGRAM_CHAT_ID`、`DISCORD_WEBHOOK`
- 暫停：Actions 分頁 → PS5 監控 → Disable workflow
- 某家連續 30 輪（約 30 分鐘）抓不到會推播提醒，恢復時再推播一次
- 試過但從 GitHub 讀不到、沒加進來的：蝦皮、博客來、Coupang（直接擋連線）、Sony Store（伺服器錯誤）、樂天（逾時）、燦坤、神腦、friDay、全國電子（商品是網頁載入後才出現）
- momo 只有部分 GitHub 機器連得上，已依需求拿掉（2026-12-15）

家樂福（萬家福）的網頁和它自己的庫存查詢，對所有人都顯示「有貨」，實際要看出貨店有沒有庫存，監控分不出真假。同一筆商品從搜尋結果消失 15 分鐘後再出現，才算補貨再通知（2026-12-16）。

家樂福已依需求拿掉不查（2026-12-16），因為它網頁沒貨也標有貨，監控分不出真假。程式裡的 check_carrefour 留著，想加回去時放回 CHECKERS 就好。
