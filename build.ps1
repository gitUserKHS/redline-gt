# REDLINE GT 빌드 스크립트 (MSVC x64, 외부 의존성 없음)
#   .\build.ps1          증분 빌드
#   .\build.ps1 -Run     빌드 후 실행
#   .\build.ps1 -Clean   처음부터 다시 빌드
# 한글 경로에서도 깨지지 않도록 CMake 없이 상대 경로로 cl 을 직접 부른다.
param([switch]$Clean, [switch]$Run, [switch]$Debug)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$vswhere = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
if (-not (Test-Path $vswhere)) { throw 'Visual Studio(C++ 워크로드)가 필요합니다.' }
$vs = & $vswhere -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
if (-not $vs) { throw 'C++ 도구가 설치된 Visual Studio 를 찾지 못했습니다.' }
if (-not $env:REDLINE_VC) {
  foreach ($line in (& cmd /c "`"$vs\VC\Auxiliary\Build\vcvars64.bat`" >nul 2>&1 && set")) {
    if ($line -match '^([^=]+)=(.*)$') { Set-Item -Path "Env:\$($matches[1])" -Value $matches[2] -ErrorAction SilentlyContinue }
  }
  $env:REDLINE_VC = '1'
}
$obj = if ($Debug) { 'build\objd' } else { 'build\obj' }
if ($Clean -and (Test-Path $obj)) { Remove-Item -Recurse -Force $obj }
New-Item -ItemType Directory -Force $obj, 'bin' | Out-Null
$hdr = (Get-ChildItem src\*.h | Measure-Object LastWriteTime -Maximum).Maximum
$todo = @(); $all = @()
foreach ($c in Get-ChildItem src\*.cpp) {
  $o = "$obj\$($c.BaseName).obj"; $all += $o
  if (-not (Test-Path $o) -or (Get-Item $o).LastWriteTime -lt $c.LastWriteTime -or (Get-Item $o).LastWriteTime -lt $hdr) { $todo += "src\$($c.Name)" }
}
$opt = if ($Debug) { '/Od','/Zi','/MTd','/D_DEBUG' } else { '/O2','/Ob3','/fp:fast','/arch:AVX2','/MT','/DNDEBUG','/GL-' }
if ($todo.Count) {
  Write-Host "[build] 컴파일 $($todo.Count)개" -ForegroundColor Cyan
  & cl /nologo /std:c++20 /utf-8 /EHsc /MP /W3 /wd4244 /wd4305 /wd4267 /wd4996 /wd4838 /DUNICODE /D_UNICODE $opt /c $todo "/Fo$obj\" "/Fd$obj\vc.pdb"
  if ($LASTEXITCODE -ne 0) { throw '컴파일 실패' }
}
if (Test-Path tools\app.rc) { & rc /nologo /fo "$obj\app.res" tools\app.rc; $all += "$obj\app.res" }
$exe = 'bin\RedlineGT.exe'
& link /nologo /SUBSYSTEM:WINDOWS /ENTRY:mainCRTStartup "/OUT:$exe" $all d3d11.lib dxgi.lib d3dcompiler.lib d2d1.lib dwrite.lib dxguid.lib user32.lib gdi32.lib ole32.lib oleaut32.lib windowscodecs.lib xaudio2.lib xinput.lib imm32.lib shell32.lib winmm.lib dwmapi.lib runtimeobject.lib $(if ($Debug) { '/DEBUG' })
if ($LASTEXITCODE -ne 0) { throw '링크 실패' }
Write-Host "[build] 완료 -> $exe" -ForegroundColor Green
if ($Run) { & ".\$exe" }
