# Echo

*[Read in English](README.md)*

Asistente personal para el ordenador que vive en la terminal, en **español o inglés**,
inspirado en Jarvis. Funciona **100 % en local y gratis**: le escribes, entiende lo que
quieres, usa herramientas (abrir programas, buscar en internet, el tiempo, la música, tu
agenda...) y te responde.

> **Estado:** las fases 0 a 6 están terminadas (`v0.6.0`): chat por texto con herramientas,
> consola con comandos `/`, archivos, documentos (RAG) y memoria. La Fase 7, Echo bilingüe,
> está casi terminada. Ahora toca usarlo en el día a día y pulir lo que falle antes de la
> `v1.0.0`.

## Qué sabe hacer

Todo por texto en la terminal:

| Herramienta | Ejemplo |
|---|---|
| Fecha y hora | "¿Qué hora es?", "¿Qué día es hoy?" |
| Estado del ordenador | "¿Cómo va el ordenador?", "¿Cuánta batería me queda?" |
| Abrir programas | "Abre la calculadora", "Abre Steam" (lista `apps` + accesos directos del escritorio) |
| Cerrar programas | "Cierra Discord" (como pulsar la X; si no se cierra, te pregunta si forzarlo) |
| Abrir webs | "Abre youtube" (solo direcciones http/https) |
| Buscar en internet | "¿Quién ganó el último Mundial?", "¿Cuánto mide la torre Eiffel?" |
| Noticias | "¿Qué noticias hay sobre inteligencia artificial?" |
| El tiempo | "¿Qué tiempo hace?", "¿Va a llover mañana?", "¿Qué tiempo hará el lunes en Barcelona?" |
| Música | "Pon música", "Pausa", "Siguiente canción", "Vuelve a la anterior", "Activa el aleatorio", "Repite esta canción" (Spotify, YouTube...) |
| Qué suena | "¿Qué canción es esta?" |
| Temporizadores | "Pon un temporizador de 10 minutos para la pasta" |
| Recordatorios | "Recuérdame mañana a las 10 llamar al médico", "¿Qué recordatorios tengo?", "Borra el del médico" o "quita todos los temporizadores" (pide confirmación) |
| Agenda | "Apunta que tengo examen de física el 15 de octubre a las 9", "El viernes 16 tengo cita en el alergólogo", "¿Qué tengo esta semana?", "¿Cuándo es el examen?", "Borra los exámenes", "Quita todo lo del 16" (pide confirmación; si hay una cita repetida, borra la copia) |
| Notas | "Apunta que el wifi de los abuelos es…", "Añade queso a la lista de la compra", "Quita la leche de la lista", "Borra la nota del wifi" |
| Spotify | "Pon Scarface de James Gabarres", "Pon música de Camin", "Pon mi playlist de gym", "Pon mis me gusta", "Añade Santo a la cola" (necesita configurarlo, ver abajo) |
| Volumen | "Sube el volumen", "Ponlo al 30 %", "Silencia el ordenador", "Activa el sonido" |
| Calculadora | "¿Cuánto es el 21 % de 1250?", "Si cobro 1837,50 al mes, ¿cuánto es al año?" (la cuenta la hace el código, exacta) |
| Archivos | "¿Dónde tengo los apuntes de física?", "¿Qué pone en la factura de la luz?", "Resúmeme mi ensayo", "¿Qué hay en Descargas?" (solo lectura; texto, código, PDF y Word) |
| Abrir archivos | "Ábreme la práctica 6", "Abre la carpeta de Big Data" (con su programa de siempre; solo documentos, imágenes, audio, vídeo y carpetas: nunca nada que se pueda ejecutar) |
| Memoria | "Recuerda que prefiero las respuestas cortas", "¿Qué sabes de mí?", "Olvida lo del pádel" (lo usa en otras conversaciones; si corriges algo que ya recordaba, te pregunta antes de cambiarlo, y olvidar pide confirmación) |
| Tus documentos | "¿Qué comandos de HDFS vimos en la clase 5?", "Según mi guía, ¿cómo conecto Compass a Atlas?", "¿Qué horario tengo los jueves?" (busca dentro de tus PDF, Word, `.txt` y `.md` y te dice de qué archivo lo saca) |
| Portapapeles | "¿Qué tengo copiado?", "Resume lo que tengo copiado", "Tradúceme al inglés lo que he copiado", "Cópiame ese resumen" (solo lo lee o lo cambia cuando se lo pides, y lo que lee te lo enseña tal cual en un panel) |
| Conversiones | "Convierte 5 millas a km", "¿100 °F en celsius?", "¿Cuántos euros son 30 dólares?" (unidades y monedas) |
| Idioma | "Cambia el idioma a inglés", "Switch to Spanish" |
| Apagar Echo | "Apágate", "Cierra Echo" (pide confirmación y se despide) |

