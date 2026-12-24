@echo off
rem OR_RetroCars.bat: doble clic. Pide tu ISO de PS2 (Cancelar: solo poner al dia un disco de RetroCars), tu disco de
rem Crazy Taxi (o un disco tuyo de RetroCars, para el taxi) y una carpeta, y hace alli el GD-ROM de Outrun RetroCars (disc.gdi).
rem Tambien: OR_RetroCars.bat --iso tu.iso --taxi crazytaxi.gdi carpeta, o OR_RetroCars.bat disc.gdi carpeta [--iso tu.iso]
setlocal
title Outrun RetroCars para Dreamcast
"%~dp0programa\python\python.exe" "%~dp0programa\outrun_taxi.py" %*
echo.
pause
