"""Único punto de acceso a los datos (hoy en memoria).

Para migrar a Postgres se reescribe solo este archivo, manteniendo las funciones.
Todas devuelven copias: modificar el resultado no cambia lo guardado.
"""
import copy
import itertools
import threading

_vacantes = {}
_aplicantes = {}
_ids = itertools.count(1)
_candado = threading.Lock()


def crear_vacante(titulo, descripcion, cupos, umbral, rubrica):
    with _candado:
        vacante = {"id": next(_ids), "titulo": titulo, "descripcion": descripcion,
                   "cupos": cupos, "umbral": umbral, "rubrica": copy.deepcopy(rubrica)}
        _vacantes[vacante["id"]] = vacante
        return copy.deepcopy(vacante)


def obtener_vacante_activa():
    """La activa es la última creada. Devuelve None si no hay ninguna."""
    with _candado:
        return copy.deepcopy(_vacantes[max(_vacantes)]) if _vacantes else None


def guardar_aplicante(vacante_id, clave, nombre, documentos):
    """Crea el aplicante. Si esa clave ya estaba en la vacante, devuelve el existente."""
    with _candado:
        for a in _aplicantes.values():
            if a["vacante_id"] == vacante_id and a["clave"] == clave:
                return copy.deepcopy(a)
        aplicante = {
            "id": next(_ids),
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
        _aplicantes[aplicante["id"]] = aplicante
        return copy.deepcopy(aplicante)


def actualizar_puntaje(aplicante_id, estado, puntaje=None, criterios=None, motivo=None):
    with _candado:
        _aplicantes[aplicante_id].update(
            estado=estado, puntaje=puntaje, criterios=copy.deepcopy(criterios), motivo=motivo
        )


def listar_ranking(vacante_id):
    """Primero los que tienen puntaje (de mayor a menor), al final los que no."""
    with _candado:
        propios = [a for a in _aplicantes.values() if a["vacante_id"] == vacante_id]
        propios.sort(key=lambda a: (a["puntaje"] is None, -(a["puntaje"] or 0), a["nombre"]))
        return copy.deepcopy(propios)


def seleccionar(vacante_id, aplicante_ids):
    """Reemplaza la selección de la vacante. Lanza ValueError si no es válida."""
    with _candado:
        elegidos = set(aplicante_ids)
        cupos = _vacantes[vacante_id]["cupos"]
        if len(elegidos) > cupos:
            raise ValueError(f"Solo hay {cupos} cupo(s) y se enviaron {len(elegidos)}.")
        for aplicante_id in elegidos:
            a = _aplicantes.get(aplicante_id)
            if not a or a["vacante_id"] != vacante_id or a["estado"] != "evaluado":
                raise ValueError("Solo se puede seleccionar a aplicantes evaluados y no descartados.")
        for a in _aplicantes.values():
            if a["vacante_id"] == vacante_id:
                a["seleccionado"] = a["id"] in elegidos
