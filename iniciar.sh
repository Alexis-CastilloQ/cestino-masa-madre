#!/usr/bin/env bash
# Inicia el prototipo: usa PostgreSQL si está instalado y, si no, SQLite; en macOS / Linux.
set -e
cd "$(dirname "$0")"
command -v python3 >/dev/null || { echo "Falta Python 3 (https://www.python.org/downloads/)"; exit 1; }
[ -d venv ] || python3 -m venv venv
. venv/bin/activate
[ -f venv/.instalado ] || { pip install --quiet --upgrade pip; pip install --quiet -r requirements.txt; touch venv/.instalado; }
python preparar_bd.py
. ./.dbenv.sh
python manage.py migrate --noinput
python manage.py seed_datos
echo
echo "Base de datos: ${DJANGO_DB:-PostgreSQL (puerto $DB_PORT)}"
echo "Sitio:  http://127.0.0.1:8000/"
echo "Panel:  http://127.0.0.1:8000/panel/   usuario: admin   clave: cestino2025"
python manage.py runserver 127.0.0.1:8000
