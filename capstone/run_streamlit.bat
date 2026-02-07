@echo off
REM Run Second Brain Streamlit app from Anaconda CMD.
REM Usage: run_streamlit.bat   (from capstone folder)
cd /d "%~dp0"
call conda activate base
streamlit run app.py
pause
