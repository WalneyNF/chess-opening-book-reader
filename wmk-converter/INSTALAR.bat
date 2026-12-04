@echo off
cd /d "%~dp0"
py -3 -m venv .venv
if errorlevel 1 goto erro
.venv\Scripts\python.exe -m pip install python-chess==1.999
if errorlevel 1 goto erro
echo Instalacao concluida. Execute INICIAR.bat.
pause
exit /b 0
:erro
echo Falha na instalacao. Verifique Python e conexao.
pause
exit /b 1
