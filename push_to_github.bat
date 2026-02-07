@echo off
REM Push Pooja-Capstone to GitHub
REM Run from: C:\Users\Ankit\Downloads\Pooja
cd /d "%~dp0"

git init
git add .
git status
git commit -m "first commit"
git branch -M main
git remote remove origin 2>nul
git remote add origin https://github.com/Ankit8989/Pooja-Capstone.git
git push -u origin main

pause
