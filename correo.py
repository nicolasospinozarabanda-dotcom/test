"""Lee los correos de aplicantes: Gmail por IMAP o, sin credenciales, datos_demo/*.eml."""
import email
import hashlib
import imaplib
import os
import re
import unicodedata
from email import policy
from pathlib import Path

CARPETA_DEMO = Path(__file__).parent / "datos_demo"
PATRON_ASUNTO = re.compile(r"^\s*DOCUMENTOS APLICANTE\s*-\s*(.+?)\s*$", re.IGNORECASE)


def modo_simulado():
    return not (os.getenv("GMAIL_USER") and os.getenv("GMAIL_APP_PASSWORD"))


def leer_aplicantes():
    """Devuelve [{correo_id, nombre, adjuntos}] solo de los correos con el asunto esperado."""
    crudos = _leer_demo() if modo_simulado() else _leer_gmail()
    return [a for a in map(_interpretar, crudos) if a]


def _leer_demo():
    return [ruta.read_bytes() for ruta in sorted(CARPETA_DEMO.glob("*.eml"))]


def _leer_gmail():
    try:
        with imaplib.IMAP4_SSL("imap.gmail.com", timeout=30) as imap:
            imap.login(os.environ["GMAIL_USER"], os.environ["GMAIL_APP_PASSWORD"])
            imap.select("INBOX", readonly=True)  # no marca los correos como leídos
            _, datos = imap.search(None, 'SUBJECT "DOCUMENTOS APLICANTE"')
            mensajes = []
            for numero in datos[0].split():
                _, partes = imap.fetch(numero, "(BODY.PEEK[])")
                mensajes.append(partes[0][1])
            return mensajes
    except (imaplib.IMAP4.error, OSError) as e:
        raise RuntimeError(f"No se pudo leer Gmail: {e}") from e


def _interpretar(crudo):
    mensaje = email.message_from_bytes(crudo, policy=policy.default)
    coincidencia = PATRON_ASUNTO.match(str(mensaje.get("Subject", "")))
    if not coincidencia:
        return None
    adjuntos = {}
    for parte in mensaje.iter_attachments():
        nombre_archivo = parte.get_filename() or ""
        tipo = _tipo_documento(nombre_archivo)
        if tipo:
            adjuntos[tipo] = (nombre_archivo, parte.get_payload(decode=True) or b"")
    return {
        "correo_id": str(mensaje.get("Message-ID") or hashlib.sha256(crudo).hexdigest()),
        "nombre": coincidencia.group(1),
        "adjuntos": adjuntos,
    }


def _tipo_documento(nombre_archivo):
    """Identifica el documento por el nombre del archivo."""
    sin_tildes = unicodedata.normalize("NFKD", nombre_archivo).encode("ascii", "ignore").decode()
    palabras = re.split(r"[^a-z]+", sin_tildes.lower())
    if any(p.startswith("psico") for p in palabras):  # antes que "tecnic": psicotecnica
        return "prueba_psicotecnica"
    if any(p.startswith("tecnic") for p in palabras):
        return "prueba_tecnica"
    if any(p in ("hoja", "hv", "cv", "curriculum") for p in palabras):
        return "hoja_de_vida"
    return None
