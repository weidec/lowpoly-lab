@echo off
setlocal
cd /d "%~dp0"

rem LowPoly Lab launcher - needs Python 3.10+ on PATH (no pip install required).
where python >nul 2>nul
if not errorlevel 1 (
  python -m lowpolylab.server %*
  goto :end
)

where py >nul 2>nul
if not errorlevel 1 (
  py -3 -m lowpolylab.server %*
  goto :end
)

echo.
echo LowPoly Lab needs Python 3.10 or newer.
echo Install it from https://www.python.org/downloads/ and enable "Add python.exe to PATH".
echo Then run start.cmd again. No pip packages are required.
echo.
pause

:end
endlocal
