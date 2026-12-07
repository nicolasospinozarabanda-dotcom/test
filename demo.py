"""Cinco aplicantes ficticios con los textos ya extraídos (pensados para un analista de datos)."""


def _aplicante(clave, nombre, hoja, tecnica, nota_tecnica, psico, nota_psico):
    return {
        "clave": clave,
        "nombre": nombre,
        "documentos": {
            "hoja_de_vida": hoja,
            "prueba_tecnica": f"{tecnica}\nPuntaje global: {nota_tecnica}/100",
            "prueba_psicotecnica": f"{psico}\nPuntaje global: {nota_psico}/100",
        },
    }


APLICANTES = [
    _aplicante(  # excelente
        "demo-1", "Valentina Rojas",
        "Ingeniera de sistemas, especialista en analítica. 6 años como analista de datos. "
        "Python, SQL, Power BI y estadística. Automatizó reportes y redujo el cierre mensual de 5 días a 1. "
        "Lidera la comunicación de resultados y el trabajo en equipo con el área comercial.",
        "Resolvió todas las consultas SQL, limpió datos con Python y construyó un tablero claro en Power BI.", 94,
        "Comunicación alta, trabajo en equipo alto, orientación al detalle alta.", 88),
    _aplicante(  # medio
        "demo-2", "Andrés Molina",
        "Ingeniero industrial. 3 años como analista de operaciones. SQL, Excel y Power BI. "
        "Trabajo en equipo.",
        "Consultas SQL correctas. Python básico. Tablero funcional.", 72,
        "Trabajo en equipo alto, comunicación media.", 74),
    _aplicante(  # medio
        "demo-3", "Camila Herrera",
        "Economista recién graduada con 1 año de práctica. Estadística y SQL. Curso de Python.",
        "Buen razonamiento en estadística. SQL intermedio. No usó Power BI.", 68,
        "Comunicación media, aprendizaje rápido.", 76),
    _aplicante(  # flojo
        "demo-4", "Felipe Cárdenas",
        "Tecnólogo administrativo. 2 años como auxiliar. Excel y digitación de datos. Curso corto de SQL.",
        "Resolvió una de cinco consultas SQL. No completó la parte de Python.", 41,
        "Organización media, comunicación baja.", 55),
    _aplicante(  # no encaja
        "demo-5", "Mariana Ospina",
        "Chef profesional con 7 años en restaurantes. Costos de cocina, inventarios y atención al cliente.",
        "No resolvió las preguntas de programación ni de consultas.", 12,
        "Liderazgo alto, tolerancia a la presión alta.", 65),
]
