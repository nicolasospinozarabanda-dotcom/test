"""Lee los correos de aplicantes (Gmail por IMAP o, sin credenciales, datos_demo/*.eml)
y clasifica sus adjuntos."""
import email
import hashlib
import imaplib
import os
import re
import unicodedata
from email import policy
from pathlib import Path

import documentos

CARPETA_DEMO = Path(__file__).parent / "datos_demo"
PATRON_ASUNTO = re.compile(r"^\s*documentos\s+aplicante\s*[-–—]\s*(\S.*?)\s*$", re.IGNORECASE)
CABECERAS = "(BODY.PEEK[HEADER.FIELDS (MESSAGE-ID SUBJECT DATE FROM)])"

NOMBRES_TIPO = {"hoja_de_vida": "hoja de vida", "prueba_tecnica": "prueba técnica",
                "prueba_psicotecnica": "prueba psicotécnica"}
# Para clasificar por contenido cuando el nombre del archivo no dice nada (texto sin tildes).
PISTAS = {
    "hoja_de_vida": ("hoja de vida", "curriculum", "experiencia laboral", "formacion academica",
                     "perfil profesional"),
    "prueba_tecnica": ("prueba tecnica", "reporte tecnico", "evaluacion tecnica", "ejercicio practico"),
    "prueba_psicotecnica": ("psicotecnic", "psicometric", "personalidad", "test psicologico"),
}


def modo_simulado():
    return not (os.getenv("GMAIL_USER", "").strip() and os.getenv("GMAIL_APP_PASSWORD", "").strip())


def leer_correos(ya_procesados):
    """Devuelve (correos nuevos, cantidad omitida por ya procesada).

    Cada correo es {correo_id, nombre, archivos: [(nombre_archivo, bytes)]}.
    """
    if modo_simulado():
        return _leer_demo(ya_procesados)
    return _leer_gmail(ya_procesados)


def _leer_demo(ya_procesados):
    nuevos, omitidos = [], 0
    for ruta in sorted(CARPETA_DEMO.glob("*.eml")):
        crudo = ruta.read_bytes()
        identificado = _identificar(crudo)
        if not identificado:
            continue
        correo_id, nombre = identificado
        if correo_id in ya_procesados:
            omitidos += 1
        else:
            nuevos.append({"correo_id": correo_id, "nombre": nombre, "archivos": _adjuntos(crudo)})
    return nuevos, omitidos


def _leer_gmail(ya_procesados):
    usuario = os.environ["GMAIL_USER"].strip()
    clave = "".join(os.environ["GMAIL_APP_PASSWORD"].split())  # Google la muestra con espacios
    try:
        with imaplib.IMAP4_SSL("imap.gmail.com", timeout=30) as imap:
            imap.login(usuario, clave)
            imap.select("INBOX", readonly=True)  # no marca los correos como leídos
            # Búsqueda amplia en el servidor; el formato exacto se valida con PATRON_ASUNTO.
            _, datos = imap.search(None, 'SUBJECT "documentos" SUBJECT "aplicante"')
            nuevos, omitidos = [], 0
            for numero in datos[0].split():
                # Primero solo las cabeceras: no se descarga lo que ya se procesó.
                identificado = _identificar(_descargar(imap, numero, CABECERAS))
                if not identificado:
                    continue
                correo_id, nombre = identificado
                if correo_id in ya_procesados:
                    omitidos += 1
                    continue
                completo = _descargar(imap, numero, "(BODY.PEEK[])")
                nuevos.append({"correo_id": correo_id, "nombre": nombre, "archivos": _adjuntos(completo)})
            return nuevos, omitidos
    except (imaplib.IMAP4.error, OSError, UnicodeError) as e:
        raise RuntimeError(f"No se pudo leer Gmail ({e}). Revisa GMAIL_USER y GMAIL_APP_PASSWORD.") from e


def _descargar(imap, numero, que):
    estado, partes = imap.fetch(numero, que)
    if estado != "OK" or not isinstance(partes[0], tuple):
        raise RuntimeError("Gmail no devolvió el contenido de un correo. Vuelve a sincronizar.")
    return partes[0][1]


def _identificar(crudo):
    """(id del mensaje, nombre del aplicante), o None si el asunto no es el esperado."""
    mensaje = email.message_from_bytes(crudo, policy=policy.default)
    # Un asunto largo llega partido en varias líneas.
    asunto = " ".join(str(mensaje.get("Subject", "")).split())
    coincidencia = PATRON_ASUNTO.match(asunto)
    if not coincidencia:
        return None
    correo_id = str(mensaje.get("Message-ID") or "").strip()
    if not correo_id:
        huella = f"{asunto}|{mensaje.get('Date')}|{mensaje.get('From')}"
        correo_id = hashlib.sha256(huella.encode()).hexdigest()
    return correo_id, coincidencia.group(1)


def _adjuntos(crudo):
    mensaje = email.message_from_bytes(crudo, policy=policy.default)
    archivos = []
    for parte in mensaje.walk():
        nombre = parte.get_filename() or ""
        if nombre.lower().endswith((".pdf", ".docx")):
            archivos.append((nombre, parte.get_payload(decode=True) or b""))
    return archivos


def _normalizar(texto):
    sin_tildes = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return " ".join(sin_tildes.lower().split())


def tipo_por_nombre(nombre_archivo):
    palabras = re.split(r"[^a-z]+", _normalizar(nombre_archivo))
    if any(p.startswith("psico") for p in palabras):  # antes que "tecnic": psicotecnica
        return "prueba_psicotecnica"
    if any(p.startswith("tecnic") for p in palabras):
        return "prueba_tecnica"
    if any(p in ("hoja", "hv", "cv", "curriculum", "curriculo") for p in palabras):
        return "hoja_de_vida"
    return None


def tipo_por_contenido(texto, disponibles):
    """El tipo disponible con más pistas; None si no hay pistas o hay empate."""
    limpio = _normalizar(texto)
    puntos = sorted(((sum(limpio.count(p) for p in PISTAS[t]), t) for t in disponibles), reverse=True)
    if not puntos or puntos[0][0] == 0 or (len(puntos) > 1 and puntos[0][0] == puntos[1][0]):
        return None
    return puntos[0][1]


def clasificar(archivos):
    """Devuelve (textos por tipo, origen de cada archivo, motivo de revisión o None)."""
    textos, origen, sin_tipo, problemas = {}, [], [], []

    def asignar(tipo, nombre, texto, metodo):
        textos[tipo] = texto
        origen.append({"archivo": nombre, "tipo": tipo, "clasificado_por": metodo, "caracteres": len(texto)})

    for nombre, contenido in archivos:
        try:
            texto = documentos.extraer_texto(nombre, contenido)
        except documentos.DocumentoIlegible as e:
            problemas.append(str(e))
            continue
        tipo = tipo_por_nombre(nombre)
        if tipo and tipo not in textos:
            asignar(tipo, nombre, texto, "nombre")
        else:
            sin_tipo.append((nombre, texto))

    # Segunda pasada: por contenido, solo entre los tipos que siguen faltando.
    for nombre, texto in sin_tipo:
        tipo = tipo_por_contenido(texto, [t for t in NOMBRES_TIPO if t not in textos])
        if tipo:
            asignar(tipo, nombre, texto, "contenido")
        else:
            origen.append({"archivo": nombre, "tipo": None, "clasificado_por": None, "caracteres": len(texto)})

    faltan = [NOMBRES_TIPO[t] for t in NOMBRES_TIPO if t not in textos]
    if not faltan:
        return textos, origen, None
    return textos, origen, " ".join([f"Falta: {', '.join(faltan)}.", *problemas])
