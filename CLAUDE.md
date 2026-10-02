# ECHO – Asistente personal por voz

> Archivo de contexto del proyecto. Sirve para retomar el trabajo en cualquier momento y para que la IA que me ayude a programar (Claude en VS Code) sepa qué estamos haciendo, qué decisiones hemos tomado y en qué punto vamos.

---

## 1. Objetivo

Construir **Echo**, un asistente personal por voz para mi ordenador, inspirado en el Jarvis de Iron Man:

- Está siempre escuchando en segundo plano y se activa al decir **"Hey Echo"**.
- Entiende lo que le digo en **español**, decide qué hacer y lo hace (abrir programas, buscar en internet, controlar la música, decirme el tiempo, crear recordatorios...).
- Me responde **hablando**, con voz natural.
- Es un proyecto **personal, para aprender y para usarlo yo**, no para venderlo.

### Requisitos clave

- **100 % gratis.** Nada de APIs de pago ni suscripciones nuevas.
- **Local y privado** siempre que se pueda: mi voz y mis datos no salen del ordenador.
- **Por fases:** tener algo funcionando pronto e ir ampliando.
- **Seguro:** nunca hace acciones peligrosas (borrar archivos, ejecutar comandos del sistema, enviar mensajes) sin pedirme confirmación.
- **Bajo mi control:** puedo pausarlo (deja de escuchar) o apagarlo del todo (no consume nada) con atajos de teclado que no choquen con los del sistema.
- **Privado también en git:** mis datos personales se quedan solo en local. Al repositorio nunca se sube nada personal ni nada que pueda comprometerme.
- **Bien documentado y versionado:** README siempre al día y commits limpios con Conventional Commits.

---

## 2. Decisiones técnicas (stack)

| Pieza | Herramienta elegida | Por qué |
|---|---|---|
| Lenguaje | **Python 3.11+** | Todas las librerías de voz e IA están en Python. |
| Cerebro (LLM) | **Ollama** + modelo **Qwen3** (`qwen3:8b`, o `qwen3:4b` si el ordenador va justo) | Gratis, local, buen español y soporta *tool calling* (que el modelo pueda usar herramientas). |
| Oído (voz → texto) | **faster-whisper** (modelo `small`; `medium` si el PC aguanta) | Versión rápida de Whisper, muy buena en español, local. |
| Activación | **openWakeWord** (entrenaremos un modelo propio de "hey echo") | Gratis, local, consume muy poco. Permite entrenar palabras propias con voces sintéticas. |
| Voz (texto → voz) | **Piper TTS** con voz española (p. ej. `es_ES-davefx-medium`) | Gratis, local, rápido y suena bastante natural. |
| Audio | **sounddevice** + **numpy** | Grabar y reproducir audio. |
| Búsquedas web | **ddgs** (DuckDuckGo) | Gratis y sin API key. |
| Spotify | **spotipy** + **python-dotenv** (API oficial, PKCE) | Gratis con mi Premium; Client ID en `.env`, permiso en `data/`. |
| Tiempo meteorológico | **Open-Meteo** | Gratis y sin API key. |
| Info del sistema | **psutil** | CPU, RAM, batería, etc. |
| Atajos de teclado globales | **pynput** | Funciona en Windows, Mac y Linux (X11) sin permisos de administrador. |
| Icono en la barra de tareas | **pystray** + **Pillow** | Ver de un vistazo si Echo escucha, está en pausa o apagado, y controlarlo con el ratón. |
| Configuración | **config.yaml** + **config.local.yaml** | `config.yaml` (sí se sube) tiene los valores por defecto sin datos personales; `config.local.yaml` (no se sube) tiene mis datos: ciudad, nombre, preferencias. |
| Secretos | **.env** (no se sube) + **.env.example** (sí se sube, vacío) | Por si algún día hace falta alguna clave. |
| Control de versiones | **git** + **pre-commit** | Revisa cada commit antes de crearlo: secretos, archivos grandes, formato del código y del mensaje. |
| Calidad del código | **ruff** | Linter y formateador de Python, rápido y gratis. |

