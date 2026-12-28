@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
echo 正在请求 Windows 管理员权限以注册每 3 小时静默定时任务 (Korea2027HotelPriceTracker)...
powershell -NoProfile -ExecutionPolicy Bypass -Command "Start-Process powershell.exe -Verb RunAs -Wait -ArgumentList '-NoProfile -ExecutionPolicy Bypass -NoExit -File \"%~dp0setup_schedule.ps1\"'"
endlocal
