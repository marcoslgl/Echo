# ECHO – Asistente personal en la terminal

> Archivo de contexto del proyecto. Sirve para retomar el trabajo en cualquier momento y para que la IA que me ayude a programar (Claude en VS Code) sepa qué estamos haciendo, qué decisiones hemos tomado y en qué punto vamos.

---

## 1. Objetivo

Construir **Echo**, un asistente personal para mi ordenador que vive en la terminal, inspirado en el Jarvis de Iron Man:

- Le escribo en **español**, entiende lo que quiero, decide qué hacer y lo hace (abrir programas, buscar en internet, controlar la música, decirme el tiempo, gestionar recordatorios, agenda y notas...).
- Responde por escrito en una **consola cuidada y agradable de ver**: colores, tablas, markdown, comandos propios con `/` y autocompletado con Tab.
- Al ser texto puede hacer más que un asistente de voz: trabajar con archivos, pegar textos largos, mostrar tablas y consultar mis documentos (RAG).
- Es un proyecto **personal, para aprender y para usarlo yo**, no para venderlo.

> **Cambio de rumbo (octubre de 2026):** al principio Echo iba a ser por voz ("Hey Echo"). Tras probar la voz (Whisper + Piper) decidí quedarme con el texto: es más rápido, más fiable y permite más funciones. El trabajo de voz está guardado en la rama `archivo/voz`, sin fusionar.

### Requisitos clave

- **100 % gratis.** Nada de APIs de pago ni suscripciones nuevas.
- **Local y privado** siempre que se pueda: mis datos no salen del ordenador (salvo lo que lo necesita: búsquedas web, el tiempo y Spotify).
- **Por fases:** tener algo funcionando pronto e ir ampliando.
- **Seguro:** nunca hace acciones peligrosas (borrar archivos, ejecutar comandos del sistema, enviar mensajes) sin pedirme confirmación.
- **Bajo mi control:** Ctrl+C corta una respuesta; `/exit` o "apágate" lo cierran. Cerrado no consume nada.
- **Bonito y cómodo de usar:** la consola es parte del proyecto, no un detalle.
- **Privado también en git:** mis datos personales se quedan solo en local. Al repositorio nunca se sube nada personal ni nada que pueda comprometerme.
- **Bien documentado y versionado:** README siempre al día y commits limpios con Conventional Commits.

---

## 2. Decisiones técnicas (stack)

| Pieza | Herramienta elegida | Por qué |
|---|---|---|
| Lenguaje | **Python 3.11+** | Todas las librerías de IA están en Python. |
| Cerebro (LLM) | **Ollama** + modelo **Qwen3** (`qwen3:8b`, o `qwen3:4b` si el ordenador va justo) | Gratis, local, buen español y soporta *tool calling* (que el modelo pueda usar herramientas). |
| Consola (Fase 3) | **rich** + **prompt_toolkit** | `rich` pinta colores, paneles, tablas y markdown; `prompt_toolkit` da la línea de entrada con autocompletado (Tab), historial (↑/↓) y barra inferior. Gratis y funcionan bien en Windows. |
| Búsquedas web | **ddgs** (DuckDuckGo) | Gratis y sin API key. |
| Spotify | **spotipy** + **python-dotenv** (API oficial, PKCE) | Gratis con mi Premium; Client ID en `.env`, permiso en `data/`. |
| Tiempo meteorológico | **Open-Meteo** | Gratis y sin API key. |
| Cambio de moneda | **Frankfurter** (tipos del Banco Central Europeo) | Gratis y sin API key; solo se envían los códigos de moneda. |
| Info del sistema | **psutil** | CPU, RAM, batería, etc. |
| Música y volumen | **winrt** (panel multimedia de Windows) + teclas multimedia | Controla cualquier reproductor sin API. |
| Leer archivos | **pypdf** (PDF) + **python-docx** (Word) | Gratis y locales. Se añadieron en la Fase 4 para leer archivos. |
| Documentos (RAG, Fase 5) | Embeddings de **Ollama** (`qwen3-embedding:0.6b`) + **SQLite** | Gratis, local y sin servidores extra. Sin `numpy`: con unos cientos de fragmentos, Python normal compara en milisegundos. |
| Configuración | **config.yaml** + **config.local.yaml** | `config.yaml` (sí se sube) tiene los valores por defecto sin datos personales; `config.local.yaml` (no se sube) tiene mis datos: ciudad, nombre, preferencias. |
| Secretos | **.env** (no se sube) + **.env.example** (sí se sube, vacío) | Claves como la de Spotify o la del script de Google Calendar. |
| Google Calendar (opcional) | **Google Apps Script** (`extras/google_calendar.gs`) + `urllib` | Gratis, sin tarjeta, sin Google Cloud y sin librerías; el permiso no caduca (con OAuth en modo prueba caducaba cada 7 días). |
| Control de versiones | **git** + **pre-commit** | Revisa cada commit antes de crearlo: secretos, archivos grandes, formato del código y del mensaje. |
| Calidad del código | **ruff** | Linter y formateador de Python, rápido y gratis. |

### Reparto de papeles con Claude

- **Claude (mi suscripción)** = el **programador** que me ayuda a construir Echo desde VS Code. Ojo: la suscripción de Claude no incluye la API, así que Claude no puede ser el cerebro de Echo gratis.
- **Qwen3 en Ollama** = el **cerebro** de Echo cuando está funcionando. Gratis e ilimitado.

### Requisitos de hardware orientativos

- `qwen3:4b`: unos 8 GB de RAM. Funciona en casi cualquier ordenador moderno.
- `qwen3:8b`: unos 16 GB de RAM, o una tarjeta gráfica con 8 GB o más. Bastante más listo.
- Con tarjeta gráfica NVIDIA el modelo responde mucho más rápido.

---

## 3. Arquitectura

```
 [Teclado]
     │
     ▼
 ┌─────────────────────┐   /comando   ┌──────────────────┐
 │ Consola             │ ───────────▶ │ Comandos propios │  código directo, sin
 │ prompt_toolkit+rich │              │ /calendar /notes │  pasar por el modelo
 └─────────┬───────────┘              └──────────────────┘
           │ texto normal
           ▼
 ┌─────────────────────┐   llama a herramientas   ┌──────────────┐
 │ Cerebro (LLM)       │ ◀──────────────────────▶ │ Herramientas │
 │ Ollama / Qwen3      │                          │ (tools/)     │
 └─────────┬───────────┘ ◀─ trozos relevantes ─┐  └──────────────┘
           │                                   │
           ▼                         ┌─────────┴────────┐
 [Respuesta en la consola]           │ RAG (Fase 5)     │
  markdown, tablas, colores          │ mis documentos   │
                                     └──────────────────┘
```

**Idea clave:** el cerebro no ejecuta nada directamente. Recibe una lista de herramientas (funciones de Python con su descripción) y decide cuál usar y con qué parámetros. Nuestro código ejecuta la herramienta, le devuelve el resultado al cerebro y este redacta la respuesta final.

Los **comandos con `/`** no pasan por el modelo: los ejecuta el código directamente, así que son instantáneos y exactos.

### 3.1 Controles

| Acción | Cómo |
|---|---|
| Abrir Echo | Acceso directo del escritorio, o `Ctrl+Alt+Shift+E` desde cualquier sitio (tecla de método abreviado del acceso directo) |
| Cortar una respuesta | `Ctrl+C` (Echo sigue abierto) |
| Cerrar Echo | `/exit`, `Ctrl+C` con la línea vacía, o decirle "apágate" (pide confirmación) |
| Autocompletar | `Tab`: comandos y, desde la Fase 4, rutas de archivos |
| Historial | `↑` / `↓`, guardado entre sesiones en `data/` |
| Sugerencia en gris | `→` acepta una palabra; `Ctrl+→`, entera |
| Editar | Como en Windows: `Ctrl+←/→` saltan palabras, `Ctrl+Retroceso/Supr` borran palabras, `Shift+flechas` y `Ctrl+A` seleccionan, `Ctrl+C/X/V` con selección, `Ctrl+Z/Y` |

