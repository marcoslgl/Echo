# Changelog

Todos los cambios importantes de Echo, agrupados por versión.
Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y [Versionado Semántico](https://semver.org/lang/es/).

## [Sin publicar]

### Añadido
- Abrir archivos y carpetas con su programa de siempre ("ábreme la práctica 6", "abre la carpeta de Big Data"). Solo documentos, imágenes, audio, vídeo y carpetas: nada que se pueda ejecutar.
- Sincronización de la agenda con Google Calendar en los dos sentidos (opcional, desactivada por defecto), a través de un script de Google Apps Script (`extras/google_calendar.gs`): sin librerías nuevas, sin Google Cloud y sin permisos que caduquen. Funciona sin internet con la copia local.
- Guía de instalación desde cero para otros ordenadores (`INSTALACION.md`).
- Licencia MIT.

### Cambiado
- README al día: estado del proyecto, estructura y cómo añadir una herramienta nueva.

### Corregido
- El modelo colaba emojis en las respuestas aunque la personalidad se lo prohíbe: ahora el código los quita antes de enseñarlas y de guardarlas en el historial (deja ✓ ✗, °, € y flechas).

## [0.6.0] - 2026-11-06

Fase 6: memoria y resumen diario. Es la última fase del plan: Echo recuerda lo
que le pides entre conversaciones y te enseña tu día por la mañana.

### Añadido
- Memoria a largo plazo: "recuerda que...", "acuérdate de que..." o "que no se te olvide que..." guarda el dato con tus palabras en `data/memoria.sqlite` (no se sube a git). En cada mensaje, Echo le pasa al modelo lo que recuerda que viene al caso, y no se inventa nada más sobre ti.
- Si lo nuevo se parece a algo que ya recordaba, Echo pregunta antes de sustituirlo. "Olvida lo de..." borra con confirmación.
- Comando `/memory`: lo que Echo recuerda de ti.
- Comando `/morning`: el tiempo, la agenda y los recordatorios de hoy, y lo de mañana, en un panel. Sale solo al abrir Echo por la mañana, una vez al día (`morning.al_abrir` y `morning.hasta` en `config.yaml`).
- RAG: carpetas excluidas del índice (`documentos.excluir`, por ejemplo datos de práctica), en las que ni se entra.

### Cambiado
- `/docs` resume los documentos sin texto en vez de listarlos uno a uno, y distingue los PDF escaneados de los archivos demasiado cortos.
- El RAG pasa 3 fragmentos al modelo en vez de 4, para dejar sitio a la respuesta con las 38 herramientas.

### Corregido
- Recorrer las carpetas de documentos con miles de archivos de práctica añadía 0,7 s a cada búsqueda (ahora 0,1 s).
- El modelo copiaba el ejemplo `**negritas**` de la personalidad al principio de algunas respuestas.

## [0.5.0] - 2026-10-23

Fase 5: documentos (RAG). Echo busca dentro de tus apuntes y documentos y te
dice de qué archivo saca cada respuesta. Todo local: nada sale del ordenador.

### Añadido
- Índice de tus documentos (PDF, Word `.docx`, `.txt` y `.md`) de las carpetas que puede leer Echo, con embeddings de `qwen3-embedding:0.6b` en Ollama, guardado en `data/documentos.sqlite` (no se sube a git).
- Herramienta `buscar_en_documentos`: el modelo recibe solo los fragmentos que tienen que ver con la pregunta y cita el archivo. Si no hay nada, lo dice en vez de inventarlo.
- El índice se pone al día solo, al abrir Echo y antes de cada búsqueda: indexa lo nuevo y lo cambiado y quita lo borrado.
- Comandos `/docs` (qué documentos hay indexados) y `/docs reindex` (ponerlo al día ya).

### Cambiado
- Si la agenda no encuentra algo (exámenes, horario de clase), Echo prueba también en tus documentos.

## [0.4.0] - 2026-10-06

Fase 4: más herramientas. Echo trabaja con archivos, el portapapeles y cuentas
exactas, guarda conversaciones y se maneja como cualquier programa de Windows.

### Añadido
- Comandos directos, al instante y sin modelo: `/calendar [periodo]`, `/reminders`, `/notes [nombre]`, `/weather [ciudad]`, `/calc` y `/convert`.
- Calculadora exacta hecha por código (`ast`, nunca `eval`), con porcentajes, raíces y factoriales.
- Conversiones de unidades y de monedas (tipos del Banco Central Europeo con Frankfurter).
- Archivos de solo lectura en Documentos, Escritorio y Descargas: buscar, leer por partes (texto, código, PDF y Word) y ver carpetas. Nunca entra en la carpeta de Echo ni en secretos.
- Adjuntar archivos al mensaje con `@ruta`, con autocompletado de carpetas y nombres con Tab.
- Portapapeles: "resume lo que tengo copiado", "cópiame eso" y `/copy` para copiar la última respuesta. Lo que lee se enseña tal cual en un panel.
- Guardar, retomar y exportar conversaciones: `/save`, `/load` y `/export` a Markdown en `Documentos/Echo/`.
- Echo abre Ollama si está cerrado (en segundo plano, sin hacer esperar) y lo cierra al salir si lo abrió él; el modelo se precarga mientras escribes.
- Atajos de edición como en Windows: `Ctrl+←/→`, `Ctrl+Retroceso/Supr`, `Shift+flechas`, `Ctrl+A`, `Ctrl+C/X/V` con selección y `Ctrl+Z/Y`. `→` acepta la sugerencia en gris palabra a palabra y `Ctrl+→`, entera.
- Borrar varios eventos o recordatorios a la vez ("borra los exámenes"), por fecha ("quita las citas del 16") y copias repetidas.

### Cambiado
- **Los comandos pasan a inglés** (`/help`, `/forget`, `/clear`, `/tools`, `/model`, `/theme`, `/exit`...). Los nombres antiguos en español siguen funcionando con un aviso.
- Tab acepta la opción marcada del menú y, si es una carpeta, sigue dentro.
- El historial que se envía al modelo se recorta por tamaño, para no perder la personalidad al leer archivos largos.
- Lo que haya podido cambiar desde 2024 ("el último", "el actual") se busca en internet en vez de responderlo de memoria; las búsquedas llevan el año y se reintentan si DuckDuckGo falla.
- Un comando a medias (`/cal`) sugiere todos los que empiezan igual.

### Corregido
- Fechas como "viernes 16", "el 16" o "16 de octubre" no se entendían y el modelo preguntaba el día en bucle; si se come el número, se completa con el mensaje.
- Con Ollama cerrado salía un error genérico en vez del aviso de que está cerrado.
- Un Intro vacío en una confirmación contaba como "no".
- "¿Qué tengo en el portapapeles?" daba un resumen en vez del texto.

## [0.3.0] - 2026-10-04

Fase 3: consola bonita. Echo pasa a ser un asistente solo de texto, con una
consola cuidada. El trabajo de voz (Whisper + Piper) se archivó en la rama
`archivo/voz`, sin fusionar.

### Añadido
- Consola con `rich` y `prompt_toolkit`: bienvenida con logo y atajos de teclado, respuestas en un panel con markdown (listas, tablas, código) y animación de "pensando…" que dice qué herramienta usa.
- Comandos propios con `/`, instantáneos y sin pasar por el modelo: `/ayuda`, `/olvidar`, `/limpiar`, `/herramientas`, `/modelo`, `/tema` y `/salir`. Sugiere el correcto si escribes mal uno.
- Autocompletado con Tab de comandos y opciones, historial con ↑/↓ guardado entre sesiones y sugerencias en gris.
- Barra inferior con el modelo, los recordatorios pendientes y el próximo evento de la agenda.
- Cuatro temas de color (`violeta`, `cian`, `verde`, `sobrio`), configurables en `consola.tema`.
- Los avisos de recordatorios salen en un panel sin borrar lo que estás escribiendo.
- Herramienta `apagar_echo`: "apágate" o "cierra Echo", con confirmación.
- Al cerrar, Echo libera la tarjeta gráfica al momento (`keep_alive=0`).
- Un error ya no cierra Echo: se muestra y se guarda en `logs/errores.log`.
- Atajo de teclado para abrir Echo (`Ctrl+Alt+Shift+E`, explicado en el README).

### Cambiado
- La personalidad está pensada para texto: puede usar negritas, listas y tablas cuando ayudan.
- Preguntar por la agenda sin decir periodo mira los próximos 7 días y, si están libres, dice cuál es el siguiente evento.

### Corregido
- El modelo pedía confirmación por escrito en bucle en vez de usar la herramienta, que ya la pide.
- El nombre de los temporizadores salía repetido ("Temporizador de Temporizador de…").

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
