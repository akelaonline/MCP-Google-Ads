@echo off
cd /d "%~dp0"
py -3 -I scripts\community_wizard.py
if errorlevel 1 pause