- **Abrir y cerrar Ollama:** si Ollama está cerrado, Echo lo abre en segundo plano (`ollama serve`, sin ventana) y lo cierra al salir; si ya estaba abierto, no lo toca. El modelo se precarga en la gráfica mientras escribo.
- **Liberar memoria:** Ollama mantiene el modelo cargado 5 minutos después de usarlo. Al cerrar, Echo le pide que lo descargue al momento (`keep_alive=0`) para liberar la tarjeta gráfica.
- **Avisos:** los recordatorios saltan aunque esté escribiendo, sin borrar lo que llevo escrito, con sonido y notificación de Windows.

---

## 4. Estructura de carpetas

```
echo/
├── CLAUDE.md                  ← este archivo
├── README.md                  ← documentación del proyecto
├── INSTALACION.md             ← guía de instalación desde cero (para otros ordenadores)
├── LICENSE                    ← licencia MIT
├── CHANGELOG.md               ← cambios por versión
├── requirements.txt
├── .gitignore                 ← lo que NUNCA se sube
├── .gitattributes             ← finales de línea consistentes
├── .pre-commit-config.yaml    ← comprobaciones automáticas de cada commit
├── .env.example               ← plantilla de secretos (vacía)
├── config.yaml                ← ajustes por defecto, sin datos personales
├── config.local.yaml          ← mis ajustes personales (NO se sube)
├── main.py                    ← punto de entrada
├── extras/
│   └── google_calendar.gs     ← script de Google Apps Script para sincronizar la agenda
├── echo/
│   ├── __init__.py
│   ├── config.py          ← carga config.yaml + config.local.yaml
│   ├── idioma.py          ← idioma elegido (español/inglés) y t("clave") para los textos (Fase 7)
│   ├── textos/            ← textos de la interfaz: es.py y en.py, con las mismas claves (Fase 7)
│   ├── google_calendar.py ← habla con el script de Google Calendar (sincronizar la agenda)
│   ├── brain.py           ← conexión con Ollama, historial y bucle de herramientas
│   ├── servidor.py        ← abre Ollama si está cerrado y lo cierra al salir
│   ├── notificar.py       ← sonido y notificación de Windows para los avisos
│   ├── fechas.py          ← cálculo de fechas compartido (lo hace el código, no el modelo)
│   ├── consola.py         ← interfaz: entrada, autocompletado, colores (Fase 3)
│   ├── teclas.py          ← atajos de edición como en Windows (Ctrl+flechas, Ctrl+Z...)
│   ├── comandos.py        ← comandos propios: /help, /forget, /model... (Fase 3)
│   ├── comandos_directos.py ← /calendar, /notes, /weather, /calc, /morning... (Fases 4 y 6)
│   ├── adjuntos.py        ← adjuntar archivos al mensaje con @ruta (Fase 4)
│   ├── conversaciones.py  ← guardar, retomar y exportar conversaciones (Fase 4)
│   ├── comandos_conversaciones.py ← /save, /load y /export (Fase 4)
│   ├── documentos.py      ← RAG: indexar y buscar en mis documentos (Fase 5)
│   ├── comandos_documentos.py ← /docs y /docs reindex (Fase 5)
│   ├── memory.py          ← memoria a largo plazo (Fase 6)
│   ├── comandos_memoria.py ← /memory (Fase 6)
│   └── tools/
│       ├── __init__.py    ← registro de herramientas
│       ├── system.py      ← hora, fecha, CPU, RAM, batería
│       ├── apps.py        ← abrir programas y webs
│       ├── cerrar.py      ← cerrar programas (forzar, con confirmación)
│       ├── control.py     ← apagar el propio Echo (con confirmación)
│       ├── web.py         ← búsquedas en internet
│       ├── weather.py     ← tiempo con Open-Meteo
│       ├── calculadora.py ← cuentas exactas (ast, sin eval)
│       ├── conversiones.py ← unidades y monedas (Frankfurter)
│       ├── archivos.py    ← buscar, leer y listar archivos (solo lectura)
│       ├── abrir_archivo.py ← abrir archivos y carpetas con su programa (lista blanca)
│       ├── cambiar_idioma.py ← cambiar el idioma hablando ("switch to English") (Fase 7)
│       ├── portapapeles.py ← leer lo copiado y copiar texto (API de Windows)
│       ├── rag.py         ← buscar_en_documentos (usa echo/documentos.py)
│       ├── memoria.py     ← recordar y olvidar (usa echo/memory.py)
│       ├── media.py       ← música y volumen
│       ├── spotify.py     ← Spotify (API oficial)
│       ├── reminders.py   ← temporizadores y recordatorios
│       ├── agenda.py      ← agenda: exámenes, citas... (y sincronización con Google)
│       └── notes.py       ← notas rápidas
├── data/                      ← notas, recordatorios, historial, memoria (NO se sube)
└── logs/                      ← registros (NO se suben)
```

---

## 5. Plan por fases

### Fase 0 – Preparar el entorno
- [x] Instalar Python 3.11+ y VS Code (con la extensión de Python).
- [x] Instalar Ollama y descargar el modelo: `ollama pull qwen3:8b` (o `qwen3:4b`).
- [x] Probar el modelo en la terminal: `ollama run qwen3:8b`.
- [x] Crear la carpeta del proyecto, un entorno virtual (`python -m venv .venv`) y activarlo.
- [x] Crear `requirements.txt`, `config.yaml`, `config.local.yaml` y `.env.example`.
- [x] Iniciar el repositorio git con la rama `main` y configurar git según la sección 6.
- [x] Crear `.gitignore`, `.gitattributes` y `.pre-commit-config.yaml`.
- [x] Instalar los hooks: `pre-commit install --hook-type pre-commit --hook-type commit-msg`.
- [x] Crear un `README.md` inicial y un `CHANGELOG.md` vacío.
- [x] Primer commit: `chore: configuración inicial del proyecto`.
- [ ] (Opcional) Crear un repositorio en GitHub y conectarlo (preparado para que sea público: historial limpio y licencia MIT).

**Listo cuando:** puedo hablar con Qwen3 desde la terminal y el repositorio rechaza un commit con un mensaje mal escrito.

### Fase 1 – Cerebro por texto
- [x] `brain.py`: conectar con Ollama usando la librería `ollama` de Python.
- [x] Escribir el *system prompt* con la personalidad de Echo (educado, algo irónico, respuestas cortas porque se van a leer en voz alta, siempre en español).
- [x] Guardar el historial de la conversación para que recuerde lo dicho en la sesión.
- [x] `main.py`: bucle en la terminal donde escribo y Echo responde.

**Listo cuando:** puedo chatear con Echo por texto y mantiene el hilo.

### Fase 2 – Herramientas (las "manos")
- [x] Crear el sistema de registro de herramientas en `tools/__init__.py`.
- [x] Implementar el bucle de *tool calling*: el modelo pide una herramienta → la ejecutamos → le damos el resultado → responde.
- [x] Primeras herramientas:
  - [x] Hora y fecha.
  - [x] Estado del ordenador (CPU, RAM, batería).
  - [x] Abrir programas y páginas web.
  - [x] Buscar en internet y resumir resultados.
  - [x] El tiempo en mi ciudad.
  - [x] Controlar la música: reproducir, pausar, siguiente, anterior, desde el principio, aleatorio y repetir, y qué suena (panel multimedia de Windows con `winrt`). Volumen: subir, bajar, fijar %, silenciar y activar (teclas de volumen).
  - [x] Spotify (API, Premium): poner canción, artista, álbum, playlist o mis me gusta, y añadir a la cola (`tools/spotify.py`).
  - [x] Temporizadores y recordatorios (`tools/reminders.py` + `notificar.py`): guardados en `data/recordatorios.json`, avisan en el chat, con sonido y con notificación de Windows; borrar pide confirmación.
  - [x] Agenda / calendario (exámenes, citas médicas...): guardada en `data/agenda.json` (no se sube), con herramientas para añadir, consultar por periodo, buscar y borrar (con confirmación). No se mete entera en el contexto: el modelo consulta solo lo que necesita. Al añadir con hora, pregunta si quiero un aviso antes.
  - [x] Notas rápidas (`tools/notes.py`): crear, añadir a una nota (listas), ver, buscar, quitar una línea y borrar (estas dos con confirmación). Guardadas en `data/notas.json`.
