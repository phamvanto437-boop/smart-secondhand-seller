@echo off
rem Mo cua so dong lenh da san sang de go cac lenh o muc 9 cua dac ta.
setlocal
cd /d "%~dp0"
chcp 65001 >nul
call tools\find_python.bat
if errorlevel 1 (
  pause
  exit /b 1
)
%PY% main.py --help
echo.
echo  Go lenh theo mau:  %PY% main.py find desk
echo.
cmd /k