### Reparto de papeles con Claude

- **Claude (mi suscripción)** = el **programador** que me ayuda a construir Echo desde VS Code. Ojo: la suscripción de Claude no incluye la API, así que Claude no puede ser el cerebro de Echo gratis.
- **Qwen3 en Ollama** = el **cerebro** de Echo cuando está funcionando. Gratis e ilimitado.
- **Opción futura (no obligatoria):** si el modelo local se queda corto, añadir como respaldo una API con capa gratuita (por ejemplo Gemini o Groq). Sus límites gratuitos cambian, así que sería un extra, nunca una dependencia.

### Requisitos de hardware orientativos

- `qwen3:4b`: unos 8 GB de RAM. Funciona en casi cualquier ordenador moderno.
- `qwen3:8b`: unos 16 GB de RAM, o una tarjeta gráfica con 8 GB o más. Bastante más listo.
- Con tarjeta gráfica NVIDIA todo irá mucho más rápido (Whisper y Ollama la aprovechan).

---

## 3. Arquitectura

```
 [Micrófono]
      │
      ▼
 ┌──────────────┐    "Hey Echo"    ┌──────────────┐
 │ openWakeWord │ ───────────────▶ │  Grabación   │  (graba hasta que dejo de hablar)
 └──────────────┘                  └──────┬───────┘
                                          ▼
                                  ┌───────────────┐
                                  │ faster-whisper│  voz → texto
                                  └──────┬────────┘
                                         ▼
                                  ┌───────────────┐   llama a herramientas   ┌──────────────┐
                                  │ Cerebro (LLM) │ ◀──────────────────────▶ │ Herramientas │
                                  │ Ollama/Qwen3  │                          │ (tools/)     │
                                  └──────┬────────┘                          └──────────────┘
                                         ▼
                                  ┌───────────────┐
                                  │   Piper TTS   │  texto → voz
                                  └──────┬────────┘
                                         ▼
                                    [Altavoces]
```

**Idea clave:** el cerebro no ejecuta nada directamente. Recibe una lista de herramientas (funciones de Python con su descripción) y decide cuál usar y con qué parámetros. Nuestro código ejecuta la herramienta, le devuelve el resultado al cerebro y este redacta la respuesta final.

### 3.1 Estados y controles

Echo tiene tres estados:

| Estado | Qué hace | Consumo |
|---|---|---|
| 🟢 **Escuchando** | Micrófono abierto esperando "Hey Echo". | Bajo (solo la detección de la palabra de activación) más el modelo cargado en memoria. |
| ⏸️ **En pausa** | Micrófono **cerrado de verdad** (el indicador de micrófono del sistema se apaga). Sigue abierto solo para poder reanudarlo al instante. | Casi nulo. Además se descarga el modelo de la memoria (ver abajo). |
| ⚫ **Apagado** | El programa se cierra por completo. | Cero. |

**Atajos de teclado** (configurables en `config.yaml`):

| Acción | Windows / Linux | Mac |
|---|---|---|
| Pausar / reanudar la escucha | `Ctrl + Alt + Shift + M` | `Ctrl + Option + Cmd + M` |
| Hablar sin decir "Hey Echo" (pulsar y mantener) | `Ctrl + Alt + Shift + Espacio` | `Ctrl + Option + Cmd + Espacio` |
| Apagar Echo por completo | `Ctrl + Alt + Shift + Q` **pulsado dos veces seguidas** (para no apagarlo sin querer) | `Ctrl + Option + Cmd + Q` dos veces |
| Encender Echo | `Ctrl + Alt + Shift + E` | `Ctrl + Option + Cmd + E` |

Se usan combinaciones de tres modificadores porque los sistemas operativos y los programas habituales casi nunca las usan. Aun así, al arrancar, Echo debe comprobar que puede registrar cada atajo y avisar si alguno falla, para cambiarlo en la configuración.

**Detalles importantes:**

