@echo off
rem claude-kit update: get latest skills from GitHub, then relink new skills
cd /d "%~dp0"
git pull
call "%~dp0setup.bat"