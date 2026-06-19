@echo off
cd /d "%~dp0"
start "Event Volatility Trading Lab" /min python run_server.py
echo Dashboard started in background: http://127.0.0.1:8030
echo Open http://127.0.0.1:8030 in your browser.

