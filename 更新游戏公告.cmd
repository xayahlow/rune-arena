@echo off
chcp 65001 >nul
where py >nul 2>nul
if errorlevel 1 goto bundled
py -3 -X utf8 "%~dp0update_official.py" %*
goto done
:bundled
set "RUNE_PYTHON=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
if not exist "%RUNE_PYTHON%" goto system
"%RUNE_PYTHON%" -X utf8 "%~dp0update_official.py" %*
goto done
:system
python -X utf8 "%~dp0update_official.py" %*
:done
set "RUNE_EXIT_CODE=%errorlevel%"
echo.
if not defined RUNE_NO_PAUSE pause
exit /b %RUNE_EXIT_CODE%
