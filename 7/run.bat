@echo off
chcp 65001 > nul
echo ========================================================
echo   تشغيل روبوت مطعم القدس لحجز الطاولات والاستفسارات
echo   Restaurant Table Reservation Chatbot (Assignment #7)
echo ========================================================
echo.

where py >nul 2>nul
if %errorlevel% equ 0 (
    echo [OK] Using 'py' launcher...
    py app.py
    goto :end
)

where python >nul 2>nul
if %errorlevel% equ 0 (
    echo [OK] Using 'python'...
    python app.py
    goto :end
)

if exist "C:\Users\PC\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" (
    echo [OK] Using system python runtime...
    "C:\Users\PC\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" app.py
    goto :end
)

echo [ERROR] لم يتم العثور على بايثون. يرجى تثبيت Python أو تشغيل app.py يدوياً.
pause

:end
