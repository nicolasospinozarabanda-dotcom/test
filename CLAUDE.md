Vamos a construir en 1 hora un demo de un sistema que ayuda a Talento Humano a elegir mejores candidatos. Prioridad absoluta: pocas cosas, pero que funcionen bien de punta a punta y que yo pueda justificar cada decisión.

FLUJO (la vacante va primero):
1. Talento Humano crea una vacante en el portal: título, descripción y cupos.
2. El backend revisa una cuenta de Gmail (IMAP) y toma solo los correos con asunto "DOCUMENTOS APLICANTE - <NOMBRE>". Adjuntos: hoja de vida, reporte de prueba técnica y reporte de prueba psicotécnica.
3. Se extrae el texto de los 3 documentos (PDF o DOCX).
4. Un LLM puntúa al aplicante contra la vacante.
5. Si el puntaje final queda bajo un umbral X, el aplicante se descarta automáticamente.
6. El portal muestra el ranking con gráficos y comparativo.
7. El usuario selecciona quién pasa, con máximo igual a los cupos.
8. (Solo diseño, no se construye) El sistema aprende el perfil de los elegidos.

DECISIONES YA TOMADAS:
- Backend: Python + FastAPI. Frontend: una sola página (HTML, CSS y JS) servida por el mismo backend. Sin frameworks pesados.
- Datos en Postgres de Railway (DATABASE_URL); en local, SQLite. TODO el acceso a datos pasa por un único archivo repositorio.py (crear_vacante, guardar_aplicante, actualizar_puntaje, listar_ranking, seleccionar). Ningún otro archivo toca los datos directamente. Así cambiar de base de datos es reescribir solo ese archivo.
- LLM: API de Anthropic, modelo claude-sonnet-5-5. Una llamada por aplicante (es un LLM con flujo fijo, no un agente).
- El LLM devuelve JSON con subpuntaje (0 a 100) y evidencia breve por criterio. El CÓDIGO calcula el puntaje final ponderado, no el LLM.
- Prompt caching: la vacante y la rúbrica van fijas al inicio del prompt (con cache_control) y los documentos del aplicante al final.
- Las keys van en variables de entorno (ANTHROPIC_API_KEY, GMAIL_USER, GMAIL_APP_PASSWORD), nunca en el código ni en el frontend. Incluye .env.example.
- Despliegue: Railway (Procfile con uvicorn en $PORT).

REGLAS DE TRABAJO:
- Código simple y legible, sin sobreingeniería. Maneja errores de forma explícita (documento ilegible, JSON inválido del LLM, correo sin los 3 adjuntos).
- Después de cada tarea, ejecuta el sistema y comprueba que funciona antes de decir que terminó.
- Mantén un archivo DECISIONES.md con una línea por decisión: qué elegimos, qué ganamos y qué perdemos. Lo voy a usar para sustentar.
- No agregues funcionalidades que no pedí.

SITUACIÓN ACTUAL:
- Aún no hay keys: se construye un simulacro funcional de todas formas.
