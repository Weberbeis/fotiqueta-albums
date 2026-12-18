@echo off
cd /d "%~dp0"
py -3.14 -B Nextcloud_Alben.py
if errorlevel 1 pause
