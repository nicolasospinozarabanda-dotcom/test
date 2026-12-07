"""Único punto de acceso a los datos.

Con DATABASE_URL usa Postgres (Railway); sin ella, un archivo SQLite local. Es el mismo SQL.
Cada registro se guarda como JSON; las columnas aparte son solo las que se usan para buscar.
"""
import json
import os
import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path

_candado = threading.Lock()
_tablas_listas = set()


def _url_postgres():
    return os.getenv("DATABASE_URL", "").strip()


def motor():
    return "postgres" if _url_postgres() else "sqlite"


@contextmanager
def _transaccion():
    """Entrega ejecutar(sql, valores) -> filas. Todo se confirma junto o no se confirma nada."""
    url = _url_postgres()
    ruta = os.getenv("SQLITE_PATH") or str(Path(__file__).parent / "datos.db")
    with _candado:
        if url:
            import psycopg  # solo hace falta con Postgres
            conexion = psycopg.connect(url, connect_timeout=10)
        else:
            conexion = sqlite3.connect(ruta, timeout=10)
        try:
            def ejecutar(sql, valores=()):
                cursor = conexion.execute(sql.replace("?", "%s") if url else sql, valores)
                return cursor.fetchall() if cursor.description else []

            if (url or ruta) not in _tablas_listas:
                _crear_tablas(ejecutar, "SERIAL PRIMARY KEY" if url else "INTEGER PRIMARY KEY AUTOINCREMENT")
            yield ejecutar
            conexion.commit()
            _tablas_listas.add(url or ruta)
        finally:
            conexion.close()  # sin commit, la base descarta los cambios


def _crear_tablas(ejecutar, tipo_id):
    ejecutar(f"CREATE TABLE IF NOT EXISTS vacantes (id {tipo_id}, datos TEXT NOT NULL)")
    ejecutar(f"""CREATE TABLE IF NOT EXISTS aplicantes (
        id {tipo_id}, vacante_id INTEGER NOT NULL REFERENCES vacantes(id),
        clave TEXT NOT NULL, datos TEXT NOT NULL, UNIQUE (vacante_id, clave))""")


def _armar(fila_id, datos):
    return {"id": fila_id, **json.loads(datos)}


def _guardar(ejecutar, aplicante):
    datos = {k: v for k, v in aplicante.items() if k != "id"}
    ejecutar("UPDATE aplicantes SET datos = ? WHERE id = ?", (json.dumps(datos), aplicante["id"]))


def crear_vacante(titulo, descripcion, cupos, umbral, rubrica):
    vacante = {"titulo": titulo, "descripcion": descripcion, "cupos": cupos,
               "umbral": umbral, "rubrica": rubrica}
    with _transaccion() as ejecutar:
        [(nuevo_id,)] = ejecutar("INSERT INTO vacantes (datos) VALUES (?) RETURNING id", (json.dumps(vacante),))
    return {"id": nuevo_id, **vacante}


def obtener_vacante_activa():
    """La activa es la última creada. Devuelve None si no hay ninguna."""
    with _transaccion() as ejecutar:
        filas = ejecutar("SELECT id, datos FROM vacantes ORDER BY id DESC LIMIT 1")
    return _armar(*filas[0]) if filas else None


def guardar_aplicante(vacante_id, clave, nombre, documentos):
    """Crea el aplicante. Si esa clave ya estaba en la vacante, devuelve el existente."""
    nuevo = {
        "vacante_id": vacante_id,
        "clave": clave,
        "nombre": nombre,
        "documentos": dict(documentos),
        "estado": "pendiente",  # pendiente | evaluado | descartado | error | revision_manual
        "puntaje": None,
        "criterios": None,
        "motivo": None,
        "seleccionado": False,
    }
    with _transaccion() as ejecutar:
        ejecutar("INSERT INTO aplicantes (vacante_id, clave, datos) VALUES (?, ?, ?) "
                 "ON CONFLICT (vacante_id, clave) DO NOTHING", (vacante_id, clave, json.dumps(nuevo)))
        [fila] = ejecutar("SELECT id, datos FROM aplicantes WHERE vacante_id = ? AND clave = ?",
                          (vacante_id, clave))
    return _armar(*fila)


def actualizar_puntaje(aplicante_id, estado, puntaje=None, criterios=None, motivo=None):
    with _transaccion() as ejecutar:
        [fila] = ejecutar("SELECT id, datos FROM aplicantes WHERE id = ?", (aplicante_id,))
        aplicante = _armar(*fila)
        aplicante.update(estado=estado, puntaje=puntaje, criterios=criterios, motivo=motivo)
        _guardar(ejecutar, aplicante)


def _de_la_vacante(ejecutar, vacante_id):
    return [_armar(*f) for f in ejecutar("SELECT id, datos FROM aplicantes WHERE vacante_id = ?", (vacante_id,))]


def listar_ranking(vacante_id):
    """Primero los que tienen puntaje (de mayor a menor), al final los que no."""
    with _transaccion() as ejecutar:
        propios = _de_la_vacante(ejecutar, vacante_id)
    propios.sort(key=lambda a: (a["puntaje"] is None, -(a["puntaje"] or 0), a["nombre"]))
    return propios


def seleccionar(vacante_id, aplicante_ids):
    """Reemplaza la selección de la vacante. Lanza ValueError si no es válida."""
    elegidos = set(aplicante_ids)
    with _transaccion() as ejecutar:
        [(datos,)] = ejecutar("SELECT datos FROM vacantes WHERE id = ?", (vacante_id,))
        cupos = json.loads(datos)["cupos"]
        if len(elegidos) > cupos:
            raise ValueError(f"Solo hay {cupos} cupo(s) y se enviaron {len(elegidos)}.")
        propios = _de_la_vacante(ejecutar, vacante_id)
        validos = {a["id"] for a in propios if a["estado"] == "evaluado"}
        if not elegidos <= validos:
            raise ValueError("Solo se puede seleccionar a aplicantes evaluados y no descartados.")
        for a in propios:
            a["seleccionado"] = a["id"] in elegidos
            _guardar(ejecutar, a)
