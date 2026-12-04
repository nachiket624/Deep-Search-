@echo off
title Deep Search Beta Setup
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install_beta.ps1"
if %ERRORLEVEL% NEQ 0 (
    echo Installation failed with error %ERRORLEVEL%.
    pause
    exit /b %ERRORLEVEL%
)
pause
