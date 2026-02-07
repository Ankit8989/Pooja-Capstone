@echo off
REM Run Second Brain Streamlit from repo root (Pooja folder).
REM Double-click or run from: (base) C:\Users\Ankit\Downloads\Pooja
cd /d "%~dp0"
call conda activate base
streamlit run capstone/app.py
pause
