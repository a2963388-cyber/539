#!/bin/bash
# 開機後與排程時段自動抓取最新彩券開獎（com.lottery.update）
# 2026-11-18：加時間戳。F5 來源 lottolyzer 公布時間不固定（11/18 到 11:00 都還沒有 11/17 那期），
#             沒有時間戳就查不出「是排程沒跑還是來源還沒更新」。
sleep 10  # 等網路就緒
echo "════ $(date '+%F %H:%M:%S') update_all 開始 ════"
# 2026-12-12：雲端 GitHub Actions 也會更新（:40 分），先同步再抓，避免兩邊推送衝突
cd /Users/dujunyang/539 && git pull -q --rebase --autostash || echo "⚠️ git pull 失敗（繼續用本機資料）"
/usr/bin/python3 /Users/dujunyang/539/539_fetch.py
/usr/bin/python3 /Users/dujunyang/539/fantasy5_fetch.py
/usr/bin/python3 /Users/dujunyang/539/marksix_fetch.py
# 2026-12-12：三個 fetch 之後掃巧合雷達（data_coinc.js，三個網頁「🎲 巧合」分頁用；描述性、不影響選號）
/usr/bin/python3 /Users/dujunyang/539/coincidence_scan.py
echo "════ $(date '+%F %H:%M:%S') update_all 結束 ════"
