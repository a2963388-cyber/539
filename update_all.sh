#!/bin/bash
# 開機後與排程時段自動抓取最新彩券開獎（com.lottery.update）
# 2026-11-18：加時間戳。F5 來源 lottolyzer 公布時間不固定（11/18 到 11:00 都還沒有 11/17 那期），
#             沒有時間戳就查不出「是排程沒跑還是來源還沒更新」。
sleep 10  # 等網路就緒
echo "════ $(date '+%F %H:%M:%S') update_all 開始 ════"
# 2026-12-12：雲端 GitHub Actions 也會更新（:40 分），先同步再抓，避免兩邊推送衝突
# 2026-12-17：pull 失敗時不能停在 rebase 中途（之後每班都會壞），先 abort 回原狀
# 2026-12-20：雲端與 Mac 都會重寫 data_coinc.js／data_weekly.js（自動產生檔），同步必衝突 → 12/19 起推不上去一天。
#             衝突若只在這兩個檔，直接採雲端版本繼續 rebase（下面 coincidence_scan.py 會重算）；碰到其他檔才放棄。
GEN_FILES="data_coinc.js data_weekly.js"
sync_repo() {
  git pull -q --rebase --autostash && return 0
  local i=0
  while [ -d .git/rebase-merge ] || [ -d .git/rebase-apply ]; do
    i=$((i+1)); [ $i -gt 30 ] && return 1
    local c; c=$(git diff --name-only --diff-filter=U)
    [ -z "$c" ] && return 1
    for f in $c; do case " $GEN_FILES " in *" $f "*) ;; *) echo "⚠️ 衝突在非自動產生檔：$f"; return 1;; esac; done
    # rebase 中 --ours＝雲端（upstream）版本
    git checkout --ours -- $c && git add -- $c || return 1
    echo "🔧 自動產生檔衝突已採雲端版本：$c"
    GIT_EDITOR=true git rebase --continue >/dev/null 2>&1 && break
  done
  ! { [ -d .git/rebase-merge ] || [ -d .git/rebase-apply ]; }
}
cd $HOME/539 && sync_repo || { git rebase --abort 2>/dev/null; echo "⚠️ git pull 失敗（已還原，繼續用本機資料）"; }
/usr/bin/python3 $HOME/539/539_fetch.py
/usr/bin/python3 $HOME/539/fantasy5_fetch.py
/usr/bin/python3 $HOME/539/marksix_fetch.py
# 2026-12-12：三個 fetch 之後掃巧合雷達（data_coinc.js，三個網頁「🎲 巧合」分頁用；描述性、不影響選號）
/usr/bin/python3 $HOME/539/coincidence_scan.py
git -C $HOME/539 push -q 2>/dev/null || echo "⚠️ git push 失敗"
echo "════ $(date '+%F %H:%M:%S') update_all 結束 ════"
