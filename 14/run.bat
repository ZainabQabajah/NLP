@echo off
title Assignment 14 - Hospital bot
cd /d "%~dp0"
set "PY=D:\nlp-tools\nlp-env\Scripts\python.exe"
if not exist "%PY%" set "PY=python"

echo [1/3] Mailpit, the test mailbox (port 8025)...
set "MAILPIT=D:\nlp-tools\mailpit\mailpit.exe"
curl -s -o nul http://127.0.0.1:8025 || if exist "%MAILPIT%" start "Mailpit - keep open" /min cmd /k "%MAILPIT%" --listen 127.0.0.1:8025 --smtp 127.0.0.1:1025

echo [2/3] FastAPI (port 8014)...
start "FastAPI - keep open" cmd /k ""%PY%" -m uvicorn app:app --port 8014"
set /a TRIES=0
:wait_api
set /a TRIES+=1
if %TRIES% gtr 60 echo FastAPI did not start. Read the error in its window. & pause & exit /b 1
ping -n 2 127.0.0.1 >nul
curl -s -f -o nul http://127.0.0.1:8014 || goto wait_api

echo [3/3] Opening the page and the mailbox
start "" http://127.0.0.1:8025
start "" http://127.0.0.1:8014
