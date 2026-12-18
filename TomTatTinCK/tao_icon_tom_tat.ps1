param([switch]$ChiIcon)
# Cai "Tom Tat Tin CK" (chay doc lap): chep vao %USERPROFILE%\TomTatTinCK, cai thu vien Python, tao icon Desktop + menu Start
$ErrorActionPreference = 'Continue'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$ten  = 'Tóm Tắt Tin CK'
$dest = Join-Path $env:USERPROFILE 'TomTatTinCK'
$ws   = New-Object -ComObject WScript.Shell
$desk = [Environment]::GetFolderPath('Desktop')
$prog = [Environment]::GetFolderPath('Programs')

# 1) Chep tool vao thu muc co dinh (xoa thu muc giai nen sau cung duoc)
if ((Resolve-Path $here).Path.TrimEnd('\') -ne $dest.TrimEnd('\')) {
  New-Item -ItemType Directory -Force -Path $dest | Out-Null
  Copy-Item -Path (Join-Path $here '*') -Destination $dest -Recurse -Force
  Write-Host "Da chep tool vao: $dest" -ForegroundColor Green
}
$main = Join-Path $dest 'tom_tat_tin.py'
$ico  = Join-Path $dest 'icon_tom_tat.ico'

# 2) Tim Python that (bo qua ban gia Microsoft Store)
$py = $null
try { $x = (& py -3 -c "import sys;print(sys.executable)" 2>$null); if ($x -and (Test-Path $x)) { $py = $x } } catch {}
if (-not $py) {
  $g = Get-Command python.exe -All -ErrorAction SilentlyContinue | Where-Object { $_.Source -notlike '*WindowsApps*' } | Select-Object -First 1
  if ($g) { $py = $g.Source }
}
if (-not $py) {
  $c = Get-ChildItem "$env:LOCALAPPDATA\Programs\Python\Python3*\python.exe", "$env:ProgramFiles\Python3*\python.exe" -ErrorAction SilentlyContinue | Sort-Object FullName -Descending | Select-Object -First 1
  if ($c) { $py = $c.FullName }
}
if (-not $py) {
  Write-Host 'LOI: may chua cai Python.' -ForegroundColor Red
  Write-Host 'Tai Python tai https://www.python.org/downloads/ -> khi cai TICK "Add python.exe to PATH" -> chay lai file nay.' -ForegroundColor Yellow
  exit 1
}
Write-Host "Python: $py"
$pyw = Join-Path (Split-Path $py) 'pythonw.exe'; if (-not (Test-Path $pyw)) { $pyw = $py }

# 3) Cai thu vien
if (-not $ChiIcon) {
  Write-Host 'Dang cai thu vien (lan dau mat 1-3 phut)...' -ForegroundColor Cyan
  & $py -m pip install -q --disable-pip-version-check -U requests beautifulsoup4 pillow pypdf python-docx playwright edge-tts gTTS imageio-ffmpeg
  if ($LASTEXITCODE -ne 0) { Write-Host 'Canh bao: cai thu vien co loi (xem dong tren). Tool van thu mo.' -ForegroundColor Yellow }
  else { Write-Host 'Thu vien OK' -ForegroundColor Green }
}

# 4) Tao icon (ten KHONG DAU: WScript khong luu duoc ten co dau)
$ten2 = 'Tom Tat Tin CK'
$ok = 0; $taoDuoc = @()
foreach ($d in @($desk, $prog)) {
  try {
    Get-ChildItem -LiteralPath $d -Filter '*Tin CK*.lnk' -ErrorAction SilentlyContinue | Remove-Item -Force -ErrorAction SilentlyContinue
    Get-ChildItem -LiteralPath $d -Filter 'TomTatTinCK_tam.lnk' -ErrorAction SilentlyContinue | Remove-Item -Force -ErrorAction SilentlyContinue
    $f = Join-Path $d "$ten2.lnk"
    $lk = $ws.CreateShortcut($f)
    $lk.TargetPath = $pyw
    $lk.Arguments = '"' + $main + '"'
    $lk.WorkingDirectory = $dest
    $lk.IconLocation = "$ico,0"
    $lk.Description = 'Tram bien tap tin chung khoan'
    $lk.Save()
    if (Test-Path -LiteralPath $f) { $ok++; $taoDuoc += $f; Write-Host "  Da tao: $f" -ForegroundColor Green }
    else { Write-Host "  Khong thay file sau khi tao: $f" -ForegroundColor Red }
  } catch { Write-Host "Loi tao icon o $d : $_" -ForegroundColor Red }
}
if ($ok -gt 0) {
  Write-Host "XONG: icon '$ten2' da nam ngoai Desktop. Bam dup de mo." -ForegroundColor Green
  Start-Process explorer.exe -ArgumentList ('/select,"' + $taoDuoc[0] + '"')
} else {
  Write-Host 'LOI: khong tao duoc icon. Mo tool bang cach bam dup file MO_TOOL.bat trong thu muc:' -ForegroundColor Red
  Write-Host "  $dest" -ForegroundColor Yellow
  Start-Process explorer.exe -ArgumentList ('"' + $dest + '"')
  exit 1
}
