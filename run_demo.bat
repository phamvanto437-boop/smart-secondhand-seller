@echo off
rem Chay lan luot cac lenh o muc 9 tren mot kho rieng (data\demo_run), khong dung toi kho that.
setlocal
cd /d "%~dp0"
chcp 65001 >nul
call tools\find_python.bat
if errorlevel 1 goto end
%PY% tools\demo.py
:end
pause
