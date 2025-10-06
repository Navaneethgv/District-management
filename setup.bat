@echo off
echo Setting up District Dashboard...

REM Create and activate virtual environment
python -m venv .venv
call .venv\Scripts\activate

REM Install Python dependencies
pip install -r requirements.txt

REM Install Node.js dependencies and build CSS
npm install
npm run build-css

REM Initialize the database
python init_db.py

REM Start the application
python run.py
