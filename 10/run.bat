@echo off
title Assignment 10 - Zaytouna support bot
cd /d "%~dp0"
set "ES=D:\nlp-tools\elasticsearch\elasticsearch-8.17.0\bin\elasticsearch.bat"
set "PY=D:\nlp-tools\nlp-env\Scripts\python.exe"
if not exist "%PY%" set "PY=python"
set "ES_JAVA_HOME="

echo [1/3] Elasticsearch (port 9200), the first start takes 2-3 minutes, please wait...
curl -s -o nul http://127.0.0.1:9200 || start "Elasticsearch - keep open" /min cmd /k "%ES%"
:wait_es
ping -n 3 127.0.0.1 >nul
curl -s -f -o nul "http://127.0.0.1:9200/_cluster/health" || goto wait_es

echo [2/3] FastAPI (port 8000)...
start "FastAPI - keep open" cmd /k ""%PY%" -m uvicorn app:app --port 8000"
:wait_api
ping -n 2 127.0.0.1 >nul
curl -s -f -o nul http://127.0.0.1:8000 || goto wait_api

echo [3/3] Opening the page
start "" http://127.0.0.1:8000
