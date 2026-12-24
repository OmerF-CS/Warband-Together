@echo off
setlocal
where python >nul 2>&1 || exit /b 1
python -B "%~dp0validate_release.py" %*
exit /b %ERRORLEVEL%
