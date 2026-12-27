@echo off
cd /d "%~dp0"
fc /b requirements.txt .venv\instalado.txt >nul 2>&1 && goto abrir
echo Preparando o ambiente. Isso leva alguns minutos...
if not exist .venv\Scripts\python.exe python -m venv .venv || goto erro
.venv\Scripts\python -m pip install -q -r requirements.txt || goto erro
copy /y requirements.txt .venv\instalado.txt >nul
:abrir
.venv\Scripts\python -m streamlit run app.py --server.address localhost
goto :eof
:erro
echo.
echo Nao foi possivel preparar o Python. Confira se ele esta instalado e se ha internet.
pause
