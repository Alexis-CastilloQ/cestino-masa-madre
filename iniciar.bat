@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
title Cestino Masa Madre - Prototipo

set PY=python
where python >nul 2>nul
if errorlevel 1 (
  where py >nul 2>nul
  if not errorlevel 1 set PY=py -3
)
%PY% --version >nul 2>nul
if errorlevel 1 (
  echo.
  echo No se encontro Python. Instalalo desde https://www.python.org/downloads/
  echo y marca la casilla "Add Python to PATH" durante la instalacion.
  echo Luego vuelve a abrir este archivo.
  echo.
  pause
  exit /b 1
)

if not exist "venv\Scripts\python.exe" (
  echo [1/4] Creando entorno virtual...
  %PY% -m venv venv
  if errorlevel 1 goto :error
)

call "venv\Scripts\activate.bat"

if not exist "venv\.instalado" (
  echo [2/4] Instalando dependencias ^(solo la primera vez, requiere internet^)...
  python -m pip install --quiet --upgrade pip
  pip install --quiet -r requirements.txt
  if errorlevel 1 goto :error
  echo ok > "venv\.instalado"
)

echo [3/4] Preparando la base de datos ^(PostgreSQL si esta instalado; si no, SQLite^)...
python preparar_bd.py
if errorlevel 1 goto :error
call ".dbenv.bat"
if "%DJANGO_DB%"=="sqlite" (set "DB_USADA=SQLite - db.sqlite3") else (set "DB_USADA=PostgreSQL - puerto %DB_PORT%")
python manage.py migrate --noinput
if errorlevel 1 goto :error
python manage.py seed_datos
if errorlevel 1 goto :error

echo [4/4] Iniciando el sitio en http://127.0.0.1:8000/
echo.
echo   Base de datos en uso: %DB_USADA%
echo   Sitio:  http://127.0.0.1:8000/
echo   Panel:  http://127.0.0.1:8000/panel/   usuario: admin   clave: cestino2025
echo.
echo   Para detener el servidor presiona Ctrl + C en esta ventana.
echo.
start "" "http://127.0.0.1:8000/"
python manage.py runserver 127.0.0.1:8000
goto :eof

:error
echo.
echo Ocurrio un error. Revisa el mensaje de arriba o la guia de instalacion (GUIA_PROFESOR.pdf).
pause
exit /b 1