- [x] Sistema de confirmación para acciones sensibles (`@requiere_confirmacion`; sin confirmación, no se ejecuta).
  - [x] Cerrar programas de la lista blanca: primero por las buenas sin preguntar; si no se cierra, la herramienta pregunta si forzarlo (`preguntar_al_usuario`).

**Listo cuando:** por texto le digo "abre Spotify y dime qué tiempo hace mañana" y lo hace.

> Las Fases 3 y 4 originales (oído, voz y "Hey Echo") se descartaron en octubre de 2026: ver el cambio de rumbo en la sección 1.

### Fase 3 – Consola bonita
- [x] Añadir `rich` y `prompt_toolkit` (commit `build(deps)`).
- [x] `consola.py`: bienvenida, entrada con estilo, respuestas en markdown (listas, tablas, código), animación de "pensando…" y aviso de qué herramienta usa.
- [x] `comandos.py`: comandos propios con `/` y un registro parecido al de herramientas: `/help`, `/forget`, `/exit`, `/clear`, `/tools`, `/model`...
- [x] Autocompletado con Tab de los comandos (con su descripción) e historial con ↑/↓ guardado en `data/`.
- [x] Barra inferior con el modelo, los recordatorios pendientes y los atajos.
- [x] Confirmaciones y avisos de recordatorios con estilo, sin borrar lo que estoy escribiendo.
- [x] Adaptar la personalidad a texto: ya puede usar listas, tablas y respuestas más largas cuando ayuden.
- [x] Al salir, descargar el modelo de Ollama (`keep_alive=0`).
- [x] Colores configurables en `config.yaml` (tema).

**Listo cuando:** abro Echo, escribo `/h` + Tab y se completa `/help`; le pregunto "¿qué tengo esta semana?" y lo veo en una tabla bonita.

### Fase 4 – Más herramientas
- [x] Comandos directos, sin modelo: `/calendar [hoy|semana|mes]`, `/notes [nombre]`, `/reminders`, `/weather [ciudad]`.
- [x] Archivos (solo lectura y en carpetas permitidas en `config.yaml`): buscar, leer y resumir. Texto, código, PDF y Word, por partes.
- [x] Adjuntar un archivo al mensaje con `@ruta`, con autocompletado de rutas con Tab.
- [x] Portapapeles: leer lo copiado ("resume lo que tengo copiado") y copiar la última respuesta (`/copy`). También "cópiame eso".
- [x] Calculadora y conversiones de unidades exactas, hechas por código (el modelo no calcula). También monedas y los comandos `/calc` y `/convert`.
- [x] Guardar, retomar y exportar conversaciones (`/save`, `/load`, `/export` a `.md`). Se guardan en `data/conversaciones/` y se exportan a `Documentos/Echo/`.

**Listo cuando:** "resume @apuntes.txt" funciona completando la ruta con Tab, y `/calendar semana` sale al instante.

### Fase 5 – Documentos (RAG)
- [x] Decidir qué documentos indexar: las mismas carpetas que puede leer Echo (Documentos, Escritorio y Descargas), con las mismas reglas de seguridad. Mis apuntes están repartidos por ellas.
- [x] Descargar el modelo de embeddings en Ollama (`qwen3-embedding:0.6b`).
- [x] `documentos.py`: leer `.txt`, `.md`, `.pdf` y `.docx`, trocearlos, calcular sus embeddings y guardarlos en SQLite (`data/documentos.sqlite`). Sin `numpy`: con pocos cientos de trozos, Python normal tarda milisegundos.
- [x] Herramienta `buscar_en_documentos` (`tools/rag.py`): el modelo recibe solo los trozos relevantes y cita el archivo.
- [x] Comandos `/docs` (listar) y `/docs reindex` (solo lo que ha cambiado). Además se pone al día solo al abrir Echo y antes de cada búsqueda.

**Listo cuando:** pregunto algo que solo está en un documento mío y responde bien, citando el archivo.

Si al llegar aquí no tengo documentos que consultar, la fase se reduce a lo que necesite la memoria de la Fase 6.

### Fase 6 – Memoria y resumen diario
- [x] Memoria a largo plazo: "recuerda que..." guarda datos sobre mí y los recupera cuando vienen al caso (reutiliza la búsqueda del RAG). Ver (`/memory`) y borrar recuerdos (`olvidar`, con confirmación). En `echo/memory.py` + `tools/memoria.py`, guardada en `data/memoria.sqlite`.
- [x] `/morning`: tiempo, agenda y recordatorios del día en un panel, y lo de mañana (en `comandos_directos.py`).
- [x] (Opcional) Mostrar ese resumen al abrir Echo por la mañana: antes de `morning.hasta` (13 h), una vez al día (`data/ultimo_morning.txt`); se quita con `morning.al_abrir: false`.

**Listo cuando:** le digo un dato en una sesión, cierro Echo y en otra sesión lo usa sin que se lo repita.

### Fase 7 – Echo bilingüe (español e inglés)
Decidido (15/12/2026): el usuario elige el idioma la primera vez que abre Echo y lo cambia cuando quiera (`/language` o diciéndoselo). Las descripciones de las herramientas van **una por idioma** (el modelo ve las del idioma elegido). En inglés, las fechas con números también son **día/mes** (05/10 = 5 de octubre).
- [x] Paso 1 – Base: `echo/idioma.py` (`t("clave")`, guardado en `data/idioma.txt`), `echo/textos/es.py` y `en.py`, pregunta al abrir la primera vez, `/language` (y `/idioma`), herramienta `cambiar_idioma`, personalidad y fecha de hoy por idioma, confirmaciones que aceptan `y/yes`.
- [ ] Paso 2 – Interfaz: consola, comandos, `/help`, paneles, barra, avisos y notificaciones con `t()` (~200 textos).
- [ ] Paso 3 – Lo que entiende el código en inglés: fechas ("tomorrow", "next Friday", "October 16"), "remember that...", plurales y periodos ("this week").
- [ ] Paso 4 – Herramientas: descripciones por idioma (cambiar `__doc__` al cambiar de idioma, o un diccionario de descripciones) y los mensajes que devuelven; tiempo, `/morning`, memoria y RAG.
- [ ] Paso 5 – Documentación (`README.en.md`, `INSTALACION.en.md`), descripción de GitHub y `v0.7.0`.

**Listo cuando:** abro Echo por primera vez, elijo English, y todo (interfaz, respuestas, "remind me tomorrow at 10", `/calendar this week`) funciona en inglés; digo "cambia el idioma a español" y vuelve a estar todo en español.

---

## 6. Git, documentación y privacidad

### 6.1 Privacidad: qué NUNCA se sube

Regla de oro: **los datos personales solo existen en mi ordenador.** Nunca se suben al repositorio, aunque sea privado.

No se sube nunca:
- Datos personales: nombre real, dirección, ciudad, teléfono, email, contactos, calendario, notas, recordatorios, memoria de Echo.
- Grabaciones de audio (`*.wav`, `*.mp3`, etc.) y el historial de lo que escribo a Echo.
- Secretos: claves, tokens, contraseñas (`.env`).
- Configuración personal (`config.local.yaml`).
- Carpetas `data/`, `logs/`, `models/` y el entorno virtual `.venv/`.
- Rutas absolutas de mi ordenador que revelen mi usuario (por ejemplo `C:\Users\minombre\...`): usar rutas relativas o `pathlib.Path.home()`.

El `.gitignore` debe incluir como mínimo:
```gitignore
# Entorno y cachés
.venv/
__pycache__/
*.pyc
.ruff_cache/

# Datos personales y secretos
.env
config.local.yaml
data/
logs/
*.log

# Audio y modelos
models/
*.wav
*.mp3
*.ogg
*.onnx

# Sistema operativo y editor
.DS_Store
Thumbs.db
.vscode/settings.json
```

Para cada archivo con datos personales existe una plantilla sin datos que sí se sube (`.env.example`, y `config.yaml` con valores neutros), para que el proyecto se pueda instalar sin conocer mis datos.

**Si alguna vez se sube algo sensible por error:** avisarme enseguida, cambiar la clave o el dato afectado si es posible, y limpiar el historial (por ejemplo con `git filter-repo`) **solo después de explicármelo y con mi permiso**.

### 6.2 Comprobaciones automáticas (pre-commit)

