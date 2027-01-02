@echo off
rem Installs the "erp" command on Windows. Double-click or run: install.bat
setlocal
set "APP_DIR=%~dp0"
set "APP_DIR=%APP_DIR:~0,-1%"
set "BIN_DIR=%USERPROFILE%\.local\bin"
set "VENV_PY=%APP_DIR%\.venv\Scripts\python.exe"

set "PYTHON=py -3"
%PYTHON% --version >nul 2>&1 || set "PYTHON=python"
%PYTHON% --version >nul 2>&1 || goto :nopython

echo [1/3] Creating virtual environment...
%PYTHON% -m venv "%APP_DIR%\.venv" || goto :failed

echo [2/3] Installing packages...
"%VENV_PY%" -m pip install --quiet typer rich readchar pyfiglet requests beautifulsoup4 || goto :failed
for %%R in (requirements.txt requirment.txt) do if exist "%APP_DIR%\%%R" "%VENV_PY%" -m pip install --quiet -r "%APP_DIR%\%%R" || goto :failed

"%VENV_PY%" "%APP_DIR%\configure.py" || goto :failed


echo [3/3] Creating the 'erp' command...
if not exist "%BIN_DIR%" mkdir "%BIN_DIR%"
> "%BIN_DIR%\erp.cmd" echo @echo off
>> "%BIN_DIR%\erp.cmd" echo cd /d "%APP_DIR%"
>> "%BIN_DIR%\erp.cmd" echo "%VENV_PY%" run.py %%*

powershell -NoProfile -Command "$b = Join-Path $env:USERPROFILE '.local\bin'; $p = [string][Environment]::GetEnvironmentVariable('Path','User'); if (($p -split ';') -notcontains $b) { [Environment]::SetEnvironmentVariable('Path', ($p.TrimEnd(';') + ';' + $b).TrimStart(';'), 'User') }" || goto :failed

echo Done. Open a NEW Command Prompt and type: erp
pause
exit /b 0

:nopython
echo Python 3 is not installed. Get it from python.org, then run this again.
pause
exit /b 1

:failed
echo Installation failed. Check the message above.
pause
exit /b 1