- **Encender cuando está apagado:** si Echo está cerrado no puede escuchar el teclado, así que el atajo de encendido se crea **en el propio sistema operativo** (sin ningún programa extra en segundo plano): en Windows, un acceso directo con "Tecla de método abreviado"; en Mac, con la app Atajos; en Linux, en los atajos de teclado del escritorio. El README debe explicar cómo hacerlo en cada sistema.
- **Liberar memoria:** Ollama mantiene el modelo cargado unos minutos después de usarlo. Al pausar o apagar, Echo debe pedirle que lo descargue al momento (`keep_alive=0`) para liberar RAM y tarjeta gráfica. Al reanudar se vuelve a cargar (tarda unos segundos).
- **Órdenes de voz equivalentes:** "Echo, deja de escuchar" (pausa) y "Echo, apágate" (apagado, con confirmación). Para reanudar desde la pausa hay que usar el atajo o el icono, porque en pausa el micrófono está cerrado.
- **Aviso al cambiar de estado:** un sonido corto y distinto para pausar, reanudar y apagar, y el icono de la barra de tareas cambia de color.
- **Control desde la terminal:** comandos `python main.py --pausar`, `--reanudar` y `--apagar` que hablan con la instancia en marcha (por un socket local). Sirven como alternativa si los atajos globales no funcionan, por ejemplo en Linux con Wayland o en Mac si no se han dado los permisos de accesibilidad: en ese caso se asignan esos comandos a atajos del sistema.
- **Una sola instancia:** si Echo ya está en marcha y se intenta abrir otra vez, la segunda se cierra y avisa.

---

## 4. Estructura de carpetas

