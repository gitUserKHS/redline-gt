#!/bin/bash
# 메뉴 선택 검사: 다섯 묶음을 동시에 돌린다.  bash tools/test/menu.sh
cd "$(dirname "$0")/../.."
for i in 1 2 3 4 5; do (timeout 90 ./bin/RedlineGT.exe -demo "tools\\test\\menu_$i.txt" -w 960 -h 540 | grep "메뉴검사\|알 수") & done; wait
