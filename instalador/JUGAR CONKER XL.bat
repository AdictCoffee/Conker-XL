@echo off
rem Conker XL - abre el juego con prioridad alta (224 jugadores exigen mucha CPU).
if not exist "%~dp0Juego\ConkerRecomp.exe" (
  echo Todavia no esta instalado: abre primero INSTALAR.bat
  pause
  exit /b 1
)
cd /d "%~dp0Juego"
start "Conker XL" /high "%~dp0Juego\ConkerRecomp.exe"