```
echo/
├── CLAUDE.md                  ← este archivo
├── README.md                  ← documentación del proyecto
├── CHANGELOG.md               ← cambios por versión
├── requirements.txt
├── .gitignore                 ← lo que NUNCA se sube
├── .gitattributes             ← finales de línea consistentes
├── .pre-commit-config.yaml    ← comprobaciones automáticas de cada commit
├── .env.example               ← plantilla de secretos (vacía)
├── config.yaml                ← ajustes por defecto, sin datos personales
├── config.local.yaml          ← mis ajustes personales (NO se sube)
├── main.py                    ← punto de entrada
├── echo/
│   ├── __init__.py
│   ├── config.py          ← carga config.yaml + config.local.yaml
│   ├── brain.py           ← conexión con Ollama, historial y bucle de herramientas
│   ├── notificar.py       ← sonido y notificación de Windows para los avisos
│   ├── fechas.py          ← cálculo de fechas compartido (lo hace el código, no el modelo)
│   ├── ears.py            ← grabación + faster-whisper
│   ├── wake.py            ← openWakeWord
│   ├── voice.py           ← Piper TTS
│   ├── memory.py          ← memoria a largo plazo (fase 5)
│   ├── state.py           ← estados: escuchando, en pausa, apagado
│   ├── hotkeys.py         ← atajos de teclado globales
│   ├── tray.py            ← icono en la barra de tareas
│   ├── ipc.py             ← control desde la terminal y una sola instancia
│   └── tools/
│       ├── __init__.py    ← registro de herramientas
│       ├── system.py      ← hora, fecha, CPU, RAM, batería, volumen
│       ├── apps.py        ← abrir programas y webs
│       ├── cerrar.py      ← cerrar programas (forzar, con confirmación)
│       ├── web.py         ← búsquedas en internet
│       ├── weather.py     ← tiempo con Open-Meteo
│       ├── media.py       ← play/pausa, siguiente canción
│       ├── reminders.py   ← temporizadores y recordatorios
│       ├── agenda.py      ← agenda: exámenes, citas...
│       └── notes.py       ← notas rápidas
├── models/                    ← modelos de voz y de activación (NO se suben)
├── data/                      ← notas, recordatorios, memoria (NO se sube)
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
- [ ] (Opcional) Crear un repositorio **privado** en GitHub y conectarlo.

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

### Fase 3 – Oído y voz
- [ ] `ears.py`: grabar del micrófono y detectar cuándo dejo de hablar (detección de silencio / VAD).
- [ ] Transcribir con faster-whisper en español.
- [ ] `voice.py`: descargar una voz española de Piper y reproducir las respuestas.
- [ ] Modo "pulsar tecla para hablar" para probar sin palabra de activación.

**Listo cuando:** pulso una tecla, hablo, y Echo me responde en voz alta.

### Fase 4 – Siempre escuchando
- [ ] Entrenar el modelo "hey echo" con el cuaderno de Google Colab de openWakeWord (gratis).
- [ ] `wake.py`: cargar el modelo "hey echo" con openWakeWord.
- [ ] Ajustar la sensibilidad para evitar falsas activaciones.
- [ ] Sonido corto de "te escucho" al activarse.
- [ ] Permitir interrumpirle mientras habla.
- [ ] Hacer que arranque solo al encender el ordenador (opcional).
- [ ] `state.py`: gestionar los tres estados (escuchando, en pausa, apagado) según la sección 3.1.
- [ ] Al pausar: cerrar el micrófono de verdad y descargar el modelo de Ollama (`keep_alive=0`).
- [ ] `hotkeys.py`: atajos globales con pynput, leídos de `config.yaml`, con aviso si alguno no se puede registrar.
- [ ] Apagado con doble pulsación para evitar accidentes, cerrando todo limpiamente.
- [ ] Sonidos de pausa, reanudación y apagado.
- [ ] Órdenes de voz "deja de escuchar" y "apágate".
- [ ] `tray.py`: icono en la barra de tareas con el estado y menú (pausar, reanudar, apagar).
- [ ] `ipc.py`: comandos `--pausar`, `--reanudar`, `--apagar` y evitar dos instancias a la vez.
- [ ] Documentar en el README cómo crear el atajo de encendido en Windows, Mac y Linux.

**Listo cuando:** digo "Hey Echo, ¿qué hora es?" sin tocar nada y me contesta; con el atajo de pausa el indicador del micrófono se apaga y la RAM baja; y con el doble atajo de apagado el proceso desaparece del administrador de tareas.

### Fase 5 – Mejoras (cuando todo lo anterior funcione)
- [ ] Memoria a largo plazo: que recuerde datos sobre mí entre sesiones.
- [ ] Saludo matutino: tiempo, agenda y recordatorios del día.
- [ ] Interfaz visual: un círculo animado que reacciona cuando escucha y habla.
- [ ] Control de domótica (si algún día tengo luces o enchufes inteligentes, vía Home Assistant).
- [ ] Bot de Telegram para hablar con Echo desde el móvil.
- [ ] Respaldo con API gratuita para preguntas difíciles (opcional).

---

## 6. Git, documentación y privacidad

### 6.1 Privacidad: qué NUNCA se sube

Regla de oro: **los datos personales solo existen en mi ordenador.** Nunca se suben al repositorio, aunque sea privado.

No se sube nunca:
- Datos personales: nombre real, dirección, ciudad, teléfono, email, contactos, calendario, notas, recordatorios, memoria de Echo.
- Grabaciones de voz o transcripciones (`*.wav`, `*.mp3`, etc.).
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
- **Ámbitos** del proyecto: `brain`, `ears`, `wake`, `voice`, `memory`, `tools`, `config`, `docs`, `deps`.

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
fix(ears): evitar que se corte la grabación con pausas cortas
docs: explicar la instalación de Ollama en el README
chore(deps): actualizar faster-whisper
```

Cambios que rompen algo existente: añadir `!` (`feat(config)!: ...`) y explicarlo en el cuerpo con `BREAKING CHANGE:`.

### 6.4 Cómo trabajar con commits

- Commits **pequeños y atómicos**: un cambio lógico por commit. No mezclar una función nueva con un arreglo.
- Claude **prepara** el commit: revisa `git status` y `git diff`, comprueba que no hay nada personal, añade solo los archivos necesarios (nunca `git add .` a ciegas) y me propone el mensaje. **Lo crea solo cuando yo lo apruebe.**
- **Nunca** hacer `push`, `push --force`, `rebase`, `reset --hard` ni reescribir el historial sin preguntarme antes.
- Antes de cada commit: el código funciona, los hooks pasan, y si cambia algo que afecte al uso, el README está actualizado en ese mismo commit o en uno `docs` justo después.

