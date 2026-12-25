@echo off
setlocal
pushd "%~dp0"

if exist ".venv\Scripts\mypy.exe" (
    .venv\Scripts\mypy.exe --ignore-missing-imports src
) else (
    python -m mypy --ignore-missing-imports src
)

set "CHECK_EXIT=%ERRORLEVEL%"
popd
exit /b %CHECK_EXIT%
