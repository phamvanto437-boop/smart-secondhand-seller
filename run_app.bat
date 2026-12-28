@echo off
rem Mo giao dien do hoa. Bam dup de chay.
setlocal
title Thanh ly do cu
cd /d "%~dp0"
chcp 65001 >nul
call tools\find_python.bat
if errorlevel 1 goto failed
%PY% main.py gui
if errorlevel 1 goto failed
exit /b 0
:failed
echo.
echo  Chuong trinh dung vi loi o tren.
pause
exit /b 1
