@echo off
setlocal enableextensions

set "PY=C:\Program Files\Python310\python.exe"
if not exist "%PY%" (
  echo Python 3.10 not found at: %PY%
  exit /b 1
)

if /I "%~1"=="-h" goto :usage
if /I "%~1"=="--help" goto :usage
if /I "%~1"=="/h" goto :usage

set "ID=%~1"
if "%ID%"=="" set "ID=04281"

set "SHOW="
if /I "%~2"=="--show" set "SHOW=--show"
if /I "%~2"=="show" set "SHOW=--show"
if /I "%~2"=="/show" set "SHOW=--show"

"%PY%" "%~dp0crawling4.py" --id "%ID%" %SHOW%
exit /b %ERRORLEVEL%

:usage
echo Usage:
echo   %~nx0 [ID] [--show]
echo Examples:
echo   %~nx0 04270 --show
echo   %~nx0 04270
exit /b 0