Además recuerda lo dicho durante la sesión y sabe la fecha de hoy.

Los recordatorios se guardan en `data/reminders.json` (no se sube a git) y sobreviven
aunque cierres Echo: si tocaba avisar con Echo cerrado, te avisa al abrirlo. El aviso sale
en el chat, con un sonido y con una notificación de Windows.

La agenda se guarda en `data/calendar.json` (no se sube a git). A diferencia de un
recordatorio, un evento no avisa por sí solo: se consulta. Si preguntas sin decir cuándo
("¿qué tengo en la agenda?"), mira los próximos 7 días y, si están libres, te dice cuál es
lo siguiente. Al apuntar uno con hora, Echo pregunta si quieres un aviso antes
(`calendar.reminder_minutes_before` en la configuración, 60 por defecto).

Las notas se guardan en `data/notes.json` (no se sube a git), **en texto normal, sin
cifrar**: mejor no apuntar contraseñas importantes. Quitar algo de una nota o borrarla pide
confirmación.

**Acciones peligrosas:** Echo pregunta `(s/n)` y solo sigue si respondes que sí. Al cerrar
un programa, primero lo intenta por las buenas sin preguntar (si hay algo sin guardar, el
propio programa te lo pregunta). Solo si no se cierra te pregunta si lo cierra a la fuerza.
Nunca cierra el Explorador de Windows.

Para ver qué herramienta usa Echo en cada respuesta, pon `show_tools: true` en
`config.local.yaml`.

**Archivos:** Echo puede buscar, leer y listar archivos, pero **solo leer** y **solo** en las
carpetas de `files.folders` (por defecto Documentos, Escritorio y Descargas; las encuentra
aunque estén en OneDrive). Nunca entra en su propia carpeta (donde están `.env` y tus datos),
ni en carpetas como `.ssh` o `.git`, ni lee archivos de claves. Los archivos largos se leen
por partes: si te resume solo el principio, te lo dice, y puedes pedirle la parte siguiente.
Lo que lee se queda en tu ordenador: el modelo es local.