Usamos `pre-commit` (gratis) para que cada commit se revise solo antes de crearse. El `.pre-commit-config.yaml` debe incluir:

- **gitleaks** → detecta claves, tokens y contraseñas.
- **detect-private-key** → detecta claves privadas.
- **check-added-large-files** → bloquea archivos grandes (por ejemplo, modelos o audios que se cuelen).
- **check-merge-conflict**, **check-yaml**, **end-of-file-fixer**, **trailing-whitespace** → limpieza básica.
- **ruff** y **ruff-format** → errores y formato del código Python.
- **conventional-pre-commit** (en la fase `commit-msg`) → rechaza mensajes que no sigan Conventional Commits.
- Un hook local que bloquee cualquier archivo de `data/`, `logs/`, `models/`, `.env` o `config.local.yaml` aunque alguien fuerce el `git add`.

Usar versiones fijadas de cada hook y actualizarlas de vez en cuando con `pre-commit autoupdate`. Si un hook falla, se arregla el problema; **nunca** usar `--no-verify` para saltárselo.

### 6.3 Conventional Commits

Formato: `tipo(ámbito): descripción`

- **Tipo** en inglés (estándar), **descripción en español**, en minúscula, en imperativo y sin punto final.
- **Ámbitos** del proyecto: `brain`, `consola`, `tools`, `rag`, `memory`, `config`, `docs`, `deps`.

| Tipo | Cuándo |
|---|---|
| `feat` | Funcionalidad nueva |
| `fix` | Corrección de un error |
| `docs` | Solo documentación |
| `refactor` | Cambio de código que no añade ni arregla nada |
| `perf` | Mejora de rendimiento |
| `test` | Añadir o cambiar pruebas |
| `style` | Formato, sin cambios de lógica |
| `build` | Dependencias o empaquetado |
| `chore` | Mantenimiento y configuración |
| `ci` | Automatizaciones |

Ejemplos:
```
feat(tools): añadir herramienta para consultar el tiempo
fix(consola): no borrar lo que escribo cuando salta un aviso
docs: explicar la instalación de Ollama en el README
chore(deps): actualizar rich
```

Cambios que rompen algo existente: añadir `!` (`feat(config)!: ...`) y explicarlo en el cuerpo con `BREAKING CHANGE:`.

### 6.4 Cómo trabajar con commits

- Commits **pequeños y atómicos**: un cambio lógico por commit. No mezclar una función nueva con un arreglo.
- Claude **prepara** el commit: revisa `git status` y `git diff`, comprueba que no hay nada personal, añade solo los archivos necesarios (nunca `git add .` a ciegas) y me propone el mensaje. **Lo crea solo cuando yo lo apruebe.**
- **Nunca** hacer `push`, `push --force`, `rebase`, `reset --hard` ni reescribir el historial sin preguntarme antes.
- Antes de cada commit: el código funciona, los hooks pasan, y si cambia algo que afecte al uso, el README está actualizado en ese mismo commit o en uno `docs` justo después.

### 6.5 Ramas y versiones

- `main` siempre estable: lo que hay ahí funciona.
- Cada tarea en su rama: `feat/tiempo`, `fix/autocompletado`, `docs/readme`... y se fusiona a `main` cuando funciona.
- Versionado semántico con etiquetas al terminar cada fase: Fase 1 → `v0.1.0`, Fase 2 → `v0.2.0`... Arreglos pequeños → `v0.2.1`. Cuando todo funcione de verdad → `v1.0.0`.
- Al crear cada versión, actualizar `CHANGELOG.md` agrupando los commits por tipo.

### 6.6 README

El `README.md` se mantiene **siempre al día** y explica:
- Qué es Echo y qué sabe hacer (lista de herramientas actualizada).
- Requisitos (sistema, RAM, Python, Ollama).
- Instalación paso a paso, incluida la copia de `config.yaml` a `config.local.yaml` y de `.env.example` a `.env`.
- Cómo usarlo y ejemplos de órdenes.
- Estructura del proyecto y cómo añadir una herramienta nueva.
- Estado del proyecto y fases.
- Problemas frecuentes y soluciones.

Sin datos personales: ni mi nombre, ni mi ciudad, ni capturas con información privada.

### 6.7 Configuración inicial de git

```bash
git init -b main
git config user.name "mi-usuario"
git config user.email "mi-email-noreply"   # en GitHub se puede usar el email "noreply" para no exponer el real
git config core.autocrlf input            # en Windows: true
```

`.gitattributes` mínimo:
```
* text=auto eol=lf
*.bat text eol=crlf
*.ps1 text eol=crlf
```

Repositorio en GitHub: preparado para ser **público**. El 15 de diciembre de 2026 se revisó todo el historial (todas las ramas y etiquetas): ninguna clave (gitleaks) y los pocos datos personales que había (mi nombre y mi ciudad en dos ejemplos, mi nombre completo como autor de un commit) se quitaron reescribiendo el historial con `git filter-repo`. Licencia MIT. Antes de cada `push`, comprobar que no se ha colado nada personal.

---

## 7. Reglas para la IA que me ayuda a programar

- Explícame lo que haces: estoy aprendiendo y quiero entender el código, no solo copiarlo.
- Avanza **paso a paso**, una fase cada vez. No te adelantes a fases futuras.
- Código **simple y legible**, con comentarios en español donde ayuden.
- Cada herramienta nueva va en su propio archivo dentro de `echo/tools/`, con una descripción clara para el modelo.
- Nada de servicios de pago. Si algo necesita una API key, avísame antes.
- Acciones peligrosas (borrar, ejecutar comandos, enviar mensajes) **siempre** con confirmación.
- Antes de dar algo por terminado, dime cómo probarlo.
- Al acabar cada tarea, actualiza la sección **Estado actual** de este archivo.
- Mantén el `README.md` al día cada vez que cambie algo que afecte a cómo se instala o se usa Echo.
- Sigue la sección 6 para todo lo relacionado con git: Conventional Commits, commits pequeños, y nunca crear un commit ni hacer push sin mi aprobación.
- **Nunca** escribas datos personales en archivos que se suban al repositorio. Si necesitas un dato mío (ciudad, nombre...), va en `config.local.yaml`.
- Si añades una dependencia, actualiza `requirements.txt` y haz un commit `build(deps)`.
- La consola es parte del proyecto: cuida que se vea bien y sea cómoda, pero si algo de la interfaz falla, nunca se pierde lo que escribo ni mis datos.

---

## 8. Estado actual

