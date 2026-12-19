@echo off
REM Double-click to resize. Edit the values below, or run resize_images.py directly for more options.
set INPUT=%~dp0input
set OUTPUT=%~dp0output
set WIDTH=800
set HEIGHT=800
if not exist "%INPUT%" mkdir "%INPUT%"
python "%~dp0resize_images.py" "%INPUT%" "%OUTPUT%" --width %WIDTH% --height %HEIGHT%
pause
