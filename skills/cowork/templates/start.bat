@echo off
rem cowork: Windows Terminal - left Claude Code, right Antigravity CLI, bottom command center
cd /d "%~dp0.."
where wt >nul 2>nul || (echo Windows Terminal not found. Open 3 terminals: claude / agy / py .cowork\watch.py & pause & exit /b 1)
wt -d "%CD%" --title Claude cmd /k claude ; split-pane -V -d "%CD%" --title Antigravity cmd /k agy --dangerously-skip-permissions ; move-focus left ; split-pane -H -s 0.35 -d "%CD%" --title cowork py .cowork\watch.py
