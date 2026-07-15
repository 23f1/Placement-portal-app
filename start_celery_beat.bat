@echo off
cd /d "%~dp0"
echo Starting Celery Beat scheduler for Placement Portal...
echo.

if exist ".venv\Scripts\activate.bat" (
    call .venv\Scripts\activate.bat
) else (
    echo WARNING: .venv not found - using system Python
)

echo Scheduled: daily reminders 08:00, monthly reports 1st 09:00 UTC
echo.
celery -A celery_app.celery beat --loglevel=info
pause
