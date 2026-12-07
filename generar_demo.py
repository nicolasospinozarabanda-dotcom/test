"""Genera en datos_demo/ correos ficticios con adjuntos PDF y DOCX reales."""
import io
from email.message import EmailMessage

from docx import Document

from correo import CARPETA_DEMO

DOCX = ("application", "vnd.openxmlformats-officedocument.wordprocessingml.document")
PDF = ("application", "pdf")


def pdf(lineas):
    """PDF mínimo de una página con texto."""
    def escapar(t):
        return t.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    texto = "BT /F1 11 Tf 14 TL 50 790 Td " + " ".join(f"({escapar(l)}) Tj T*" for l in lineas) + " ET"
    flujo = texto.encode("cp1252")
    objetos = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
        b"/Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>",
        b"<< /Length %d >>\nstream\n%s\nendstream" % (len(flujo), flujo),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
    ]
    salida, posiciones = bytearray(b"%PDF-1.4\n"), []
    for numero, cuerpo in enumerate(objetos, 1):
        posiciones.append(len(salida))
        salida += b"%d 0 obj\n%s\nendobj\n" % (numero, cuerpo)
    inicio = len(salida)
    salida += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objetos) + 1)
    salida += b"".join(b"%010d 00000 n \n" % p for p in posiciones)
    salida += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objetos) + 1, inicio)
    return bytes(salida)


def docx(lineas):
    documento, memoria = Document(), io.BytesIO()
    for linea in lineas:
        documento.add_paragraph(linea)
    documento.save(memoria)
    return memoria.getvalue()


def guardar(archivo, asunto, adjuntos):
    m = EmailMessage()
    m["From"], m["To"] = "aplicante@example.com", "talento@example.com"
    m["Subject"] = asunto
    m["Message-ID"] = f"<{archivo}@demo>"
    m.set_content("Adjunto mis documentos.")
    for nombre, contenido in adjuntos:
        tipo, subtipo = PDF if nombre.endswith(".pdf") else DOCX
        m.add_attachment(contenido, maintype=tipo, subtype=subtipo, filename=nombre)
    (CARPETA_DEMO / f"{archivo}.eml").write_bytes(bytes(m))


def completo(archivo, nombre, hoja, nota_tecnica, nota_psico, detalle_tecnico, detalle_psico):
    guardar(archivo, f"DOCUMENTOS APLICANTE - {nombre}", [
        ("hoja_de_vida.pdf", pdf([f"Hoja de vida de {nombre}", *hoja])),
        ("prueba_tecnica.docx", docx(["Reporte de prueba técnica", detalle_tecnico,
                                      f"Puntaje global: {nota_tecnica}/100"])),
        ("prueba_psicotecnica.pdf", pdf(["Reporte de prueba psicotécnica", detalle_psico,
                                         f"Puntaje global: {nota_psico}/100"])),
    ])


if __name__ == "__main__":
    CARPETA_DEMO.mkdir(exist_ok=True)
    completo("01_ana", "ANA GOMEZ",
             ["Analista de datos con 5 años.", "Python, SQL, Power BI y estadística.",
              "Construyó tableros de ventas. Comunicación y trabajo en equipo."],
             92, 85, "Resolvió las consultas SQL y el análisis en Python.", "Alta comunicación y orden.")
    completo("02_carlos", "CARLOS RUIZ",
             ["Ingeniero industrial, 3 años como analista de datos.", "SQL, Power BI y Excel.",
              "Trabajo en equipo."],
             78, 80, "Buen SQL; Python básico.", "Buen trabajo en equipo.")
    completo("03_laura", "LAURA PEREZ",
             ["Economista con 2 años.", "Estadística, SQL y reportes en Excel."],
             66, 72, "Estadística sólida; SQL intermedio.", "Comunicación adecuada.")
    completo("04_diego", "DIEGO TORRES",
             ["Asesor comercial con 4 años.", "Atención al cliente y ventas telefónicas."],
             35, 60, "No resolvió las consultas SQL.", "Orientación al logro media.")
    guardar("05_marta", "DOCUMENTOS APLICANTE - MARTA DIAZ", [  # falta la psicotécnica
        ("hoja_de_vida.pdf", pdf(["Hoja de vida de MARTA DIAZ", "Analista con SQL y Python."])),
        ("prueba_tecnica.docx", docx(["Reporte de prueba técnica", "Puntaje global: 81/100"])),
    ])
    guardar("06_julian", "DOCUMENTOS APLICANTE - JULIAN ROJAS", [  # hoja de vida dañada
        ("hoja_de_vida.pdf", b"esto no es un PDF"),
        ("prueba_tecnica.docx", docx(["Reporte de prueba técnica", "Puntaje global: 74/100"])),
        ("prueba_psicotecnica.pdf", pdf(["Reporte de prueba psicotécnica", "Puntaje global: 70/100"])),
    ])
    guardar("08_sofia", "DOCUMENTOS APLICANTE - SOFIA LEON", [  # hoja de vida escaneada (sin texto)
        ("hoja_de_vida.pdf", pdf([])),
        ("prueba_tecnica.docx", docx(["Reporte de prueba técnica", "Puntaje global: 70/100"])),
        ("prueba_psicotecnica.pdf", pdf(["Reporte de prueba psicotécnica", "Puntaje global: 75/100"])),
    ])
    guardar("09_pablo", "documentos  aplicante -   PABLO NIETO ", [  # nombres que no dicen nada
        ("archivo1.pdf", pdf(["Perfil profesional", "Experiencia laboral: 3 años con SQL y Python."])),
        ("scan_02.docx", docx(["Reporte de prueba técnica", "Puntaje global: 77/100"])),
        ("adjunto.pdf", pdf(["Informe psicométrico de personalidad", "Puntaje global: 73/100"])),
    ])
    guardar("07_otro", "Consulta sobre la vacante", [])  # asunto distinto: se ignora
    # Archivos sueltos para armar a mano el correo de prueba real.
    muestra = CARPETA_DEMO.parent / "adjuntos_prueba"
    muestra.mkdir(exist_ok=True)
    (muestra / "hoja_de_vida.pdf").write_bytes(pdf(["Hoja de vida de PERSONA DE PRUEBA",
        "Analista de datos con 4 años. Python, SQL, Power BI y estadística."]))
    (muestra / "prueba_tecnica.docx").write_bytes(docx(["Reporte de prueba técnica", "Puntaje global: 83/100"]))
    (muestra / "prueba_psicotecnica.pdf").write_bytes(pdf(["Reporte de prueba psicotécnica", "Puntaje global: 79/100"]))
    print(f"Correos generados en {CARPETA_DEMO}")
