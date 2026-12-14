@echo off
chcp 65001 >nul
where python >nul 2>nul || (echo Hay cai Python 3.10+ tu python.org (tick "Add to PATH") roi chay lai. & pause & exit /b 1)
if not exist .venv (python -m venv .venv)
call .venv\Scripts\activate
pip install -q -r requirements.txt
python -m app %*