- **Sistema operativo:** Windows 11 Pro (64 bits, build 26200)
- **CPU:** Intel Core i7-13620H
- **RAM / tarjeta gráfica:** 30 GB de RAM · NVIDIA GeForce RTX 4060 Laptop (8 GB de VRAM, driver 616.56) + Intel UHD integrada
- **Software instalado:** Python 3.12.10 (por defecto en `python`) y 3.14.7 (por defecto en `py`) · git 2.55 · Ollama 0.35.0 · pre-commit 4.6 (dentro de `.venv`)
- **Entorno virtual:** `.venv` con Python 3.12
- **Modelo elegido:** `qwen3:8b`. Cabe entero en la GPU (100 % GPU, ~5,6 GB) y responde en ~1 s una vez cargado.
- **Fase actual:** Fase 7 (Echo bilingüe), paso 1 hecho. Las fases 0 a 6 están terminadas (`v0.6.0`)
- **Última tarea hecha:** Fase 7, paso 1: elegir el idioma al abrir por primera vez, `/language`, herramienta `cambiar_idioma` y personalidad en inglés. Antes: preparar el proyecto para compartirlo: guía `INSTALACION.md`, licencia MIT, historial limpio de datos personales (`git filter-repo`, copia de seguridad previa fuera del proyecto) y todas las ramas fusionadas en `main`. Antes: sincronizar la agenda con Google Calendar en los dos sentidos con un script de Apps Script (`echo/google_calendar.py`, `extras/google_calendar.gs`); copia local en `data/agenda.json`, al día al abrir, cada 5 min y antes de cada consulta; sin internet, apuntar funciona y borrar no. Antes: herramienta `abrir_archivo` (lista blanca: nada que se pueda ejecutar). Antes: en mi `config.local.yaml`, Echo solo lee el Escritorio (`archivos.carpetas: [escritorio]`). Antes: revisión del proyecto: README al día (estado, estructura y cómo añadir una herramienta nueva), `CHANGELOG.md` con el arreglo de los emojis en `[Sin publicar]` y estructura de este archivo completa; guion de la exposición (fuera del repositorio). Antes: quitar los emojis de las respuestas del modelo (lo hace el código; la personalidad dice "sin emojis" pero se la salta). Antes: cierre de la Fase 6: `CHANGELOG.md` 0.6.0 y etiqueta `v0.6.0`. Antes: `/morning` (tiempo, agenda y recordatorios de hoy, y mañana) y que salga solo al abrir Echo por la mañana, una vez al día. Antes: RAG: carpetas excluidas (`documentos.excluir`; en mi `config.local.yaml`, `datos`, los datos de práctica de los laboratorios) en las que ni se entra, y `/docs` resume los documentos sin texto en vez de listarlos. Antes: memoria a largo plazo: "recuerda que..." lo guarda el código con mis palabras (`memory.nota()`), con pregunta si se parece a algo que ya recordaba; el cerebro pega a cada mensaje lo que recuerda que viene al caso (`notas` en `Cerebro`); herramientas `recordar` (otras formas de pedirlo) y `olvidar` (con confirmación); `/memory`. Antes: cierre de la Fase 5: `CHANGELOG.md` 0.5.0 y etiqueta `v0.5.0`. Antes: RAG: `echo/documentos.py` indexa los PDF, Word, `.txt` y `.md` de las carpetas permitidas (32 documentos, ~300 fragmentos, 18 s la primera vez) con `qwen3-embedding:0.6b` en `data/documentos.sqlite`; se pone al día solo (al abrir Echo y antes de cada búsqueda); herramienta `buscar_en_documentos`, que cita el archivo, y `/docs`, `/docs reindex`. Antes: cierre de la Fase 4: probado su "Listo cuando", `CHANGELOG.md` 0.4.0 y etiqueta `v0.4.0`. Antes: Echo busca en internet lo que haya podido cambiar desde 2024 (regla en la personalidad y recordatorio junto a la fecha); la búsqueda reintenta si DuckDuckGo falla y añade el año a "el último", "el actual"... Antes: borrar eventos por fecha ("quita las citas del 16": `separar_fecha()`), el plural de mi mensaje cuenta como `todos` (`pide_varios()`), y en las confirmaciones un Intro vacío vuelve a preguntar en vez de contar como "no". Antes: borrar varios eventos o recordatorios a la vez (`todos=true`, una sola confirmación) y copias repetidas (borra una y deja las demás); la búsqueda por nombre va por palabras y entiende plurales (`coincide()` en `tools/__init__.py`). Antes: si el modelo manda solo "viernes" y yo escribí "viernes 16", el código completa el número con mi mensaje (`completar_dia`), en agenda y recordatorios; `/cal` sugiere todos los comandos que empiezan así. Antes: atajos de edición como en Windows (`echo/teclas.py`): `→` acepta la sugerencia palabra a palabra y `Ctrl+→` entera; `Ctrl+←/→`, `Ctrl+Retroceso/Supr`, `Ctrl+A`, `Ctrl+C/X/V` con selección y `Ctrl+Z/Y`. Antes: fechas habladas en agenda y recordatorios ("viernes 16", "el 16", "16 de octubre"): antes no se entendían y el modelo preguntaba "¿qué día es?" en bucle. Antes: Echo abre Ollama si está cerrado (en segundo plano, sin hacerme esperar) y lo cierra al salir solo si lo abrió él (`echo/servidor.py`); el modelo se precarga mientras escribo (barra: `cargando…`); con Ollama cerrado sale el aviso claro en vez de un error genérico. Antes: conversaciones: `/save [nombre]`, `/load [nombre]` (sin nombre, la lista; pregunta si hay algo sin guardar) y `/export [nombre]` a `.md` en `Documentos/Echo/`. Guardan el historial entero, herramientas incluidas (`echo/conversaciones.py` + `echo/comandos_conversaciones.py`). Antes: arreglo del portapapeles: lo leído se enseña siempre tal cual en un panel (lo pinta el código con `mostrar_al_usuario()`, no el modelo) y la herramienta le recuerda al modelo mi petición (`peticion_del_usuario()`). Antes: portapapeles: `leer_portapapeles`, `copiar_al_portapapeles` (solo si lo pido) y `/copy`, con la API de Windows por `ctypes`, sin librerías. Antes: Tab acepta la opción marcada del menú. Antes: adjuntar archivos con `@ruta` (Tab completa carpetas y nombres, con comillas si hay espacios; hasta 6000 caracteres, mismas reglas de seguridad que `leer_archivo`). Antes: archivos: `buscar_archivos`, `leer_archivo` (por partes) y `ver_carpeta`, solo lectura en Documentos, Escritorio y Descargas, sin entrar nunca en la carpeta de Echo ni en secretos; el cerebro recorta el historial por tamaño (`historial_caracteres`). Antes: calculadora (`calcular`, con `ast`, sin `eval`) y conversiones de unidades y monedas (`convertir`, Frankfurter), más los comandos `/calc` y `/convert`. Antes: comandos directos `/calendar`, `/reminders`, `/notes` y `/weather` (tablas al instante, sin modelo) y todos los comandos pasados a inglés (los nombres antiguos en español siguen funcionando con un aviso). Antes: Fase 3: consola con `rich` + `prompt_toolkit` (temas, bienvenida con atajos, paneles con markdown, comandos `/` con Tab, historial, barra con recordatorios y próximo evento de la agenda), personalidad adaptada a texto, liberar la gráfica al salir, errores que no cierran Echo (`logs/errores.log`) y atajo `Ctrl+Alt+Shift+E` para abrirlo. Además: la agenda sin periodo mira 7 días y las confirmaciones solo las hace el código. Antes: cambio de rumbo a solo texto: la voz se archivó en la rama `archivo/voz`, se desinstalaron sus librerías y se borró `models/`; se rescataron `apagar_echo` ("apágate") y el arreglo del nombre de los temporizadores. Antes: borrar recordatorios y eventos por nombre; el modelo resume siempre lo que ha hecho con herramientas (`v0.2.1`). Antes: notas rápidas; "Listo cuando" de la Fase 2 probado tal cual con Spotify ("abre Spotify y dime qué tiempo hace mañana"). Antes: agenda y `echo/fechas.py`; temporizadores y recordatorios; contexto ampliado a 8192; Spotify con la API oficial; música y volumen (`tools/media.py`); cerrar programas sin confirmación salvo para forzar, y el tiempo con Open-Meteo. Probado el "Listo cuando" de la Fase 2 con Steam en vez de Spotify: "abre Steam y dime qué tiempo hace mañana" funciona
- **Siguiente paso:** Fase 7, paso 2 (interfaz en los dos idiomas). Repositorio publicado en GitHub (`marcoslgl/Echo`): el push lo hago yo. Usar Echo en el día a día y arreglar lo que falle; cuando todo funcione de verdad, `v1.0.0`. Ideas pendientes: que Echo detecte cuando el modelo promete usar una herramienta sin llamarla; vigilar el contexto con 39 herramientas

## 9. Notas y problemas encontrados

_(Ir apuntando aquí errores, soluciones y cosas a recordar.)_

