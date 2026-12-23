@echo off
rem Baut in Anleitung\de, \en, \es je Teil ein PDF mit Edge (wie Fotiqueta). Protokoll: docs\pdf_protokoll.txt
cd /d "%~dp0"
py -3.14 -B pdf_bauen.py > pdf_protokoll.txt 2>&1
