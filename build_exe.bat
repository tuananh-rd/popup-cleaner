@echo off
chcp 65001 >nul
REM Đóng gói thành ứng dụng Windows (cần Python 3.10 trở lên). Kết quả: dist\DonPopup\DonPopup.exe
python -m venv .venv
call .venv\Scripts\activate
pip install -q -r requirements.txt pyinstaller
pyinstaller --noconfirm --windowed --name DonPopup --icon assets\icon.ico launcher.py
echo Hoàn tất. Chạy dist\DonPopup\DonPopup.exe
pause
