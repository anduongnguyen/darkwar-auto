@echo off
cd /d "%~dp0"
echo ==============================================
echo  AUTO DARK WAR - ban dong lenh (F10 de dung)
echo ==============================================
echo  1. CHAM SOC ACC        (huan luyen linh tiep + chua tri, KHONG danh zombie)
echo  2. CHAM SOC + DANH ZOMBIE
echo.
choice /c 12 /n /m "Chon 1 hoac 2: "
if errorlevel 2 (
    python bot.py
) else (
    python bot.py --no-rally
)
pause
