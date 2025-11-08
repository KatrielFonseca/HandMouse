@echo off
REM Build do instalador HandMouse via Inno Setup (ISCC.exe)
REM Requisitos: Inno Setup 6 instalado (https://jrsoftware.org/isinfo.php)
REM Ajuste o caminho do ISCC.exe se estiver diferente

set "ISCC=C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=C:\Program Files\Inno Setup 6\ISCC.exe"

if not exist "%ISCC%" (
  echo Nao encontrei o Inno Setup (ISCC.exe). Instale em: https://jrsoftware.org/isinfo.php
  pause
  exit /b 1
)

REM Verifica se o executavel existe
if not exist "dist\HandMouse.exe" (
  echo Nao encontrei dist\HandMouse.exe. Gere primeiro com PyInstaller.
  echo Exemplo:
  echo pyinstaller --onefile --noconsole --icon="pinch_right_minimal.ico" --collect-all cv2 --collect-all pyautogui --add-data="C:\CAMINHO\mediapipe\modules;mediapipe\modules" hand_mouse.py
  pause
  exit /b 1
)

REM Compila o instalador
"%ISCC%" HandMouse.iss
echo.
echo Instalador gerado (HandMouse-Setup.exe) na pasta atual.
pause