- **Python:** `py` abre la 3.14 por defecto. Para el entorno virtual usar siempre la 3.12 (`py -3.12 -m venv .venv`), porque algunas librerías de voz pueden no soportar aún la 3.14.
- **VRAM:** Windows muestra 4 GB para la RTX 4060, pero tiene 8 GB. Para ver el dato real: `nvidia-smi`.
- **Ollama:** no hace falta iniciar sesión en la app; basta con "continuar en local". Tras instalarlo hay que reiniciar VS Code para que la terminal encuentre `ollama`.
- **Primera respuesta lenta:** la primera petición tarda (carga el modelo en la GPU); las siguientes ~1 s. Ollama lo descarga de la GPU tras 5 min sin uso.
- **El modelo se equivoca con datos concretos** (dijo que Madrid va 2 h por delante de Londres; es 1 h). Por eso la hora, el tiempo, etc. irán siempre por herramientas.
- **Activar el entorno en PowerShell:** `.venv\Scripts\Activate.ps1`. Si da error de permisos: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.
- **PowerShell 5.1 y UTF-8:** `Set-Content -Encoding utf8` añade un BOM invisible al principio del archivo, y eso puede romper herramientas (p. ej. el hook de Conventional Commits). Para escribir archivos de texto, mejor el editor o Bash.
- **Qwen3 y el modo *thinking*:** por defecto Qwen3 "piensa" antes de responder (más lento). En `brain.py` lo desactivamos con `think=False`.
- **El modelo no siempre obedece el system prompt:** a veces acaba con una pregunta o cuela un emoji.
- **Herramientas y docstrings:** la librería `ollama` convierte la función en la descripción que ve el modelo a partir del docstring (primera línea + sección `Args:`). Ojo: marca como obligatorios incluso los parámetros con valor por defecto.
- **Ruff y `noqa`:** ruff borra los `# noqa` de reglas que no están activadas; las explicaciones van en comentarios normales.
- **El modelo no sabe qué día es:** sin la fecha en el system prompt, asume el año de sus datos de entrenamiento (buscaba "Mundial 2022" en 2026). Por eso `brain.py` añade la fecha de hoy (solo la fecha, para que el inicio del prompt no cambie cada minuto).
- **Alucinaciones con herramientas:** si los resultados no traen el dato, el modelo tiende a rellenarlo de memoria (se inventó la final del Mundial 2026 copiando la de 2022). Mitigado con una regla en el system prompt y docstrings que dicen cuándo usar cada búsqueda. Comprobar siempre las respuestas con datos concretos.
- **Cerrar programas en Windows:** el nombre del proceso no siempre coincide con el del programa (VS Code = `Code.exe`, calculadora = `CalculatorApp.exe`). `cerrar.py` lee a qué apunta cada `.lnk` con PowerShell (`WScript.Shell`) y compara con `psutil`. Discord, Steam, etc. se esconden junto al reloj en vez de cerrarse con la X.
- **Barras invertidas en scripts:** al escribir rutas de Windows desde bash + Python, `\a` se convirtió en un carácter invisible. Para editar texto con rutas, usar un script en archivo o el editor.
- **Música en Windows (SMTC):** el panel multimedia de Windows (`winrt-Windows.Media.Control`) da título, artista, estado y posición de cualquier reproductor. Para repetir se pasa el número del modo (0 no, 1 canción, 2 lista) y así no hace falta el paquete `winrt-Windows.Media`.
- **"Anterior" en Spotify:** si la canción lleva más de ~3 s, la primera pulsación solo la reinicia. `media.py` mira la posición y pulsa dos veces si hace falta.
- **Teclas de volumen:** cada pulsación cambia un 2 %. Subir el volumen siempre quita el silencio (truco para silenciar/activar sin saber el estado). Si se pulsan varias teclas muy seguidas, Windows se salta alguna: hace falta una pausa entre ellas.
- **Contexto de Ollama:** usa 4096 tokens por defecto, y solo la personalidad + 17 herramientas ocupan ~2700. Al llenarse, Ollama recorta por el principio y se perdía la personalidad (empezaba a usar emojis, listas...). Ahora `cerebro.contexto: 8192` (`num_ctx`): cabe entero en la GPU (6,2 GB). Con 12288 ya no cabe y pasa en parte a la CPU.
- **Spotify, modo desarrollo (cambios de febrero de 2026):** dueño con Premium, máx. 5 usuarios, búsqueda con máximo 10 resultados y varios endpoints retirados. `market="from_token"` en la búsqueda da 403 "Insufficient client scope" (necesitaría `user-read-private`): se quita y Spotify usa el país de la cuenta igualmente.
- **Spotify en Windows:** `start_playback(uris=[canción])` no suena en la app de la Store; se pone la canción dentro de su álbum (`context_uri` + `offset`). La app del PC no aparece en `devices()` hasta que está abierta: `spotify.py` la abre y espera, y nunca elige un móvil inactivo.
- **Lanzar Echo en Windows:** un `.bat` hace que Ctrl+C pregunte "¿Desea terminar el trabajo por lotes?". Por eso el acceso directo del escritorio apunta directamente a `.venv\Scripts\python.exe main.py` (iniciar en la carpeta del proyecto) y se quitó `iniciar_echo.bat`.
- **Parámetros que el modelo omite:** si un parámetro vale 0 o vacío, el modelo a veces no lo manda y Python falla ("missing required argument"). Toda herramienta debe tener valores por defecto en los parámetros opcionales.
- **Fechas relativas:** el modelo calcula mal "el lunes" (puso sábado 10 en vez de lunes 5). `crear_recordatorio` recibe el día con palabras ("lunes", "mañana"...) y la fecha la calcula el código. Ojo: quitar tildes no toca la ñ ("mañana").
- **Emojis y listas:** incluso viendo todo el system prompt, Qwen3 8B a veces los usa. Las listas y tablas se permiten desde la Fase 3. Los emojis no: la personalidad dice "sin emojis" y, como se la salta igual ("¡Éxito en tu examen! 🚀"), `brain.py` los quita de cada trozo de la respuesta antes de enseñarla y de guardarla en el historial (si ve los suyos de antes, los sigue poniendo). Deja ✓ ✗, °, € y flechas. Ojo al escribir la expresión regular desde Claude: los códigos de 4 cifras (barra, u minúscula y 4 cifras) llegan al archivo convertidos en el carácter, y dos son invisibles; con U mayúscula y 8 cifras llegan tal cual.
- **Borrar por número es peligroso:** al pedir "borra la nota del wifi" el modelo mandó el número de otra nota (lo paró la confirmación, que muestra el título). Notas, agenda y recordatorios se borran por nombre: si hay varios parecidos, la herramienta no borra nada y el modelo pregunta cuál. Las listas ya no muestran números.
- **El tiempo de "mañana":** si el modelo pedía 1 día de pronóstico, contaba el de hoy como si fuera el de mañana. `consultar_tiempo` da siempre al menos 3 días.
- **Spotify como programa:** la app de la Store no tiene acceso directo; para abrirla/cerrarla está en `aplicaciones` de mi `config.local.yaml` como `"spotify:"`.
- **Varias herramientas a la vez:** cuando el modelo pedía dos herramientas en la misma ronda, respondía solo "¿Hay algo más...?" sin decir qué había hecho. Arreglado con una regla en el system prompt: después de usar herramientas, decir siempre qué se ha hecho.
- **El modelo se inventa datos de los parámetros:** horas ("09:00", "00:00") cuando no las digo y ciudades ("Madrid"). Remedios: decirlo en el docstring, tratar "00:00" como sin hora y meter mi ciudad en el docstring del tiempo al arrancar (sin escribirla en el código).
- **Voz (descartada, rama `archivo/voz`):** Whisper `small` en CPU tardaba ~2 s por frase pero entendía mal los nombres propios ("Hoke" → "joque") y cortaba el principio si hablaba enseguida; `large-v3-turbo` acertaba algo más pero tardaba ~7 s en CPU. Piper sonaba bien y era rápido (~0,4 s). Si `winrt` se carga antes que `onnxruntime`, Python se cierra de golpe (segmentation fault).
- **Abrir Echo con el teclado:** el acceso directo `Echo.lnk` del escritorio tiene la tecla de método abreviado `Ctrl+Alt+Shift+E` (se pone en Propiedades o con `WScript.Shell`, propiedad `Hotkey`). Windows solo la respeta en accesos directos del escritorio o del menú Inicio. `Ctrl+Alt+letra` no conviene: en teclado español equivale a `AltGr` (`AltGr+E` = €). Si el acceso directo se borra y se restaura desde la Papelera, el atajo deja de ir (ni cambiándolo en Propiedades): el Explorador lo suelta y no lo vuelve a registrar. Se arregla reiniciando el Explorador (Administrador de tareas → Explorador de Windows → Reiniciar). Para comprobarlo: `RegisterHotKey` de `user32` falla si el atajo está ocupado (por el Explorador, si funciona) y funciona si está libre.
- **rich y los estilos con nombre:** `"bold acento"` funciona dentro de corchetes (`[bold acento]...[/]`) pero falla como estilo suelto (`header_style=`, `style=`): lanza `MissingStyle` y cerraba Echo. Por eso el tema define estilos ya combinados (`titulo`, `tecla`).
- **Un error no debe cerrar la ventana:** con el acceso directo, si Python falla la ventana se cierra y no se ve nada. `main.py` captura los errores, los muestra y guarda el detalle en `logs/errores.log`.
- **El modelo pide confirmación por su cuenta:** si el docstring dice "pide confirmación automáticamente", el modelo pregunta "¿seguro?" por escrito en vez de llamar a la herramienta y entra en bucle. Los docstrings dicen "llámala directamente" y la personalidad prohíbe confirmar por escrito.
- **Parámetros vacíos:** el modelo rellena con algo un parámetro que debería ir vacío (ponía "hoy" en la agenda). Funciona mejor darle un valor explícito para ese caso ("próximos días").
- **Calculadora segura:** nunca `eval()` (ejecutaría cualquier código). `calculadora.py` recorre el árbol de `ast` y solo acepta números, operaciones y funciones de una lista; limita exponentes y factoriales para que `9^9^9^9` no cuelgue Echo. Python no convierte a texto enteros de más de 4300 cifras: se capturan como "demasiado grande".
- **Frankfurter y `urllib`:** responde 403 a las peticiones con el `User-Agent` por defecto de Python (`Python-urllib`). Hay que mandar uno propio (`Echo`).
- **Contexto lleno de herramientas:** con 30 herramientas, personalidad + descripciones ocupan ~4900 de los 8192 tokens. Con más herramientas habrá que acortar descripciones o subir `cerebro.contexto` (con 12288 ya no cabe entero en la GPU).
- **Leer archivos sin llenar el contexto:** a 10240 tokens el modelo ya no cabe entero en la GPU (92 %), así que se queda en 8192. Por eso `leer_archivo` da partes de 3000 caracteres y el cerebro recorta turnos antiguos cuando el historial pasa de `historial_caracteres` (7000); si no, Ollama recortaría él solo por el principio y se perdería la personalidad. Con archivos el prompt ronda los 6500 tokens.
- **Carpetas prohibidas, solo por debajo de la permitida:** comprobar `.ssh`, `appdata`... en la ruta entera bloqueaba carpetas permitidas que viven dentro de `AppData`. Se comprueba solo la parte de la ruta que hay por debajo de la carpeta permitida.
- **El modelo inventa nombres de archivo:** pasa `ensayo_IA` o "factura de la luz". La búsqueda va por palabras (sin "de", "la"...) y trata `_`, `-` y `.` como espacios. Hay que decirle en la personalidad que SÍ puede leer archivos, o responde "no tengo acceso".
- **pypdf escribe avisos** ("EOF marker not found") que salen en medio de la consola: se silencian con `logging.getLogger("pypdf").setLevel(logging.ERROR)`.
- **Tab en prompt_toolkit:** por defecto pasa a la siguiente opción del menú (como ↓), y no había forma de "aceptar" una carpeta y seguir. `consola.py` cambia Tab (solo con el menú abierto) para aplicar la opción marcada y, si es carpeta, volver a abrir el menú.
- **`@` en el texto:** solo cuenta como adjunto al principio o tras un espacio (así `juan@gmail.com` no lo es), y la puntuación del final no es parte de la ruta (`¿qué pone en @notas.md?` → `notas.md`). Para que el completado de prompt_toolkit funcione con espacios, la ruta va entre comillas: `@"Escritorio/factura luz.docx"`.
- **Portapapeles con ctypes:** hay que declarar `argtypes` y `restype` de cada función de Windows; si no, en 64 bits los punteros se cortan a 32 bits y falla. La memoria que se da con `SetClipboardData` pasa a ser de Windows (no se libera), salvo si la rechaza. Si otro programa tiene abierto el portapapeles, se reintenta unas veces.
- **El modelo y el portapapeles:** sin una regla en la personalidad, a "resume lo que tengo copiado" respondía sin leerlo y se inventaba el texto ("¿Qué hora es?", sacado de las descripciones de herramientas). También guardaba traducciones en el portapapeles sin enseñarlas: copiar solo si se pide expresamente. Y la indicación de qué hacer con el texto funciona mejor DESPUÉS del texto que antes.
- **Enseñar un texto tal cual:** a "¿qué tengo en el portapapeles?" el modelo a menudo daba un resumen en vez del texto. Probé un parámetro `mostrar` para que el modelo eligiera entre "ver" y "hacer algo", pero lo elegía mal (mostrar al pedir "resume", no mostrar en "qué hay en el portapapeles"). Lo fiable: el código enseña siempre lo leído en un panel (`mostrar_al_usuario()`, como `preguntar_al_usuario()`), y el modelo solo comenta. Una frase fija como "responde solo: «Esto es lo que tienes copiado»" tampoco sirve: la usaba también al pedir traducir. Y tras leer un texto, el modelo olvidaba la petición (describía en vez de corregir): repetirla al final del resultado (`peticion_del_usuario()`) lo arregla.
- **Guardar el historial en JSON:** los mensajes del modelo son objetos `Message` de la librería `ollama` (no diccionarios): se pasan a diccionario con `model_dump(exclude_none=True)`. Al cargarlos, el cliente de `ollama` acepta los diccionarios tal cual, también los `tool_calls`. Se escribe primero a un `.tmp` y luego se renombra, para no dejar a medias una conversación guardada si algo falla.
- **Ollama cerrado y `stream=True`:** sin stream, la librería `ollama` convierte el fallo de conexión en `ConnectionError`; con stream llega el error crudo de `httpx` (`ConnectError`, WinError 10061) y Echo daba un "Algo ha fallado" genérico. `brain.py` lo traduce a `ConnectionError` para que salga el aviso de "¿Está abierto Ollama?".
- **Abrir Ollama desde Echo:** `ollama serve` escucha en el puerto al momento, pero tarda ~15 s en contestar (busca la tarjeta gráfica) y otros ~14 s en cargar el modelo. Por eso se hace en un hilo aparte y se puede escribir mientras: las peticiones esperan a que esté listo. Para saber si está abierto no se le pregunta (con Ollama cerrado, Windows tarda ~4 s en rendirse con la conexión rechazada): se mira con `psutil` si algo escucha en el puerto 11434. Al cerrar, primero se descarga el modelo (`keep_alive=0`) y luego se termina el proceso: no queda nada abierto.
- **Fechas como las decimos:** el modelo pasa el día tal cual ("viernes 16", "16 de octubre") y `calcular_dia` solo entendía "lunes", "15/10" o "2026-10-15". La herramienta respondía "Pregunta al usuario qué día es" y el modelo preguntaba en bucle aunque se lo dijera. Ahora `fechas.py` entiende esas formas (manda el número; el nombre del día se ignora), y si aun así no entiende el día, el mensaje le dice al modelo que reintente con `DD/MM` en vez de preguntarme. Pero el modelo a veces se come el número y manda solo "viernes" (3 de 5 veces con "el viernes 16 tengo..."), y eso es el próximo viernes (el 9): `completar_dia` busca en mi mensaje (`peticion_del_usuario()`) ese día de la semana con un número detrás y lo usa.
- **Teclas de edición en prompt_toolkit:** trae atajos de Emacs (`Ctrl+A` = principio de línea, `Ctrl+Z` escribe un carácter, `Ctrl+→` va al final de la palabra). `echo/teclas.py` los cambia por los de Windows; van después de los de `consola.py` en `merge_key_bindings` para mandar si coinciden (así `Ctrl+C` con selección copia). Trampas: `Retroceso` y `Ctrl+Retroceso` llegan como la misma tecla (`c-h`) y solo cambia el carácter (`` o ``), al revés en Windows Terminal (modo VT) que en la consola clásica; la terminal de VS Code manda `Ctrl+W`. Y cada atajo guarda antes un punto de deshacer que vacía la lista de rehacer: `Ctrl+Z`/`Ctrl+Y` llevan `save_before=False`.
- **Borrar cuando hay varios iguales:** con varias coincidencias, la herramienta no borraba y pedía al modelo que preguntara cuál; con dos copias idénticas no había forma de elegir y el modelo se inventaba excusas ("el sistema no permite..."). Ahora: copias idénticas → borra una (con confirmación); `todos=true` → borra todas con una sola confirmación que las enumera; si son distintas, el mensaje le recuerda al modelo que existe `todos`. Y buscar "exámenes" no encontraba "Examen de física": `coincide()` compara por palabras y prueba el singular.
- **Borrar por fecha:** a "quita las citas del 16 de octubre" el modelo manda `texto="16 de octubre"`, que no está en ningún título. Si el texto no encaja con ningún nombre, `borrar_evento` busca una fecha dentro (`separar_fecha()`) y filtra por ese día (y por las palabras que queden, si dicen algo). Primero el nombre y luego la fecha, para que "Examen tema 3" no se lea como el día 3. Además el modelo no siempre marca `todos=true` con "las citas": `pide_varios()` mira si mi mensaje habla en plural. La confirmación enumera siempre lo que va a borrar.
- **Confirmaciones e Intro vacío:** un Intro pulsado de más contestaba "no" y cancelaba lo que había pedido. Ahora una respuesta vacía vuelve a preguntar; sigue sin hacerse nada hasta un "sí".
- **Datos desactualizados:** a "¿qué país ganó el último mundial?" respondía Catar 2022 de memoria y, al corregirle, discutía. Qwen3 sabe hasta 2024 y no busca lo que cree saber. Arreglos: regla en la personalidad (lo que haya podido cambiar, buscarlo antes de responder; si le corrijo, buscar en vez de discutir) y recordatorio al final del system prompt, junto a la fecha. Aun buscando, "último mundial" sin año devuelve páginas de 2022: `web.py` añade el año en curso a las búsquedas con "último", "actual" o "reciente". Y DuckDuckGo a veces lanza "No results found" y a la siguiente funciona: se reintenta 3 veces, y si falla se le dice al modelo que la búsqueda ha fallado (no que no hay nada).
- **RAG: qué se aprendió montándolo.** Los vectores de Ollama vienen normalizados, así que el parecido es el producto escalar. Con mis apuntes, lo relacionado da 0,40–0,82 y lo que no tiene nada que ver ("receta de tortilla") < 0,26: umbral 0,35. `qwen3-embedding` busca mejor si la pregunta lleva delante `Instruct: ... Query: ` (los documentos no). Siempre el mismo `num_ctx` (2048): si cambia, Ollama recarga el modelo. Cabe en la gráfica junto a `qwen3:8b` (2,1 + 6,2 GB) y el chat sigue respondiendo en 0,5 s. Un cliente de Ollama nuevo por búsqueda tardaba 2,3 s (en Windows, `localhost` prueba antes IPv6): se reutiliza siempre el mismo y baja a 0,09 s. Algunos PDF salen con una palabra por línea: si pasa en más del 60 % de las líneas, se junta el texto. Archivos repetidos en dos carpetas: se quitan los fragmentos idénticos. Si cambia cómo se trocea, se sube `VERSION` (`PRAGMA user_version`) y se reindexa todo solo.
- **El modelo y el RAG:** con "¿cuándo son los exámenes?" o "¿qué horario tengo el jueves?" iba solo a la agenda. Si la agenda no encuentra nada, su respuesta le sugiere probar `buscar_en_documentos`. Con los fragmentos, el prompt llega a ~7300 de 8192 tokens. Con la memoria (38 herramientas) llegaba a ~7700 y no quedaba sitio para respuestas largas: el RAG pasa 3 fragmentos en vez de 4 (~7400). **Para añadir más herramientas habrá que acortar descripciones.**
- **Memoria: lo que no funcionó.** (1) Dejar que el modelo guarde con `recordar`: la mitad de las veces decía "lo recuerdo" sin llamar a la herramienta, y adornaba el dato ("un torneo importante"). Ahora, si el mensaje empieza por "recuerda que...", lo guarda el código con mis palabras. (2) Meter los recuerdos como mensaje `system` aparte: la plantilla de Qwen3 en Ollama junta todos los `system` al principio (rompe el reaprovechamiento del prompt y confundía al modelo). Van al final de mi mensaje, en la copia que se envía. (3) Notas con "responde sin buscar" o "es lo ÚNICO que sabes": el modelo dejaba de usar herramientas para todo (el tiempo, de memoria). La nota solo habla de los datos sobre mí. (4) Sin nota cuando no hay recuerdos, a "¿qué sabes de mí?" se inventaba una vida entera (edad, ciudad...): siempre va una nota, aunque sea "no recuerdas nada". (5) El parecido no basta para saber si un dato corrige a otro ("mi hermana/mi madre se llama Ana" 0,85 > una corrección de verdad 0,79): a partir de 0,75 se me pregunta. (6) Si el código guarda por su cuenta, el historial queda con turnos sin herramientas y el modelo los imita (tras dos "recuerda que" respondía el tiempo de memoria, 1 de 4): se apunta en el historial como una llamada a `recordar` con su resultado.
- **`suppress(Exception)` esconde fallos de programación:** al cambiar lo que devuelve `notas()`, el cerebro fallaba al desempaquetarlo, el error se tragaba y la prueba "funcionaba"... sin memoria. Comprobar siempre que lo que se prueba está de verdad en juego.
- **Choque de nombres:** `Cerebro` ya tenía `self.contexto` (el `num_ctx`); llamar igual a la función de notas lo pisó y Ollama recibía una función como tamaño de contexto.
- **Datos de práctica en el RAG:** los laboratorios traen ~1000 archivos `evento_XXXX.txt` de pocas palabras. No daban fragmentos (no ensuciaban las búsquedas), pero `/docs` sacaba 1000 filas y recorrerlos (comprobar permisos de cada uno) añadía 0,7 s a cada búsqueda. `documentos.excluir` hace que `archivos.recorrer()` ni entre en esas carpetas (0,11 s) y `/docs` resume los que no tienen texto. Los archivos cortos ya no se marcan como "PDF escaneado" sino como "demasiado corto".
- **Google Calendar: por qué Apps Script y no OAuth.** Con Google Cloud y OAuth: la consola pedía tarjeta (era la "prueba gratuita"; se esquiva entrando directo a crear proyecto). Luego, una app en modo "Prueba" bloquea a quien no esté en "Usuarios de prueba" (403 access_denied) y retira el permiso cada 7 días; publicarla exige página web y política de privacidad. Con Google Apps Script (implementado como aplicación web, "Ejecutar como: yo", acceso "Cualquier usuario", protegido con una clave en las propiedades del script) no hace falta nada de eso y el permiso no caduca. Google responde a la petición POST con una redirección 302 a otra dirección, donde está la respuesta: `urllib` la sigue sola (pasa a GET). Si se cambia el script, hay que publicar una versión nueva de la implementación.
- **Sincronizar sin perder nada:** la agenda la tocan a la vez las herramientas y el hilo que sincroniza cada 5 minutos. Un `RLock` evita que la sincronización pise un evento recién apuntado, y el hilo lo intenta sin esperar (`acquire(blocking=False)`): si alguien está esperando mi "sí" para borrar, ya sincronizará luego. `agenda.json` se escribe a un `.tmp` y se renombra, para que la barra nunca lea el archivo a medias. Sin internet: apuntar funciona (se sube luego, sin `google_id` = pendiente); borrar no hace nada hasta poder borrarlo también en Google.
- **Abrir archivos es ejecutarlos:** en Windows, `os.startfile` de un `.py`, `.bat`, `.exe` o `.lnk` los ejecuta. `abrir_archivo` solo abre carpetas y tipos de una lista blanca (documentos, imágenes, audio y vídeo; sin `.docm`/`.xlsm`, que llevan macros).
- **Limpiar el historial de git:** `git filter-repo --replace-text` (textos concretos en todos los commits) y `--mailmap` (autores), sobre todas las ramas y etiquetas a la vez. Cambian los identificadores de los commits y quita los que se quedan vacíos. Antes, copia completa con `git clone --mirror` fuera del proyecto. Para buscar claves en todo el historial vale el gitleaks del propio pre-commit (`~/.cache/pre-commit/.../gitleaks.exe git --log-opts=--all`).
- **El modelo promete y no hace:** a "dime qué hay en BigDataAp" respondió de memoria ("es un archivo que posiblemente...") y "utilizaré la función leer_archivo, ¿quieres que lo haga?" sin llamarla. Con preguntas sobre el contenido ("según mis apuntes, ¿qué es HDFS?") sí usa el RAG y cita el archivo.
