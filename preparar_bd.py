"""Prepara la base de datos para el inicio rápido (iniciar.bat / iniciar.sh).

1. Si hay un servidor PostgreSQL local, lo encuentra (puertos 5432-5435), crea el usuario
   y la base 'cestino' si hacen falta (pide la contraseña del usuario 'postgres' una vez)
   y deja configurado DB_PORT.
2. Si no hay PostgreSQL, deja configurado el modo SQLite (archivo local).

Escribe .dbenv.bat y .dbenv.sh con las variables de entorno que usan los scripts.
Variables opcionales: DB_PORT (fuerza un puerto), CESTINO_PG_PASSWORD (clave de 'postgres',
para uso sin interacción).
"""
import getpass
import os
import socket
import sys
from pathlib import Path

import psycopg

AQUI = Path(__file__).resolve().parent
USUARIO, CLAVE, BASE = "cestino", "cestino", "cestino"
HOST = "127.0.0.1"


def escuchando(puerto):
    try:
        with socket.create_connection((HOST, puerto), timeout=1.5):
            return True
    except OSError:
        return False


def conecta(puerto, usuario, clave, base):
    try:
        with psycopg.connect(host=HOST, port=puerto, user=usuario, password=clave,
                             dbname=base, connect_timeout=4):
            return True
    except psycopg.OperationalError:
        return False


def crear_usuario_y_base(puerto, clave_admin):
    with psycopg.connect(host=HOST, port=puerto, user="postgres", password=clave_admin,
                         dbname="postgres", connect_timeout=4, autocommit=True) as con:
        existe = con.execute("SELECT 1 FROM pg_roles WHERE rolname=%s", (USUARIO,)).fetchone()
        if existe:
            con.execute(f"ALTER ROLE {USUARIO} WITH LOGIN PASSWORD '{CLAVE}' CREATEDB")
        else:
            con.execute(f"CREATE ROLE {USUARIO} WITH LOGIN PASSWORD '{CLAVE}' CREATEDB")
        existe = con.execute("SELECT 1 FROM pg_database WHERE datname=%s", (BASE,)).fetchone()
        if not existe:
            con.execute(f"CREATE DATABASE {BASE} OWNER {USUARIO}")


def escribir(modo, puerto=None):
    bat = ["@echo off"]
    sh = []
    if modo == "postgres":
        bat += ["set DJANGO_DB=", f"set DB_PORT={puerto}"]
        sh += ["unset DJANGO_DB", f"export DB_PORT={puerto}"]
    else:
        bat += ["set DJANGO_DB=sqlite"]
        sh += ["export DJANGO_DB=sqlite"]
    (AQUI / ".dbenv.bat").write_text("\r\n".join(bat) + "\r\n", encoding="ascii")
    (AQUI / ".dbenv.sh").write_text("\n".join(sh) + "\n", encoding="ascii")


def usar_sqlite(motivo):
    print()
    print(f"  {motivo}")
    print("  Se usará SQLite (modo rápido, archivo db.sqlite3).")
    print("  Para usar PostgreSQL, instálalo (https://www.postgresql.org/download/) y vuelve a abrir este inicio.")
    escribir("sqlite")
    sys.exit(0)


def main():
    forzado = os.environ.get("DB_PORT")
    puertos = [int(forzado)] if forzado else [5432, 5433, 5434, 5435]

    print("  Buscando PostgreSQL en este equipo...")
    for p in puertos:
        if escuchando(p) and conecta(p, USUARIO, CLAVE, BASE):
            print(f"  PostgreSQL encontrado en el puerto {p}; la base '{BASE}' ya está lista.")
            escribir("postgres", p)
            return

    activos = [p for p in puertos if escuchando(p)]
    if not activos:
        usar_sqlite("No se encontró un servidor PostgreSQL en funcionamiento.")

    puerto = activos[0]
    print(f"  PostgreSQL encontrado en el puerto {puerto}. Falta crear el usuario y la base '{BASE}'.")
    clave_admin = os.environ.get("CESTINO_PG_PASSWORD")
    intentos = 1 if clave_admin else 3
    for i in range(intentos):
        if clave_admin is None or i > 0:
            try:
                clave_admin = getpass.getpass(
                    "  Contraseña del usuario 'postgres' (la que elegiste al instalar; Enter para omitir): ")
            except (EOFError, KeyboardInterrupt):
                clave_admin = ""
        if not clave_admin:
            usar_sqlite("No se ingresó la contraseña de 'postgres'.")
        try:
            crear_usuario_y_base(puerto, clave_admin)
            if conecta(puerto, USUARIO, CLAVE, BASE):
                print(f"  Listo: usuario y base '{BASE}' creados en PostgreSQL (puerto {puerto}).")
                escribir("postgres", puerto)
                return
        except psycopg.Error as e:
            print(f"  No se pudo configurar PostgreSQL: {str(e).splitlines()[0]}")
    usar_sqlite("No se pudo configurar PostgreSQL con la contraseña indicada.")


if __name__ == "__main__":
    main()
