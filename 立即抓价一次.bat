@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
echo ============================================================
echo   2027 韩国冬日酒店 3h 携程系价格追踪 - 手动立即抓价
echo ============================================================
python "%~dp0fetch_prices.py"
echo.
echo 完成！输出已更新至 out\latest_chart.png 与 out\hotel_price_dashboard.html
pause
endlocal