### 6.5 Ramas y versiones

- `main` siempre estable: lo que hay ahí funciona.
- Cada tarea en su rama: `feat/tiempo`, `fix/microfono`, `docs/readme`... y se fusiona a `main` cuando funciona.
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

Repositorio en GitHub: **privado**. Si algún día lo hago público, revisar antes todo el historial en busca de datos personales y añadir una licencia (por ejemplo MIT).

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
- Cuando Echo esté en pausa o apagado, el micrófono tiene que estar cerrado de verdad. Nunca grabar ni procesar audio fuera del estado "escuchando".

---

## 8. Estado actual

- **Sistema operativo:** Windows 11 Pro (64 bits, build 26200)
- **CPU:** Intel Core i7-13620H
- **RAM / tarjeta gráfica:** 30 GB de RAM · NVIDIA GeForce RTX 4060 Laptop (8 GB de VRAM, driver 616.56) + Intel UHD integrada
- **Software instalado:** Python 3.12.10 (por defecto en `python`) y 3.14.7 (por defecto en `py`) · git 2.55 · Ollama 0.35.0 · pre-commit 4.6 (dentro de `.venv`)
- **Entorno virtual:** `.venv` con Python 3.12
- **Modelo elegido:** `qwen3:8b`. Cabe entero en la GPU (100 % GPU, ~5,6 GB) y responde en ~1 s una vez cargado.
- **Fase actual:** Fase 2 – Herramientas ✅ terminada (`v0.2.0`)
- **Última tarea hecha:** borrar recordatorios y eventos por nombre; el modelo resume siempre lo que ha hecho con herramientas (`v0.2.1`). Antes: notas rápidas; "Listo cuando" de la Fase 2 probado tal cual con Spotify ("abre Spotify y dime qué tiempo hace mañana"). Antes: agenda y `echo/fechas.py`; temporizadores y recordatorios; contexto ampliado a 8192; Spotify con la API oficial; música y volumen (`tools/media.py`); cerrar programas sin confirmación salvo para forzar, y el tiempo con Open-Meteo. Probado el "Listo cuando" de la Fase 2 con Steam en vez de Spotify: "abre Steam y dime qué tiempo hace mañana" funciona
- **Siguiente paso:** Fase 3 (oído y voz) cuando yo lo diga. Pendiente opcional: repositorio privado en GitHub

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
- **El modelo no siempre obedece el system prompt:** a veces acaba con una pregunta o cuela un emoji. Para la voz (Fase 3), limpiar emojis por código antes de leer.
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
- **Emojis y listas:** incluso viendo todo el system prompt, Qwen3 8B a veces los usa. Quitarlos por código en la Fase 3 antes de leer en voz alta.
- **Borrar por número es peligroso:** al pedir "borra la nota del wifi" el modelo mandó el número de otra nota (lo paró la confirmación, que muestra el título). Notas, agenda y recordatorios se borran por nombre: si hay varios parecidos, la herramienta no borra nada y el modelo pregunta cuál. Las listas ya no muestran números.
- **El tiempo de "mañana":** si el modelo pedía 1 día de pronóstico, contaba el de hoy como si fuera el de mañana. `consultar_tiempo` da siempre al menos 3 días.
- **Spotify como programa:** la app de la Store no tiene acceso directo; para abrirla/cerrarla está en `aplicaciones` de mi `config.local.yaml` como `"spotify:"`.
- **Varias herramientas a la vez:** cuando el modelo pedía dos herramientas en la misma ronda, respondía solo "¿Hay algo más...?" sin decir qué había hecho. Arreglado con una regla en el system prompt: después de usar herramientas, decir siempre qué se ha hecho.
- **El modelo se inventa datos de los parámetros:** horas ("09:00", "00:00") cuando no las digo y ciudades ("Madrid"). Remedios: decirlo en el docstring, tratar "00:00" como sin hora y meter mi ciudad en el docstring del tiempo al arrancar (sin escribirla en el código).
