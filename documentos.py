"""Extrae el texto de un PDF (pypdf) o DOCX (python-docx)."""
import io

from docx import Document
from pypdf import PdfReader


class DocumentoIlegible(Exception):
    pass


def extraer_texto(nombre_archivo, contenido):
    extension = nombre_archivo.lower().rsplit(".", 1)[-1]
    try:
        if extension == "pdf":
            texto = "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(contenido)).pages)
        elif extension == "docx":
            doc = Document(io.BytesIO(contenido))
            lineas = [p.text for p in doc.paragraphs]
            lineas += [c.text for t in doc.tables for f in t.rows for c in f.cells]
            texto = "\n".join(lineas)
        else:
            raise DocumentoIlegible(f"{nombre_archivo}: formato no soportado (solo PDF o DOCX).")
    except DocumentoIlegible:
        raise
    except Exception as e:  # las librerías lanzan muchos tipos distintos ante archivos dañados
        raise DocumentoIlegible(f"{nombre_archivo}: el archivo está dañado o no se puede abrir.") from e
    if len(texto.strip()) < 30:
        raise DocumentoIlegible(f"{nombre_archivo}: no tiene texto legible (¿es un escaneo?).")
    return texto.strip()
