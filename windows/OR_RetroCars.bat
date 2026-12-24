@echo off
rem OR_RetroCars.bat: doble clic. Pide tu ISO de PS2 (Cancelar: solo poner al dia un disco de RetroCars), el disc.gdi de un
rem disco tuyo de RetroCars (para el taxi) y una carpeta, y hace alli el GD-ROM de Outrun RetroCars (disc.gdi).
rem Tambien: OR_RetroCars.bat --iso tu.iso --taxi disc.gdi carpeta, o OR_RetroCars.bat disc.gdi carpeta [--iso tu.iso]
setlocal
title Outrun RetroCars para Dreamcast
"%~dp0programa\python\python.exe" "%~dp0programa\outrun_taxi.py" %*
echo.
pause
