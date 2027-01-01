@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo === Formula Manager Bot ===
if not exist ".env" (
    copy ".env.example" ".env" >nul
    echo Создан файл .env из .env.example.
    echo Откройте .env и впишите BOT_TOKEN от @BotFather и ADMIN_IDS от @userinfobot!
    notepad ".env"
    pause
    exit /b 1
)
python -m pip install -r requirements.txt --quiet
python main.py
pause
