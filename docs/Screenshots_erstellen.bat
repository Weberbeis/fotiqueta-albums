@echo off
cd /d "%~dp0"
py -3.14 -B screenshots.py > screenshots_protokoll.txt 2>&1
