@echo off
title Assignment 11 - Salah Seq2Seq bot
cd /d "%~dp0"
set "PY=D:\nlp-tools\nlp-env\Scripts\python.exe"
if not exist "%PY%" set "PY=python"

if not exist salah_model.pt (
    echo Training the model first...
    "%PY%" train.py
    if errorlevel 1 (
        echo Model training failed.
        pause
        exit /b 1
    )
)

echo [1/3] Ollama, for the comparison with Qwen (port 11434)...
set "OLLAMA_MODELS=D:\nlp-tools\ollama-models"
if exist "D:\nlp-tools\ollama\ollama.exe" start "Ollama - keep open" cmd /k "D:\nlp-tools\ollama\ollama.exe" serve

echo [2/3] FastAPI (port 8001)...
start "FastAPI - keep open" cmd /k ""%PY%" -m uvicorn app:app --port 8001"
set /a tries=0
:wait_api
set /a tries+=1
if %tries% gtr 30 (
    echo FastAPI failed to start on port 8001.
    pause
    exit /b 1
)
ping -n 2 127.0.0.1 >nul
curl -s -f -o nul http://127.0.0.1:8001 || goto wait_api

echo [3/3] Opening the page
start "" http://127.0.0.1:8001
