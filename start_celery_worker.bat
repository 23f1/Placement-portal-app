@echo off
cd /d "%~dp0"
echo Starting Celery Worker for Placement Portal...
echo Make sure Memurai/Redis is running on 127.0.0.1:6379
echo.

if exist ".venv\Scripts\activate.bat" (
    call .venv\Scripts\activate.bat
) else (
    echo WARNING: .venv not found - using system Python
)

echo Starting worker (pool=solo for Windows)...
echo Queues: celery, notifications, reports, exports
echo.
celery -A celery_app.celery worker --loglevel=info --pool=solo -Q celery,notifications,reports,exports
pause
