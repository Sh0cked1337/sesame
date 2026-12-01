@echo off
chcp 65001 >nul
cd /d "%~dp0sesame"
python main.py --terminal
pause
