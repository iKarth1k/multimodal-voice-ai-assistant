@echo off
REM ============================================
REM  Voice AI Assistant — Environment Setup
REM  Run this ONCE to create venv + install deps
REM ============================================

echo [1/5] Creating virtual environment...
python -m venv venv

echo [2/5] Activating virtual environment...
call venv\Scripts\activate.bat

echo [3/5] Upgrading pip, setuptools, wheel...
python -m pip install --upgrade pip setuptools wheel

echo [4/5] Installing PyTorch with CUDA support...
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121

echo [5/5] Installing project dependencies...
pip install -r requirements.txt

echo.
echo ============================================
echo  Setup complete! Installed packages:
echo ============================================
pip list
echo.
echo To activate the venv in future sessions run:
echo   call venv\Scripts\activate.bat
pause
