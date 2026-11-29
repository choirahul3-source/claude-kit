@echo off
rem claude-kit save: commit all changes and push to GitHub
cd /d "%~dp0"
git add -A
git commit -m "update skills %DATE% %TIME%"
git push
pause