@echo off
REM Daily Podcast Trend Collection - Windows Batch File
REM This script is called by Windows Task Scheduler

cd /d "%~dp0"

set DATE=%date:~10,4%-%date:~4,2%-%date:~7,2%
set LOG_FILE=logs\collection_%DATE%.log

REM Create directories if needed
if not exist logs mkdir logs
if not exist reports mkdir reports

echo [%time%] === Podcast Trend Collection Started === >> "%LOG_FILE%"

REM Run the master collection script (iTunes only by default, no API keys needed)
echo [%time%] Running collection... >> "%LOG_FILE%"
python "%~dp0collect_all.py" --itunes-only >> "%LOG_FILE%" 2>&1

REM If Podcast Index keys are set, run full collection instead
REM Uncomment the line below and comment out the --itunes-only line above
REM python "%~dp0collect_all.py" >> "%LOG_FILE%" 2>&1

echo [%time%] === Collection Complete === >> "%LOG_FILE%"

REM Generate a quick summary to a dated report file
python "%~dp0itunes_collector.py" summary > "reports\itunes_summary_%DATE%.txt" 2>&1

echo Collection complete. Check logs\collection_%DATE%.log for details.
