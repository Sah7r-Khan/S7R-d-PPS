@echo off
REM Run mock server in a venv
python -m venv .venv
.venv\Scripts\activate.bat
pip install -r mock_server\requirements.txt
set FLASK_APP=mock_server\app.py
flask run
