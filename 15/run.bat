@echo off
title Assignment 15 - Itqan
cd /d "%~dp0"
set "PY=D:\nlp-tools\nlp-env\Scripts\python.exe"
if not exist "%PY%" set "PY=python"

echo [1/2] FastAPI (port 8015)...
start "FastAPI - keep open" cmd /k ""%PY%" -m uvicorn app:app --port 8015"
set /a TRIES=0
:wait_api
set /a TRIES+=1
if %TRIES% gtr 60 echo FastAPI did not start. Read the error in its window. & pause & exit /b 1
ping -n 2 127.0.0.1 >nul
curl -s -f -o nul http://127.0.0.1:8015 || goto wait_api

echo [2/2] Opening the page (Chrome or Edge, for the microphone)
start "" http://127.0.0.1:8015
