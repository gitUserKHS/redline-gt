# 배포 폴더 만들기: dist\RedlineGT 만 복사하면 다른 PC에서도 실행된다
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
& .\build.ps1
$d = 'dist\RedlineGT'
New-Item -ItemType Directory -Force $d | Out-Null
Copy-Item bin\RedlineGT.exe $d -Force
# 교통 차량을 만들 때 쓴 중간 모델은 게임이 읽지 않으므로 뺀다
$skip = @('civ_*_lo.rmsh','civ_*_far.rmsh','wheel_civ*.rmsh') + ('bus','hatch','sedan','suv','taxi','truck','van' | ForEach-Object { "civ_$_.rmsh" })
foreach ($x in 'shaders','assets') { robocopy $x "$d\$x" /XF $skip /MIR /NFL /NDL /NJH /NJS /NP | Out-Null; if ($LASTEXITCODE -ge 8) { throw "$x 복사 실패" } }
# 처음 켤 때 기다리지 않도록 셰이더와 지형을 미리 만들어 함께 넣는다. 셰이더 원본이 바뀌면 이름(해시)이 달라져 게임이 알아서 다시 만든다
Start-Process bin\RedlineGT.exe -ArgumentList '-cook 1' -Wait -WindowStyle Hidden
Start-Process bin\RedlineGT.exe -ArgumentList '-smoke 1' -Wait
New-Item -ItemType Directory -Force "$d\cache" | Out-Null
$used = @(Get-Content cache\used.txt); if ($used.Count -lt 50) { throw '셰이더를 미리 만들지 못했습니다' }
foreach ($f in $used + (Get-ChildItem cache\*.bin | ForEach-Object Name)) { Copy-Item "cache\$f" "$d\cache" -Force }
Copy-Item README.md $d -Force
Write-Host "[배포] $d" -ForegroundColor Green
exit 0