Los cambios de moneda usan [Frankfurter](https://frankfurter.dev/) (tipos del Banco Central
Europeo, gratis y sin clave; solo se envían los códigos de las monedas). Las búsquedas usan
DuckDuckGo y el tiempo usa [Open-Meteo](https://open-meteo.com/): los dos son gratis y sin
API key, pero necesitan conexión a internet. Si no dices ciudad, Echo usa `location.city` de
tu `config.local.yaml`.

### Spotify (opcional, necesita Premium)

Para que Echo ponga canciones, artistas, álbumes o playlists concretos usa la API oficial de
Spotify. Pausar, pasar de canción o el volumen funcionan sin esto.

1. Entra en <https://developer.spotify.com/dashboard> con tu cuenta Premium y pulsa
   **Create app**. Redirect URI: `http://127.0.0.1:8888/callback` (con `127.0.0.1`,
   Spotify no admite `localhost`). API: **Web API**.
2. Copia el **Client ID** (el *Client Secret* no hace falta) y ponlo en `.env`:
   `SPOTIFY_CLIENT_ID=...`
3. La primera vez que pidas algo, se abrirá el navegador para dar permiso a Echo. El
   permiso se guarda en `data/spotify_token.json` y se renueva solo.

Límites del modo desarrollo de Spotify: la cuenta dueña de la app debe ser Premium y como
mucho 5 usuarios. **Privacidad:** las búsquedas y órdenes de Spotify salen a sus servidores.
Si la música no sale en este ordenador, abre Spotify y repítelo.

### Google Calendar (opcional)

La agenda de Echo se puede sincronizar con tu Google Calendar **en los dos sentidos**: lo
que apuntas o borras en Echo pasa a Google, y lo que añades desde el móvil o la web sale en
Echo. Es gratis, sin tarjeta y sin Google Cloud: Echo habla con un pequeño programa de
**Google Apps Script** que vive en tu cuenta. Se instala una vez (unos 5 minutos) y el
permiso no caduca.

1. Entra en <https://script.google.com> con tu cuenta de Google y pulsa **Nuevo proyecto**.
   Llámalo "Echo".
2. Borra lo que trae y pega el contenido de [`extras/google_calendar.gs`](extras/google_calendar.gs).
   Guarda (💾).
3. A la izquierda, en **Servicios → +**, añade **Google Calendar API**.
4. En **Configuración del proyecto** (⚙) → **Propiedades del script → Añadir propiedad**:
   nombre `CLAVE` y como valor una clave secreta larga (por ejemplo, la que generes con
   `python -c "import secrets; print(secrets.token_urlsafe(32))"`).
5. Arriba a la derecha, **Implementar → Nueva implementación**: tipo **Aplicación web**,
   *Ejecutar como*: **Yo**; *Quién tiene acceso*: **Cualquier usuario**. Pulsa **Implementar**
   y da el permiso a tu calendario (si Google avisa de que la app no está verificada:
   **Configuración avanzada → Ir a Echo**). Copia la **URL de la aplicación web**.
6. En tu `.env`:
   ```
   GOOGLE_SCRIPT_URL=https://script.google.com/macros/s/.../exec
   GOOGLE_SCRIPT_KEY=la-misma-clave-del-paso-4
   ```
   (Hasta la v0.6 se llamaba `GOOGLE_SCRIPT_CLAVE`: ese nombre sigue valiendo.)
7. Actívalo en `config.local.yaml` y prueba la conexión:
   ```yaml
   google_calendar:
     enabled: true
   ```
   ```powershell
   .venv\Scripts\python.exe -m echo.google_calendar
   ```

"Cualquier usuario" significa que la dirección se puede llamar sin iniciar sesión, pero el
script no hace nada sin la clave: guarda la URL y la clave como una contraseña. Si cambias
el script, vuelve a implementarlo (**Gestionar implementaciones → editar → Nueva versión**)
para que la URL use la versión nueva.

Cómo funciona: `data/calendar.json` pasa a ser una copia local de tu calendario (de hace 2
meses a dentro de un año), que Echo pone al día al abrirse, cada 5 minutos y antes de cada
consulta. Sin internet sigue funcionando con la copia: lo que apuntes se sube en cuanto
vuelva la conexión, y borrar no se hace hasta que pueda borrarlo también en Google (siempre
con confirmación). Los eventos con hora se crean de 1 hora. La primera vez se suben los
eventos que ya tuvieras en Echo y no hayan pasado. **Privacidad:** tus eventos se guardan en
Google.

### Programas y navegador

Echo solo abre programas de su lista blanca, que se forma con:

- Los **accesos directos del escritorio** (`.lnk` y `.url`, el tuyo y el público), con el
  nombre del archivo: `Balatro.url` → "balatro". Se desactiva con `desktop_shortcuts: false`.
- La lista `apps` de la configuración. Si un nombre está en los dos sitios, gana esta.

Para añadir los tuyos, ponlos en `config.local.yaml` (se suman a los de `config.yaml`). Los
cambios se aplican al reiniciar Echo.

```yaml
apps:
  chrome: chrome              # nombre con el que lo pides: programa a abrir
  discord: "discord:"         # también vale un protocolo
browser: chrome               # navegador para las webs (vacío = el del sistema)
```

## Requisitos

| | Mínimo | Recomendado |
|---|---|---|
| Sistema | Windows, macOS o Linux | — |
| RAM | 8 GB (con `qwen3:4b`) | 16 GB o más (con `qwen3:8b`) |
| Tarjeta gráfica | No obligatoria | NVIDIA con 8 GB de VRAM o más |
| Python | 3.11 o 3.12 | 3.12 |
| Otros | [Ollama](https://ollama.com/download), git | — |

## Instalación

> **¿Es tu primera vez, o no tienes Python, Git ni Ollama?** Sigue la guía paso a paso
> [INSTALL.es.md](INSTALL.es.md). Aquí va la versión corta.

1. **Instala Ollama** desde <https://ollama.com/download>. No hace falta crear una cuenta:
   basta con usarlo en local. Después descarga los modelos:
   ```bash
   ollama pull qwen3:8b      # o qwen3:4b si tu equipo va justo
   ollama pull qwen3-embedding:0.6b   # para buscar en tus documentos (~640 MB)
   ollama run qwen3:8b       # prueba rápida; sal con /bye
   ```
2. **Clona el repositorio** y entra en la carpeta.
3. **Crea el entorno virtual e instala las dependencias:**
   ```powershell
   # Windows (PowerShell)
   py -3.12 -m venv .venv
   .venv\Scripts\Activate.ps1
   python -m pip install -r requirements.txt
   ```
   ```bash
   # macOS / Linux
   python3.12 -m venv .venv
   source .venv/bin/activate
   python -m pip install -r requirements.txt
   ```
4. **Crea tu configuración personal** (no se sube a git):
   - Crea `config.local.yaml` con los valores de `config.yaml` que quieras cambiar (tu
     nombre, tu ciudad...).
   - Copia `.env.example` como `.env`. Solo hace falta rellenarlo si usas Spotify o Google Calendar.
5. **Activa las comprobaciones automáticas de git:**
   ```bash
   pre-commit install --hook-type pre-commit --hook-type commit-msg
   ```

## Uso

No hace falta abrir Ollama antes: si está cerrado, Echo lo abre en segundo plano y lo
cierra al salir (si ya estaba abierto, lo deja como estaba). La forma más cómoda en Windows
es un **acceso directo en el escritorio** llamado **Echo** (clic derecho en el escritorio →
*Nuevo* → *Acceso directo*) con:

- **Destino:** `<carpeta del proyecto>\.venv\Scripts\python.exe main.py`
- **Iniciar en:** `<carpeta del proyecto>`

**Abrir Echo con el teclado:** en las propiedades del acceso directo (clic derecho →
*Propiedades*), pon en **Tecla de método abreviado** la combinación que quieras; por
ejemplo `Ctrl + Alt + Shift + E` (pulsa las teclas dentro de esa casilla). Windows solo hace
caso a estas teclas en accesos directos del escritorio o del menú Inicio. Evita
`Ctrl + Alt + letra`: en teclado español es lo mismo que `AltGr`, que se usa para escribir
símbolos (`AltGr + E` es el €).

Usa directamente el Python del entorno virtual (no hace falta activarlo) y se cierra con
`/exit`, **Ctrl+C** con la línea vacía o diciéndole "apágate". Echo ignora el acceso directo
llamado "Echo" en su lista de programas, para no abrirse a sí mismo.

A mano, desde la carpeta del proyecto:

```bash
.venv\Scripts\activate      # Windows cmd (en PowerShell: .venv\Scripts\Activate.ps1)
python main.py
```

**Idioma:** la primera vez que abres Echo te pregunta si lo quieres en español o en inglés
(se guarda en `data/language.txt`). Se cambia cuando quieras con `/language` (o `/idioma`) o
diciéndoselo ("cambia el idioma a inglés", "switch to Spanish"). Cambia todo a la vez: la
interfaz, las respuestas, lo que las herramientas le dicen al modelo y lo que entiende Echo
("tomorrow at 10", "next Friday", `/calendar this week`). Las fechas con números son
**día/mes** en los dos idiomas (05/10 = 5 de octubre).

Escribe lo que necesites y pulsa Intro. Mientras piensa verás qué está haciendo
("consultando la agenda…") y la respuesta aparece en un panel, con formato: negritas,
listas, tablas o código cuando ayudan a leerla.

**Adjuntar archivos:** escribe `@` y pulsa Tab para elegir un archivo de tus carpetas
permitidas: `resume @Escritorio/apuntes.txt` o `¿cuándo vence @"Descargas/factura luz.pdf"?`
(con espacios, entre comillas; Tab las pone solo). Vale también solo el nombre: `@factura`.
Echo lee el archivo y se lo da al modelo junto a tu mensaje; verás `📎` con lo adjuntado.
Como mucho entran unos 6000 caracteres: de un archivo largo va el principio y Echo puede
leer el resto si se lo pides. Un `@` pegado a una palabra (`juan@gmail.com`) no es un
adjunto. Las carpetas se llaman como en tu idioma (`Escritorio` o `Desktop`) y entiende las
dos.

Lo que empieza por `/` es un **comando**: no pasa por el modelo, así que es instantáneo.
Los de tus datos (`/calendar`, `/notes`...) solo consultan: para apuntar o borrar, pídeselo
a Echo.

La memoria ("recuerda que...") se guarda con tus palabras en `data/memory.sqlite` (no se
sube a git). En cada mensaje, Echo le pasa al modelo lo que recuerda que viene al caso, y no
se inventa nada más sobre ti. Si lo dices con fecha u hora ("recuerda que mañana..."), lo
trata como un recordatorio.

Para buscar dentro de tus documentos, Echo indexa los PDF, Word (`.docx`), `.txt` y `.md` de
las carpetas que puede leer (las de `files.folders`). El índice está en
`data/documents.sqlite` (no se sube a git; nada sale del ordenador) y se pone al día solo:
al abrir Echo y antes de cada búsqueda indexa lo nuevo y lo cambiado y quita lo borrado. Los
PDF escaneados (fotos de páginas) no tienen texto y no se pueden buscar. Si una carpeta trae
datos de práctica con miles de archivos, exclúyela en `config.local.yaml`:
`documents: exclude: [datos]` (vale para cualquier carpeta con ese nombre; con `@` se sigue
pudiendo leer).

Las conversaciones guardadas viven en `data/conversations/` (no se suben a git) e incluyen
todo, también lo que devolvieron las herramientas: al retomarlas, Echo sabe lo mismo que
sabía. Si la conversación de ahora tiene algo sin guardar, `/load` te pregunta antes de
cambiarla. El `.md` exportado solo lleva lo que os habéis escrito (los adjuntos salen como
`📎 nombre`).

| Comando | Qué hace |
|---|---|
| `/help` | Muestra los comandos y los atajos |
| `/forget` | Borra la conversación y empieza de cero |
| `/save [nombre]` | Guarda la conversación para seguirla otro día (sin nombre, la titula con tu primer mensaje) |
| `/load [nombre]` | Sin nombre, lista las guardadas; con nombre, la retoma donde la dejaste (Tab completa el nombre) |
| `/export [nombre]` | Pasa la conversación de ahora, o una guardada, a un `.md` en `Documentos/Echo/` |
| `/clear` | Limpia la pantalla (no borra la conversación) |
| `/tools` | Lista lo que Echo sabe hacer |
| `/model` | Modelo, memoria de la conversación y si está cargado en la gráfica |
| `/theme [nombre]` | Cambia los colores: `violet`, `cyan`, `green` o `plain` (valen también `violeta`, `cian`, `verde` y `sobrio`) |
| `/language [español\|english]` | Cambia el idioma de Echo (también `/idioma`, o diciéndoselo: "cambia el idioma a inglés") |
| `/morning` | Tu día en un panel: el tiempo, la agenda y los recordatorios de hoy, y lo de mañana. Sale solo al abrir Echo por la mañana (una vez al día; se quita con `morning: on_open: false`) |
| `/calendar [periodo]` | Tu agenda en una tabla: sin nada, los próximos 7 días; o `hoy`, `esta semana`, `este mes`, `lunes`… |
| `/reminders` | Recordatorios y temporizadores pendientes, con cuánto falta |
| `/notes [nombre]` | Todas tus notas, o una entera (Tab completa el nombre) |
| `/weather [ciudad]` | El tiempo de ahora y de los próximos 3 días (sin ciudad, la tuya) |
| `/calc <cuenta>` | Calcula al instante: `/calc (1200 - 350) * 1,21`, `/calc 80 + 21%`, `/calc raiz(2)` |
| `/memory` | Lo que Echo recuerda de ti entre conversaciones |
| `/docs [reindex]` | Los documentos en los que busca Echo; `reindex` los pone al día ya (normalmente lo hace solo) |
| `/copy` | Copia la última respuesta de Echo al portapapeles, para pegarla donde quieras |
| `/convert <cantidad> <de> a <a>` | Convierte al instante: `/convert 3 millas a km`, `/convert 50 dólares a euros` |
| `/exit` | Cierra Echo |

| Atajo | Qué hace |
|---|---|
| `Tab` | Autocompleta comandos y sus opciones (`/th` → `/theme`, `/theme v` → `violet`). Con el menú abierto, **acepta** la opción marcada; si es una carpeta, entra y sigue |
| `↑` / `↓` con el menú abierto | Se mueven por las opciones (luego Tab acepta) |
| `@` + `Tab` | Adjunta un archivo: completa carpetas y nombres (`@Esc` → `@Escritorio/`) |
| `↑` / `↓` | Recorre lo que has escrito antes, también en otras sesiones |
| `→` / `Ctrl+→` | Acepta la sugerencia en gris (sale de lo que escribiste otras veces): palabra a palabra / entera |
| `Ctrl+←` / `Ctrl+→` | Saltan de palabra en palabra |
| `Ctrl+Retroceso` / `Ctrl+Supr` | Borran una palabra hacia atrás / hacia delante |
| `Shift+flechas` · `Ctrl+A` | Seleccionan (con `Ctrl+Shift+flechas`, por palabras) · seleccionan todo; lo que escribas sustituye lo seleccionado |
| `Ctrl+C` / `Ctrl+X` / `Ctrl+V` con selección | Copian, cortan y pegan con el portapapeles de Windows |
| `Ctrl+Z` / `Ctrl+Y` | Deshacen / rehacen |
| `Ctrl+C` (sin selección) | Corta una respuesta · borra la línea · con la línea vacía, cierra Echo |

Abajo hay una barra con el modelo, tus recordatorios pendientes (⏰, los avisos que van a
saltar) y el próximo evento de la agenda (📅). Si salta un aviso mientras escribes, aparece
encima sin borrar lo que llevas escrito.

El tema de siempre se elige en `config.local.yaml` (`console: theme: cyan`). Al cerrar, Echo
pide a Ollama que saque el modelo de la gráfica para liberarla al momento.

Al abrir Echo, el modelo se carga en la gráfica en segundo plano mientras escribes (la barra
pone `cargando…`); si preguntas antes, la primera respuesta tarda un poco más. Para que los
colores y los bordes se vean bien, usa **Windows Terminal** (el que viene con Windows 11) o
la terminal de VS Code.

## Estructura del proyecto

El código, los comentarios y la documentación principal están en inglés; lo que lee el
usuario está en `echo/texts/`, en los dos idiomas.

```
├── main.py                  punto de entrada (el bucle del chat)
├── echo/
│   ├── config.py            lee config.yaml + config.local.yaml
│   ├── language.py          el idioma elegido y t("clave") para los textos
│   ├── texts/               todo lo que lee el usuario o el modelo, en es.py y en.py
│   │                        (tools_es.py y tools_en.py para las herramientas)
│   ├── brain.py             conexión con Ollama, personalidad, historial y herramientas
│   ├── server.py            abre Ollama si está cerrado y lo cierra al salir
│   ├── console.py           todo lo que se ve: temas, paneles, entrada con Tab e historial
│   ├── keys.py              atajos de edición como en Windows (Ctrl+flechas, Ctrl+Z...)
│   ├── commands.py          comandos con "/" (se añaden con @command)
│   ├── *_commands.py        más comandos: /calendar, /save, /docs, /memory...
│   ├── conversations.py     guardar, retomar y exportar conversaciones
│   ├── documents.py         RAG: indexar y buscar dentro de tus documentos
│   ├── memory.py            memoria a largo plazo ("recuerda que...")
│   ├── attachments.py       adjuntar archivos con @ (y su autocompletado)
│   ├── notify.py            sonido y notificación de Windows para los avisos
│   ├── dates.py             cálculo de fechas compartido ("el lunes", "next Friday"...)
│   ├── google_calendar.py   sincronizar la agenda con Google Calendar
│   └── tools/               herramientas (una por archivo, con @tool; las
│                            peligrosas, además, con @needs_confirmation)
├── extras/google_calendar.gs  el script de Google Apps Script para Google Calendar
├── config.yaml              ajustes por defecto (sin datos personales)
├── config.local.yaml        tus ajustes personales (no se sube)
├── requirements.txt         dependencias de Python
├── .pre-commit-config.yaml  comprobaciones automáticas de cada commit
├── .env.example             plantilla de secretos
└── CHANGELOG.md             cambios por versión
```

### Cómo añadir una herramienta nueva

Una herramienta es una función de Python normal. El modelo no la ejecuta: lee su nombre, su
descripción y sus parámetros, decide si la necesita y con qué valores, y Echo la ejecuta y
le pasa el resultado.

1. Crea un archivo en `echo/tools/`, por ejemplo `echo/tools/dice.py`:
   ```python
   """Tool to roll dice."""

   import random

   from echo.language import t
   from echo.tools import tool


   @tool
   def roll_dice(sides: int = 6) -> str:
       """Rolls a die and says the result. Use it when asked to roll a die.

       Args:
           sides: The die's number of sides (6 if they don't say).
       """
       return t("dice.result", number=random.randint(1, sides))
   ```
2. Añádelo a la lista de imports del final de `echo/tools/__init__.py` (así se registra).
3. Añade sus textos:
   - En `echo/texts/tools_es.py` y `tools_en.py`, la misma clave en los dos:
     `"dice.result": "Ha salido un {number}."` / `"dice.result": "It's a {number}."`.
   - En `DESCRIPTIONS` de `echo/texts/tools_es.py`, la descripción en español, con los
     mismos `Args:` (la inglesa es el docstring). El modelo ve la del idioma elegido.
4. Reglas:
   - La primera línea de la descripción dice **qué hace y cuándo usarla**: es lo que lee el
     modelo.
   - Los parámetros opcionales, **siempre con valor por defecto** (el modelo a veces no los manda).
   - Devuelve siempre un texto, que el modelo usará para redactar la respuesta.
   - Si hace algo peligroso (borrar, enviar...), añade
     `@needs_confirmation(lambda ...: t("dice.question"))` debajo de `@tool`: sin un "sí"
     tuyo, no se ejecuta.
5. Pruébalo: abre Echo, mira que sale en `/tools` y pídeselo ("tira un dado de 20").

Cada herramienta ocupa sitio en la memoria de trabajo del modelo (`brain.context`): con las
que hay ya va justo, así que mejor descripciones cortas.

## Fases

- [x] **Fase 0** – Preparar el entorno
- [x] **Fase 1** – Cerebro por texto
- [x] **Fase 2** – Herramientas
- [x] **Fase 3** – Consola bonita: colores, markdown, comandos `/` con autocompletado
- [x] **Fase 4** – Más herramientas: archivos, portapapeles, calculadora, conversaciones guardadas
- [x] **Fase 5** – Documentos (RAG): que Echo consulte tus documentos y cite la fuente
- [x] **Fase 6** – Memoria a largo plazo y resumen diario
- [ ] **Fase 7** – Echo bilingüe (español e inglés)

Al principio Echo iba a ser por voz. Se descartó para centrarse en el texto, que es más
rápido, más fiable y permite más cosas. Ese trabajo está guardado en la rama `archivo/voz`.

## Contribuir

El código, los comentarios y la documentación van en inglés; lo que lee el usuario, en
`echo/texts/`, en los dos idiomas. Los mensajes de commit siguen
[Conventional Commits](https://www.conventionalcommits.org/es/v1.0.0/), en inglés:
`tipo(ámbito): descripción`, por ejemplo `feat(tools): add a weather tool`. El hook
`commit-msg` rechaza los mensajes que no cumplen el formato.

## Problemas frecuentes

- **`ollama` no se reconoce en la terminal tras instalarlo:** cierra y vuelve a abrir la terminal (o VS Code) para que se actualice el PATH.
- **`py` usa una versión de Python demasiado nueva:** indica la versión al crear el entorno (`py -3.12 -m venv .venv`). Algunas librerías pueden no soportar aún la versión más reciente.
- **PowerShell no deja activar el entorno:** ejecuta `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` una vez.
- **"No puedo hablar con Ollama":** Echo intenta abrirlo solo al arrancar; si no lo consigue (o lo has cerrado después), abre la aplicación Ollama (debe verse la llama junto al reloj). Lo que escribe Ollama cuando lo abre Echo está en `logs/ollama.log`.
- **Echo responde con datos antiguos:** lo que el modelo sabe de memoria es de 2024. Echo tiene la orden de buscar en internet todo lo que haya podido cambiar, pero si alguna vez no lo hace, pídeselo: "búscalo".
- **La primera respuesta del modelo tarda mucho:** es normal; la primera vez lo carga en memoria. Las siguientes son mucho más rápidas.
- **Se ven símbolos raros o sin colores:** abre Echo en Windows Terminal o en la terminal de VS Code; la consola clásica (`conhost`) no muestra bien los bordes.
- **Windows dice que la gráfica tiene 4 GB:** es una limitación de Windows al mostrarlo; usa `nvidia-smi` para ver la memoria real.
- **Echo se cierra al abrirlo:** el error está en `logs/errors.log`, dentro de la carpeta de Echo.

## Licencia

[MIT](LICENSE): puedes usar, cambiar y compartir Echo libremente, manteniendo el aviso de copyright.
