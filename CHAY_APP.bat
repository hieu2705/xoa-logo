@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PY=py
where py >nul 2>nul || set PY=python
%PY% --version >nul 2>nul || (echo May chua co Python. Tai tai python.org, nho tick "Add python.exe to PATH". & pause & exit /b)
%PY% -c "import cv2, numpy, PIL" >nul 2>nul || %PY% -m pip install opencv-python numpy pillow
%PY% app.py || pause
