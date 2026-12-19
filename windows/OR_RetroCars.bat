@echo off
rem OR_RetroCars.bat: doble clic. Pide el disc.gdi de tu OutRun de Dreamcast con el taxi, tu ISO de PS2 para los
rem datos nuevos (campeonatos, INFARTO, OUTRUN2SP...) y una carpeta, y hace alli el GD-ROM nuevo de Outrun RetroCars (disc.gdi).
rem Tambien: arrastra el disc.gdi encima de este fichero, o OR_RetroCars.bat disc.gdi carpeta [--iso tu.iso]
setlocal
title Outrun RetroCars para Dreamcast
"%~dp0programa\python\python.exe" "%~dp0programa\outrun_taxi.py" %*
echo.
pause
