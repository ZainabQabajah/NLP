@echo off
title Assignment 10 - Zaytouna support bot
cd /d "%~dp0"
set "ES=D:\nlp-tools\elasticsearch\elasticsearch-8.17.0\bin\elasticsearch.bat"
set "PY=D:\nlp-tools\nlp-env\Scripts\python.exe"
if not exist "%PY%" set "PY=python"
set "ES_JAVA_HOME="

echo [1/4] Mailpit, the test mailbox (port 8025)...
set "MAILPIT=D:\nlp-tools\mailpit\mailpit.exe"
curl -s -o nul http://127.0.0.1:8025 || if exist "%MAILPIT%" start "Mailpit - keep open" /min cmd /k "%MAILPIT%" --listen 127.0.0.1:8025 --smtp 127.0.0.1:1025

echo [2/4] Elasticsearch (port 9200), the first start takes 2-3 minutes, please wait...
curl -s -o nul http://127.0.0.1:9200 || start "Elasticsearch - keep open" /min cmd /k "%ES%"
:wait_es
ping -n 3 127.0.0.1 >nul
curl -s -f -o nul "http://127.0.0.1:9200/_cluster/health" || goto wait_es

echo [3/4] FastAPI (port 8000)...
start "FastAPI - keep open" cmd /k ""%PY%" -m uvicorn app:app --port 8000"
:wait_api
ping -n 2 127.0.0.1 >nul
curl -s -f -o nul http://127.0.0.1:8000 || goto wait_api

echo [4/4] Opening the page
start "" http://127.0.0.1:8000
