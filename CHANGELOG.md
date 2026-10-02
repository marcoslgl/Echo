# Changelog

Todos los cambios importantes de Echo, agrupados por versión.
Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y [Versionado Semántico](https://semver.org/lang/es/).

## [Sin publicar]

## [0.2.1] - 2026-10-02

### Corregido
- Recordatorios y eventos de la agenda se borran por nombre, no por número (el modelo se equivocaba de número). Si hay varios parecidos, Echo pregunta cuál.
- Al usar varias herramientas a la vez, Echo respondía solo con una pregunta: ahora dice siempre qué ha hecho.
- El modelo se inventaba horas al apuntar eventos y otra ciudad al consultar el tiempo.
- El tiempo responde solo por el momento que se pregunta, no por los tres días.

## [0.2.0] - 2026-10-02

Fase 2: herramientas. Echo ya hace cosas, no solo habla.

### Añadido
- Registro de herramientas (`@herramienta`) y bucle de *tool calling* en el cerebro.
- Fecha y hora, y estado del ordenador (CPU, RAM, batería).
- Abrir programas de una lista blanca (incluidos los accesos directos del escritorio) y páginas web, con navegador configurable.
- Cerrar programas: por las buenas sin preguntar; si no se cierra, pregunta si forzarlo.
- Sistema de confirmación para acciones peligrosas (`@requiere_confirmacion` y `preguntar_al_usuario`).
- Búsqueda en internet y noticias con DuckDuckGo.
- El tiempo con Open-Meteo (actual y hasta 7 días).
- Música y volumen desde el panel multimedia de Windows: reproducir, pausar, siguiente, anterior, aleatorio, repetir, qué suena, subir/bajar/fijar volumen y silenciar.
- Spotify con la API oficial: poner canciones, artistas, álbumes, playlists o "Me gusta", y añadir a la cola.
- Temporizadores y recordatorios con aviso en el chat, sonido y notificación de Windows.
- Agenda para exámenes, citas y eventos, con aviso opcional antes.
- Notas rápidas con listas (añadir, quitar, buscar, borrar).
- La fecha de hoy va en el *system prompt*.
- Opción `mostrar_herramientas` para ver qué herramienta usa Echo.

### Corregido
- La personalidad de Echo se perdía con muchas herramientas: contexto ampliado a 8192 tokens.
- Fallos cuando el modelo omitía parámetros que valen cero o vacío.
- El modelo contaba el tiempo de hoy como si fuera el de mañana.
- Las fechas relativas ("el lunes", "mañana") las calcula el código, no el modelo.

### Cambiado
- El acceso directo del escritorio abre Echo sin pasar por un `.bat` (Ctrl+C cierra sin preguntar). Se quitó `iniciar_echo.bat`.
- Por defecto ya no se muestra qué herramienta usa Echo.

### Dependencias
- `psutil`, `ddgs`, `winrt` (Windows), `spotipy` y `python-dotenv`.

## [0.1.0] - 2026-10-02

Fase 1: cerebro por texto.

### Añadido
- Chat por texto en la terminal (`python main.py`) con Qwen3 en Ollama.
- Personalidad de Echo: respuestas cortas, en español y sin formato.
- Memoria de la conversación durante la sesión, con comando `/olvidar`.
- Configuración combinada: `config.yaml` (por defecto) + `config.local.yaml` (personal).

### Configuración inicial (Fase 0)
- Entorno con Ollama, `requirements.txt`, `.gitignore`, `.gitattributes` y `.env.example`.
- Hooks de pre-commit: secretos, archivos grandes, ruff, Conventional Commits y bloqueo de datos personales.
- README y CLAUDE.md con el contexto del proyecto.
