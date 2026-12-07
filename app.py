"""API: vacante -> rúbrica -> aplicantes -> evaluación en paralelo -> ranking -> selección."""
import logging
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

import demo
import repositorio
import scoring

CONCURRENCIA = 3

log = logging.getLogger("uvicorn.error")
app = FastAPI(title="Selección de candidatos")
_evaluando = threading.Lock()  # evita que dos clics evalúen (y paguen) lo mismo


class NuevaVacante(BaseModel):
    titulo: str = Field(min_length=3, max_length=200)
    descripcion: str = Field(min_length=20, max_length=20000)
    cupos: int = Field(ge=1, le=100)
    umbral: float = Field(default=60, ge=0, le=100)


class Seleccion(BaseModel):
    aplicante_ids: list[int]


@app.get("/")
def portal():
    return FileResponse(Path(__file__).parent / "static" / "index.html")


@app.get("/config")
def config():
    return {"modo_simulado": scoring.modo_simulado()}


@app.post("/vacantes", status_code=201)
def crear_vacante(v: NuevaVacante):
    titulo, descripcion = v.titulo.strip(), v.descripcion.strip()
    try:
        rubrica = scoring.generar_rubrica(titulo, descripcion)
    except scoring.ErrorEvaluacion as e:
        raise HTTPException(502, f"No se creó la vacante. {e}") from e
    return repositorio.crear_vacante(titulo, descripcion, v.cupos, v.umbral, rubrica)


@app.get("/vacantes/activa")
def vacante_activa():
    vacante = repositorio.obtener_vacante_activa()
    if not vacante:
        raise HTTPException(404, "No hay vacante activa. Crea una primero.")
    return vacante


@app.post("/aplicantes/demo")
def cargar_demo():
    vacante = vacante_activa()
    for a in demo.APLICANTES:
        repositorio.guardar_aplicante(vacante["id"], a["clave"], a["nombre"], a["documentos"])
    return {"aplicantes": len(repositorio.listar_ranking(vacante["id"]))}


@app.post("/evaluar")
def evaluar():
    vacante = vacante_activa()
    with _evaluando:
        pendientes = [a for a in repositorio.listar_ranking(vacante["id"]) if a["estado"] == "pendiente"]
        with ThreadPoolExecutor(max_workers=CONCURRENCIA) as hilos:
            list(hilos.map(lambda a: _evaluar_uno(vacante, a), pendientes))
    return {"evaluados_ahora": len(pendientes)}


@app.get("/ranking")
def ranking():
    return [_publico(a) for a in repositorio.listar_ranking(vacante_activa()["id"])]


@app.post("/seleccion")
def seleccion(s: Seleccion):
    try:
        repositorio.seleccionar(vacante_activa()["id"], s.aplicante_ids)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    return ranking()


def _publico(aplicante):
    """Los textos de los documentos no salen al portal."""
    return {k: v for k, v in aplicante.items() if k not in ("documentos", "clave", "vacante_id")}


def _evaluar_uno(vacante, aplicante):
    """Un fallo marca solo a este aplicante; los demás siguen."""
    try:
        puntaje, criterios = scoring.puntuar(vacante, aplicante["documentos"])
    except scoring.ErrorEvaluacion as e:
        repositorio.actualizar_puntaje(aplicante["id"], "error", motivo=str(e))
        return
    except Exception:
        log.exception("Error inesperado evaluando al aplicante %s", aplicante["id"])
        repositorio.actualizar_puntaje(aplicante["id"], "error", motivo="Error inesperado; revisa el log.")
        return
    if puntaje < vacante["umbral"]:
        estado, motivo = "descartado", f"Puntaje bajo el umbral de {vacante['umbral']:g}."
    else:
        estado, motivo = "evaluado", None
    repositorio.actualizar_puntaje(aplicante["id"], estado, puntaje, criterios, motivo)
