@echo off
title Assignment 11 - Salah Seq2Seq bot
cd /d "%~dp0"
set "PY=D:\nlp-tools\nlp-env\Scripts\python.exe"
if not exist "%PY%" set "PY=python"

if not exist salah_model.pt (
    echo Training the model first...
    "%PY%" train.py
)

echo [1/2] FastAPI (port 8001)...
start "FastAPI - keep open" cmd /k ""%PY%" -m uvicorn app:app --port 8001"
:wait_api
ping -n 2 127.0.0.1 >nul
curl -s -f -o nul http://127.0.0.1:8001 || goto wait_api

echo [2/2] Opening the page
start "" http://127.0.0.1:8001
