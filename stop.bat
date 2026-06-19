@echo off
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8030" ^| findstr "LISTENING"') do (
  taskkill /PID %%a /F
  echo Stopped process %%a
)

