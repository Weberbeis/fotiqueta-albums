@echo off
rem Baut dist\Fotiqueta-Albums.exe, legt ExifTool daneben und erstellt die Verknuepfungen (Desktop und Startmenue).
rem Nach dem Muster von Fotiqueta. Voraussetzung: Python von python.org (mit tkinter).
setlocal
cd /d "%~dp0"
title Fotiqueta Albums - EXE erstellen

for %%m in (Nextcloud_Alben aktualisierung album_schreiben album_tags merker nc_schnittstelle ordner_angaben seite_alben seite_sicherungen seite_system seite_umbenennen seite_verbindungen sicherung sprache stil tresor uebertragung verbindungen verknuepfung) do if not exist "%%m.py" (echo FEHLER: %%m.py fehlt in %CD% & goto ende)
rem Texte in sprachen\<kuerzel>\<bereich>.json - kommen in die EXE (wie in Fotiqueta)
for %%s in (de en es) do if not exist "sprachen\%%s\allgemein.json" (echo FEHLER: sprachen\%%s\allgemein.json fehlt in %CD% & goto ende)
if not exist "bilder\Symbol.ico" (echo FEHLER: bilder\Symbol.ico fehlt in %CD% & goto ende)
if not exist "requirements-build.txt" (echo FEHLER: requirements-build.txt fehlt in %CD% & goto ende)

set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY (where python >nul 2>nul && set "PY=python")
if not defined PY (echo FEHLER: Python nicht gefunden. Bitte von python.org installieren. & goto ende)
%PY% -c "import tkinter" 2>nul
if errorlevel 1 (echo FEHLER: tkinter fehlt. Bitte Python von python.org verwenden. & goto ende)

echo [1/4] PyInstaller in der erprobten Version installieren ...
%PY% -m pip install -r requirements-build.txt
if errorlevel 1 (echo FEHLER bei pip install. & goto ende)

echo [2/4] EXE bauen (dauert etwa 1 Minute) ...
set "ARBEIT=%LOCALAPPDATA%\Fotiqueta-Alben_build"
if exist "dist\Fotiqueta-Albums.exe" del /q "dist\Fotiqueta-Albums.exe" 2>nul
if exist "dist\Fotiqueta-Albums.exe" (echo FEHLER: Fotiqueta Albums ist noch geoeffnet - bitte schliessen und neu starten. & goto ende)
%PY% -m PyInstaller --noconfirm --clean --onefile --windowed --name Fotiqueta-Albums --icon "%CD%\bilder\Symbol.ico" --add-data "%CD%\bilder;bilder" --add-data "%CD%\sprachen;sprachen" --specpath "%ARBEIT%" --workpath "%ARBEIT%" --distpath "%CD%\dist" "%CD%\Nextcloud_Alben.py"
if errorlevel 1 (echo FEHLER beim Bauen. & goto ende)
if not exist "dist\Fotiqueta-Albums.exe" (echo FEHLER: Die EXE wurde nicht erstellt. & goto ende)
rem Alter Name bis zur Freigabe 26.12.18: die alte EXE entfernen, die Verknuepfungen zeigen danach auf die neue
if exist "dist\Fotiqueta-Alben.exe" del /q "dist\Fotiqueta-Alben.exe" 2>nul

rem Anleitung und Neuigkeiten je Sprache (Anleitung\de, Anleitung\en, Anleitung\es), nur PDF und TXT
if exist "Anleitung\" robocopy "Anleitung" "dist\Anleitung" *.pdf *.txt /MIR /R:2 /W:1 /NJH /NJS /NFL /NDL /NP >nul
if exist "LICENSE" copy /y "LICENSE" "dist\LICENSE" >nul

echo [3/4] ExifTool dazulegen ...
rem Reihenfolge wie Fotiqueta: Ordner "exiftool" hier, dann installiertes ExifTool (winget), zuletzt der von Fotiqueta daneben
rem Aktualisieren: "winget upgrade OliverBetz.ExifTool" ausfuehren und die EXE neu bauen.
set "ETDIR="
if exist "exiftool\exiftool.exe" if exist "exiftool\exiftool_files\" set "ETDIR=%CD%\exiftool\"
if not defined ETDIR for /f "delims=" %%i in ('where exiftool 2^>nul') do if not defined ETDIR if exist "%%~dpiexiftool_files\" set "ETDIR=%%~dpi"
if not defined ETDIR if exist "%LOCALAPPDATA%\Programs\ExifTool\exiftool_files\" set "ETDIR=%LOCALAPPDATA%\Programs\ExifTool\"
if not defined ETDIR if exist "..\Fotiqueta\dist\exiftool\exiftool.exe" if exist "..\Fotiqueta\dist\exiftool\exiftool_files\" set "ETDIR=%CD%\..\Fotiqueta\dist\exiftool\"
if not defined ETDIR (echo HINWEIS: Kein ExifTool gefunden - das Programm fragt dann danach. & goto verknuepfen)
rem robocopy: Rueckgabewert 0-7 = in Ordnung, ab 8 = Fehler
robocopy "%ETDIR%exiftool_files" "dist\exiftool\exiftool_files" /MIR /R:2 /W:1 /NJH /NJS /NFL /NDL /NP >nul
if errorlevel 8 (echo FEHLER beim Kopieren von exiftool_files. & goto ende)
copy /y "%ETDIR%exiftool.exe" "dist\exiftool\exiftool.exe" >nul
if errorlevel 1 (echo FEHLER beim Kopieren von exiftool.exe. & goto ende)
set "ETVER="
for /f "delims=" %%v in ('dist\exiftool\exiftool.exe -ver 2^>nul') do set "ETVER=%%v"
if not defined ETVER (echo FEHLER: Das kopierte ExifTool startet nicht. & goto ende)
echo     ExifTool %ETVER% nach dist\exiftool kopiert.

:verknuepfen
echo [4/4] Verknuepfungen auf dem Desktop und im Startmenue anlegen ...
start "" /wait "%CD%\dist\Fotiqueta-Albums.exe" --verknuepfungen
if errorlevel 1 (echo HINWEIS: Nicht alle Verknuepfungen liessen sich anlegen. Die EXE selbst ist fertig.) else (echo     Angelegt: "Fotiqueta Albums" auf dem Desktop und im Startmenue.)

echo.
echo ERFOLG: %CD%\dist\Fotiqueta-Albums.exe
echo Den Ordner "dist" bitte nicht verschieben, sonst finden die Verknuepfungen das Programm nicht mehr.
choice /c SN /t 60 /d N /m "S = jetzt starten, N = beenden (nach 60 s automatisch)"
if errorlevel 2 goto fertig
start "" "%CD%\dist\Fotiqueta-Albums.exe"
:fertig
endlocal
exit /b 0

:ende
echo.
pause
endlocal
exit /b 1
