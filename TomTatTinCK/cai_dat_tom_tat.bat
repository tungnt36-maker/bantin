@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo === Cai "Tom Tat Tin CK" (chay doc lap) ===
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tao_icon_tom_tat.ps1"
echo.
echo Neu tren co dong LOI mau do: chup man hinh nay gui lai.
pause
