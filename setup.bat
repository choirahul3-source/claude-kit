@echo off
rem claude-kit setup: link skills and history into %USERPROFILE%\.claude (run once per PC, safe to run again)
setlocal enabledelayedexpansion
set "KIT=%~dp0"
set "KIT=%KIT:~0,-1%"
set "CL=%USERPROFILE%\.claude"
if not exist "%CL%\skills" mkdir "%CL%\skills"
set "STAMP=%DATE:~0,4%%DATE:~5,2%%DATE:~8,2%"
for /d %%D in ("%KIT%\skills\*") do call :link "%CL%\skills\%%~nxD" "%%~fD"
call :link "%CL%\history" "%KIT%\history"
rem context guard: hook + status line (spec_v2 17)
py "%KIT%	ools\ctx.py" install
echo.
echo Done. Skills linked from %KIT%
echo Restart Claude Code. In each project say #install to set up cowork.
pause
exit /b 0

:link
rem %1 = link path, %2 = target
rmdir "%~1" 2>nul
if exist "%~1" (
  echo Existing folder kept as backup: %~1.old_%STAMP%
  move "%~1" "%~1.old_%STAMP%" >nul
)
mklink /J "%~1" "%~2" >nul
if errorlevel 1 (echo FAILED: %~1) else (echo linked: %~nx1)
exit /b 0