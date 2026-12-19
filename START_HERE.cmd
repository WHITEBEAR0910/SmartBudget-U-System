@echo off
setlocal EnableExtensions
call :launch
if errorlevel 1 pause
exit /b
:launch
cd /d "%~dp0"
if errorlevel 1 (
 echo ERROR: Cannot enter the project folder.
 exit /b 1
)
title SmartBudget U - Local Web v2
chcp 65001 >nul
if not exist "app.py" (
 echo ERROR: app.py is missing. Extract the entire ZIP before starting.
 exit /b 2
)
set "PYEXE="
echo Checking Python...
where py >nul 2>nul
if not errorlevel 1 (
 py -3 -c "import sys;sys.exit(0 if sys.version_info >= (3,10) else 1)" >nul 2>nul
 if not errorlevel 1 set "PYEXE=py -3"
)
if not defined PYEXE (
 where python >nul 2>nul
 if not errorlevel 1 (
  python -c "import sys;sys.exit(0 if sys.version_info >= (3,10) else 1)" >nul 2>nul
  if not errorlevel 1 set "PYEXE=python"
 )
)
if not defined PYEXE (
 echo ERROR: Python 3.10 or newer was not detected.
 echo Install it from https://www.python.org/downloads/windows/ and add to PATH.
 exit /b 4
)
echo Python detected:
%PYEXE% --version
%PYEXE% -c "import flask" >nul 2>nul
if errorlevel 1 (
 echo Installing Flask dependencies for first use. Internet required.
 %PYEXE% -m pip install --disable-pip-version-check --timeout 12 --retries 1 -r requirements.txt
 if errorlevel 1 (
  echo ERROR: pip install failed. Check the internet connection.
  exit /b 5
 )
)
echo.
echo Starting SmartBudget U server...
echo Wait for READY, then use the URL shown below.
echo Keep this window open while using the site.
echo.
%PYEXE% -u app.py
exit /b %ERRORLEVEL%
