@echo off
cd /d E:\claude\finrobot_gbpa
taskkill /F /IM python.exe >nul 2>&1
timeout /t 2 /nobreak >nul
python main.py
pause
