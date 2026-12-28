@echo off
rem Tim Python 3.10 tro len, ghi lenh goi vao bien PY. Tep .bat chi dung chu khong dau de cmd khong doc sai.
set "PY="
py -3 -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>nul
if not errorlevel 1 set "PY=py -3"
if defined PY exit /b 0
python -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>nul
if not errorlevel 1 set "PY=python"
if defined PY exit /b 0
echo.
echo  Chua tim thay Python 3.10 tro len tren may nay.
echo  1. Tai Python tai https://www.python.org/downloads/windows/
echo  2. Khi cai, danh dau o "Add python.exe to PATH".
echo  3. Mo lai tep nay.
echo.
exit /b 1
