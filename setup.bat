@echo off
REM Setup script for UDAN MRO Control Tower (Windows)

echo ============================================================
echo UDAN MRO Control Tower - Setup
echo ============================================================
echo.

REM Check Python version
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.11 or higher from python.org
    pause
    exit /b 1
)

echo [1/5] Creating virtual environment...
python -m venv venv
if errorlevel 1 (
    echo ERROR: Failed to create virtual environment
    pause
    exit /b 1
)

echo [2/5] Activating virtual environment...
call venv\Scripts\activate.bat

echo [3/5] Upgrading pip...
python -m pip install --upgrade pip --quiet

echo [4/5] Installing dependencies...
echo This may take a few minutes...
pip install -r requirements.txt --quiet
if errorlevel 1 (
    echo ERROR: Failed to install dependencies
    pause
    exit /b 1
)

echo [5/5] Validating installation...
python validate_setup.py
if errorlevel 1 (
    echo.
    echo WARNING: Some validation checks failed
    echo Please review the output above
    pause
    exit /b 1
)

echo.
echo ============================================================
echo Setup Complete!
echo ============================================================
echo.
echo Virtual environment is activated.
echo.
echo Next steps:
echo   1. Run tests:           pytest tests/ -v
echo   2. Test ingestion:      python scripts\test_flight_ingestion.py
echo   3. Deploy to AWS:       cd src\infrastructure ^&^& cdk deploy
echo.
echo To activate the virtual environment later, run:
echo   venv\Scripts\activate.bat
echo.
pause
