@echo off
setlocal
for %%K in (ANTHROPIC_API_KEY AZURE_OPENAI_API_KEY ELEVEN_API_KEY ELEVENLABS_API_KEY GEMINI_API_KEY GOOGLE_API_KEY GROQ_API_KEY OPENAI_API_KEY OPENAI_ADMIN_KEY) do set "%%K="
cd /d "%~dp0" || exit /b 1
set "PYTHON_VERSION=3.12"
set "UV_PACKAGE=astral-sh.uv"
set "WINGET_UV=%LOCALAPPDATA%\Microsoft\WinGet\Links\uv.exe"
set "STANDALONE_UV=%USERPROFILE%\.local\bin\uv.exe"

call :find_uv
if defined UV_BIN goto python
where winget.exe >nul 2>&1
if errorlevel 1 (
    echo Install uv using the manual Windows steps in docs\WEB_SETUP.md, then try again.
    goto failed
)
choice /c YN /n /m "Download and install uv from WinGet? [Y/N] "
if not "%errorlevel%"=="1" goto declined
winget install --id "%UV_PACKAGE%" --exact --source winget --scope user
if errorlevel 1 goto failed
call :find_uv
if not defined UV_BIN (
    echo Close this window and open launch-web.cmd again so Windows can refresh PATH.
    goto failed
)

:python
for %%I in ("%UV_BIN%") do set "PATH=%%~dpI;%PATH%"
"%UV_BIN%" python find --system --offline --no-python-downloads %PYTHON_VERSION% >nul 2>&1
if not errorlevel 1 goto start
choice /c YN /n /m "Download Python %PYTHON_VERSION% with uv? [Y/N] "
if not "%errorlevel%"=="1" goto declined
"%UV_BIN%" python install %PYTHON_VERSION%
if errorlevel 1 goto failed

:start
"%UV_BIN%" run --no-project --offline --no-python-downloads --python %PYTHON_VERSION% -- python start_web.py %*
if errorlevel 1 goto failed
exit /b 0

:find_uv
set "UV_BIN="
for /f "delims=" %%I in ('where uv.exe 2^>nul') do if not defined UV_BIN set "UV_BIN=%%I"
if not defined UV_BIN if exist "%WINGET_UV%" set "UV_BIN=%WINGET_UV%"
if not defined UV_BIN if exist "%STANDALONE_UV%" set "UV_BIN=%STANDALONE_UV%"
exit /b 0

:declined
echo Setup stopped. The download was declined.
:failed
pause
exit /b 1
