@echo off
title Assignment 12 - PPU Rasa bot
cd /d "%~dp0"
if exist "D:\nlp-tools\rasa-env\Scripts\activate.bat" call "D:\nlp-tools\rasa-env\Scripts\activate.bat"
set "PYTHONWARNINGS=ignore"
set "SQLALCHEMY_SILENCE_UBER_WARNING=1"
set "PYTHONUTF8=1"
set "SANIC_HOST=127.0.0.1"

if not exist models\*.tar.gz (
    echo Training the bot first...
    rasa train
)

echo [1/3] Custom actions server (port 5055)...
start "Rasa actions - keep open" cmd /k rasa run actions

echo [2/3] Rasa server (port 5005), this takes about a minute...
start "Rasa server - keep open" cmd /k rasa run -i 127.0.0.1 --enable-api --cors "*"
:wait_rasa
ping -n 3 127.0.0.1 >nul
curl -s -f -o nul http://127.0.0.1:5005/status || goto wait_rasa

echo [3/3] Opening the page
start "" index.html
