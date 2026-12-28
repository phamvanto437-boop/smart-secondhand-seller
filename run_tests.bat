@echo off
rem Chay toan bo kiem thu, luu ket qua vao docs\test_results.md
setlocal
cd /d "%~dp0"
chcp 65001 >nul
call tools\find_python.bat
if errorlevel 1 goto end
%PY% -c "import pytest" >nul 2>nul
if errorlevel 1 (
  echo  Dang cai pytest, can mang o lan dau...
  %PY% -m pip install --quiet pytest
)
%PY% tools\run_tests.py
:end
pause
