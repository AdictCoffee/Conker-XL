@echo off
rem Conker XL - instalador: arma el juego con tu ROM y tu Conker's Bad Fur Day: Recompiled v0.1.5 oficial.
cd /d "%~dp0"
powershell -NoProfile -STA -ExecutionPolicy Bypass -File "%~dp0instalar.ps1"
if errorlevel 1 pause
