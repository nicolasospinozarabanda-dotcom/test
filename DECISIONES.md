# Decisiones

| Elegimos | Ganamos | Perdemos |
|---|---|---|
| FastAPI + una sola página sin frameworks | Un solo servicio que desplegar, código corto | La interfaz no escalaría bien si crece |
| Postgres en Railway y SQLite en local, detrás de `repositorio.py` | Los datos sobreviven a reinicios; migrar solo tocó ese archivo | Un servicio más que pagar y los datos personales ahora quedan guardados |
| Cada registro como JSON en una columna de texto | Mismo SQL en las dos bases y sin migraciones al cambiar campos | No se puede consultar ni indexar por puntaje o estado desde la base |
| Una conexión por operación y un candado en el proceso | Código corto y sin estados a medias | No aguanta mucho tráfico; seguimos con 1 réplica |
| LLM con flujo fijo, no agente (1 llamada por aplicante) | Costo y comportamiento predecibles | No puede investigar ni pedir información faltante |
| Modelo `claude-sonnet-5-5`, esfuerzo `medium` | Buen equilibrio entre costo y calidad | No es el modelo más capaz; el esfuerzo no está calibrado con casos reales |
| Salida con esquema JSON y además validación en código | Un JSON malo nunca llega al ranking | Código de validación que mantener |
| El código calcula el puntaje final | Cálculo auditable y repetible; cambiar pesos no requiere tocar el prompt | El modelo no puede compensar criterios según el caso |
| El modelo genera la rúbrica (4 a 6 criterios, suman 100) al crear la vacante; el código la valida | Criterios propios de cada cargo y los mismos para todos sus aplicantes | Una llamada extra; nadie la aprueba antes de usarla y puede cambiar entre dos vacantes iguales |
| Umbral por vacante (60 por defecto) con descarte automático | Cada cargo exige distinto; ahorra revisión manual | Puede descartar a alguien bueno por pocos puntos; conviene revisar los descartados |
| Instrucciones, vacante y rúbrica primero con `cache_control` | Menor costo cuando el prefijo ya está en caché | Las 3 primeras llamadas en paralelo no lo aprovechan; si el prefijo es corto no se cachea nada |
| Modelo de respaldo ante rechazos (`fallbacks: "default"`) | Un rechazo no deja al aplicante sin evaluar | Esa evaluación puede venir de otro modelo; es una función beta |
| La rúbrica prohíbe puntuar por datos personales y obedecer órdenes dentro de documentos | Reduce sesgo e inyección de instrucciones | Es una instrucción, no una garantía; los datos igual llegan al modelo |
| Evaluar en paralelo, máximo 3 a la vez (hilos) | Unas 3 veces más rápido sin saturar los límites de la API | Con muchos aplicantes la petición web sigue siendo larga |
| JSON inválido: 1 reintento y luego estado `error` solo para ese aplicante | Un fallo no tumba a los demás ni descarta a nadie | Puede costar una llamada doble; un `error` no se vuelve a evaluar solo |
| Gmail por IMAP en solo lectura, con contraseña de aplicación | Rápido de configurar y no altera el buzón | Menos seguro y controlable que OAuth; solo lee la bandeja de entrada |
| Asunto tolerante a mayúsculas, espacios y tipo de guion | Menos correos perdidos por errores de digitación | Un asunto con otra redacción (o un reenvío «Fwd:») se ignora sin aviso |
| Clasificar adjuntos por nombre y, si no basta, por palabras del contenido | Sin llamada extra al modelo y explicable | Un contenido ambiguo queda como faltante; un nombre engañoso se acepta tal cual |
| Sin OCR: PDF escaneado, dañado o faltante va a «requiere revisión manual» | Nadie se descarta por un problema de archivos y el proceso sigue | Alguien debe revisarlos a mano |
| No repetir correos según su Message-ID, por vacante; solo se bajan cabeceras de los ya vistos | Sin duplicados ni descargas repetidas, aun tras reiniciar | Un reenvío es un correo nuevo y duplica al aplicante |
| Sin credenciales, sincronizar lee los `.eml` de `datos_demo`; `/aplicantes/demo` queda de respaldo | La demo funciona aunque Gmail falle | Hay que mirar el aviso para saber si los correos son reales |
| Una sola vacante activa (la última creada) | Endpoints simples, sin identificadores | No se pueden manejar dos procesos a la vez |
| Modo simulado si no hay `ANTHROPIC_API_KEY` (en `.env` o entorno), decidido solo en `scoring.py` | Flujo completo sin credenciales; cambiar de modo no toca el resto | Puntajes y rúbrica de ejemplo; cambiar de modo exige reiniciar |
| Los textos de los documentos no salen en `GET /ranking` | El portal expone menos datos personales | No se puede leer el documento original desde el portal |
| Diseño «la mesa del selector»: expedientes, dos colores con significado y la regla del umbral | Se lee de un vistazo quién pasa y por qué | Con muchos candidatos la lista es larga; sin modo oscuro |
| Sin librerías de interfaz; gráfico en SVG propio | Control total del diseño y nada que actualizar | Más CSS y JS que mantener a mano |
| Fuentes Fraunces e Inter desde Google Fonts | Identidad propia sin empaquetar archivos | El navegador llama a Google; sin internet usa fuentes del sistema |
| La frase de resumen la arma el código con el criterio más alto y el más bajo | Sin costo ni invención del modelo | Es mecánica y no recoge matices |
| Mientras se evalúa, el portal consulta `GET /ranking` cada segundo | Cada resultado aparece apenas se guarda, sin websockets ni cambios en el servidor | Consultas repetidas y hasta 1 s de retraso |
| El avance «N de M» sale de datos reales; la primera y la última etapa duran 450 ms | No se muestra un progreso inventado | El servidor no informa en qué etapa va cada persona; esos dos textos son orientativos |
| Solo se redibuja el expediente que cambió | La consulta no cierra detalles, ni quita el foco, ni borra lo marcado sin guardar | Algo más de código en el portal |
| Nombres en MAYÚSCULAS se muestran con inicial mayúscula (solo en pantalla) | Lectura más amable | Puede escribir mal apellidos como «McDonald» |
| Portal sin inicio de sesión | Menos alcance para el demo | **Quien tenga la URL ve datos de candidatos: no publicar con correos reales** |

## Paso 8, solo diseño (no construido): aprender el perfil de los elegidos
- Guardar por vacante los subpuntajes, la evidencia y quién fue elegido o no.
- Con suficientes casos, resumir qué distingue a los elegidos y mostrarlo a Talento Humano como sugerencia de pesos o de rúbrica.
- Una persona aprueba cada cambio: aprender solo de elecciones pasadas puede repetir sesgos.
- Medir después el desempeño de los contratados; haber sido elegido no prueba que fuera la mejor opción.
