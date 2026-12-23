#!/bin/bash
# 핸들링/변속 측정: 세 차를 동시에 잰다.  bash tools/test/handling.sh [결과 이름]
cd "$(dirname "$0")/../.."; n=${1:-now}
for c in 0 1 2; do timeout 100 ./bin/RedlineGT.exe -handling $c > build/hd_${n}_$c.txt & done; wait
for c in 0 1 2; do sed -n '/=====/,$p' build/hd_${n}_$c.txt; done
