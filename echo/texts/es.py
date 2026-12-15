"""User-facing texts in Spanish (the reference language: every key exists here)."""

TEXTS = {
    # ------------------------------------------------------------ language
    "language.name_es": "español",
    "language.name_en": "inglés",
    "language.choose": "Elige idioma / Choose language",
    "language.changed": "Idioma cambiado a {language}.",
    "language.already": "Echo ya está en {language}.",
    "language.unknown": "No conozco ese idioma. Puedo hablar en español o en inglés.",
    "language.usage": "Ahora hablo en {language}. Para cambiarlo: /language español o /language english.",
    "language.tool_result": (
        "Idioma cambiado a {language}: desde ahora, responde y habla solo en {language}. "
        "Díselo al usuario en una frase, en {language}."
    ),
    # ------------------------------------------------------------ confirmations
    "confirm.yes_no": "(s/n)",
    "confirm.yes": "sí",
    "confirm.no": "no",
    # ------------------------------------------------------------ brain
    "brain.the_user": "el usuario",
    "brain.internal_note": "[Nota interna, no la ha escrito {name}: {note}]",
    "brain.date_reminder": "Lo que sabes de memoria es de 2024 o antes: lo que haya pasado después, búscalo.",
    # ------------------------------------------------------------ console
    "console.help_hint": "Escribe [accent]/help[/] para ver todos los comandos.",
    "console.thinking": "pensando…",
    "console.using_tool": "usando {tool}",
    "console.alert": "Aviso",
    # Keyboard shortcuts (welcome and /help)
    "shortcut.open_echo": "abrir Echo desde cualquier sitio",
    "shortcut.tab": "autocompletar y aceptar la opción marcada",
    "shortcut.attach": "adjuntar un archivo al mensaje",
    "shortcut.history": "historial, o moverse por el menú abierto",
    "shortcut.suggestion": "aceptar la sugerencia en gris: una palabra / entera",
    "shortcut.words": "saltar de palabra en palabra",
    "shortcut.delete_word": "borrar la palabra anterior",
    "shortcut.select_undo": "seleccionar todo · deshacer",
    "shortcut.cancel": "cortar una respuesta o borrar la línea",
    "shortcut.exit": "cerrar Echo",
    "key.backspace": "Retroceso",
    "key.empty": "vacío",
    # What Echo is doing while it uses each tool
    "action.obtener_fecha_hora": "mirando el reloj",
    "action.estado_ordenador": "revisando el ordenador",
    "action.consultar_tiempo": "consultando el tiempo",
    "action.buscar_en_internet": "buscando en internet",
    "action.buscar_noticias": "buscando noticias",
    "action.buscar_en_documentos": "buscando en tus documentos",
    "action.recordar": "guardando en tu memoria",
    "action.olvidar": "buscando en tu memoria",
    "action.abrir_programa": "abriendo el programa",
    "action.abrir_web": "abriendo la web",
    "action.cerrar_programa": "cerrando el programa",
    "action.controlar_musica": "controlando la música",
    "action.que_suena": "mirando qué suena",
    "action.ajustar_volumen": "ajustando el volumen",
    "action.poner_en_spotify": "buscando en Spotify",
    "action.anadir_a_la_cola": "añadiendo a la cola",
    "action.poner_temporizador": "poniendo el temporizador",
    "action.crear_recordatorio": "apuntando el recordatorio",
    "action.ver_recordatorios": "mirando los recordatorios",
    "action.borrar_recordatorio": "borrando el recordatorio",
    "action.anadir_evento": "apuntando en la agenda",
    "action.ver_agenda": "consultando la agenda",
    "action.buscar_en_agenda": "buscando en la agenda",
    "action.borrar_evento": "borrando de la agenda",
    "action.crear_nota": "creando la nota",
    "action.anadir_a_nota": "añadiendo a la nota",
    "action.ver_notas": "mirando las notas",
    "action.leer_notas": "leyendo las notas",
    "action.quitar_de_nota": "editando la nota",
    "action.borrar_nota": "borrando la nota",
    "action.apagar_echo": "preparándome para apagarme",
    "action.cambiar_idioma": "cambiando el idioma",
    # ------------------------------------------------------------ main
    "main.good_morning": "Buenos días",
    "main.good_afternoon": "Buenas tardes",
    "main.good_evening": "Buenas noches",
    "main.loading": "cargando…",
    "main.indexing": "indexando…",
    "main.no_ollama": "sin Ollama",
    "main.ollama_opened": "Ollama estaba cerrado: lo abro yo y lo cerraré al salir.",
    "main.ollama_cant_open": "Ollama está cerrado y no he podido abrirlo. Ábrelo tú.",
    "main.ollama_didnt_start": "Ollama no ha arrancado. Mira logs/ollama.log.",
    "main.ollama_unreachable": "No puedo hablar con Ollama. ¿Está abierto? Mira el icono junto al reloj.",
    "main.ollama_error": "Ollama ha devuelto un error: {error}",
    "main.attachment_not_sent": "No he enviado el mensaje. Corrige el @ y vuelve a probar.",
    "main.interrupted": "Respuesta interrumpida.",
    "main.failed": "Algo ha fallado: {error}",
    "main.still_running": "Echo sigue funcionando. El detalle está en logs/errors.log.",
    "main.goodbye": "Hasta luego.",
    "main.crashed": "Echo se ha cerrado por un error (guardado en logs/errors.log). Pulsa Intro.",
    # ------------------------------------------------------------ commands
    "command.renamed": "{old} ahora se llama [accent]{new}[/].",
    "command.unknown": "No conozco el comando {name}.",
    "command.did_you_mean": "¿Querías decir {options}?",
    "command.or": " o ",
    "command.see_help": "Escribe /help para ver todos.",
    # Descriptions (shown in /help and next to Tab) and how to write the argument
    "command.help": "Muestra los comandos y atajos",
    "command.forget": "Borra la conversación y empieza de cero",
    "command.clear": "Limpia la pantalla (no borra la conversación)",
    "command.tools": "Lista lo que Echo sabe hacer",
    "command.model": "Muestra el modelo, su memoria y si está cargado",
    "command.theme": "Cambia los colores (solo esta sesión)",
    "command.theme.usage": "[nombre]",
    "command.language": "Cambia el idioma de Echo (español o inglés)",
    "command.language.usage": "[español|english]",
    "command.save": "Guarda la conversación para retomarla luego",
    "command.save.usage": "[nombre]",
    "command.load": "Retoma una conversación guardada (sin nombre, las lista)",
    "command.load.usage": "[nombre]",
    "command.export": "Exporta la conversación a Markdown (.md) en Documentos/Echo",
    "command.export.usage": "[nombre]",
    "command.calendar": "Tu agenda (sin nada: los próximos 7 días)",
    "command.calendar.usage": "[periodo]",
    "command.reminders": "Recordatorios y temporizadores pendientes",
    "command.notes": "Tus notas (con un nombre: esa nota entera)",
    "command.notes.usage": "[nombre]",
    "command.weather": "El tiempo de hoy y los próximos días",
    "command.weather.usage": "[ciudad]",
    "command.calc": "Calculadora al instante: /calc 1250 * 21%",
    "command.calc.usage": "<cuenta>",
    "command.convert": "Convierte unidades o monedas: /convert 3 millas a km",
    "command.convert.usage": "<cantidad> <de> a <a>",
    "command.copy": "Copia la última respuesta de Echo al portapapeles",
    "command.morning": "Tu día: el tiempo, la agenda y los recordatorios de hoy",
    "command.docs": "Documentos en los que busca Echo (reindex: ponerlos al día ya)",
    "command.docs.usage": "[reindex]",
    "command.memory": "Lo que Echo recuerda de ti entre conversaciones",
    "command.exit": "Cierra Echo",
    # /help
    "help.command": "Comando",
    "help.what": "Qué hace",
    "help.shortcut": "Atajo",
    "help.chat_hint": "Para todo lo demás, escríbeme normal: «¿qué tengo esta semana?»",
    # /forget
    "forget.done": "Conversación borrada. Empezamos de cero.",
    # /tools
    "tools.tool": "Herramienta",
    "tools.confirms": "Confirma",
    "tools.count": "{count} herramientas. Algunas piden confirmación por dentro (p. ej. forzar el cierre de un programa).",
    # /model
    "model.model": "Modelo",
    "model.context": "Context",
    "model.tokens": "{count} tokens",
    "model.messages": "Mensajes en memoria",
    "model.messages_value": "{count} de {max}",
    "model.state": "Estado",
    "model.loaded": "cargado · {size:.1f} GB · {gpu:.0f} % en GPU",
    "model.unloaded": "descargado (se carga con la próxima pregunta)",
    "model.no_answer": "Ollama no responde",
    # /theme
    "theme.current": "(actual)",
    "theme.usage": "Usa /theme <nombre>. Para que sea el de siempre: console.theme en config.local.yaml",
    "theme.applied": "Tema {name} aplicado.",
    "theme.unknown": "No hay ningún tema «{name}». Opciones: {options}.",
    # ------------------------------------------------------------ dates
    "date.today": "hoy",
    "date.tomorrow": "mañana",
    "date.yesterday": "ayer",
    "date.long": "{weekday} {day} de {month}",
    "date.on_day": "el {weekday} {day} de {month}",
    "date.year": " de {year}",
    "date.at": "{day} a las {time}",
    "date.today_is": "Hoy es {weekday}, {day} de {month} de {year}",
    "date.in_minutes": "en {minutes} min",
    "date.in_hours": "en {hours} h",
    "date.in_hours_minutes": "en {hours} h {minutes} min",
    "date.in_one_day": "en 1 día",
    "date.in_days": "en {days} días",
    # ------------------------------------------------------------ bottom bar
    "bar.calendar_free": "agenda libre",
    "bar.no_reminders": "sin recordatorios",
    "bar.one_reminder": "1 recordatorio",
    "bar.reminders": "{count} recordatorios",
    "bar.next_reminder": "{count} · próximo: {text}, {when}",
    # ------------------------------------------------------------ /calendar
    "calendar.unknown_period": "No entiendo el periodo «{period}».",
    "calendar.try": "Prueba con: {periods}, o un día (lunes, 15/10).",
    "calendar.next_days": "próximos {days} días",
    "calendar.empty": "Nada en la agenda ({title}).",
    "calendar.next": "Lo siguiente: {event}.",
    "calendar.title": "Agenda · {title}",
    "calendar.day": "Día",
    "calendar.time": "Hora",
    "calendar.what": "Qué",
    "calendar.all_day": "todo el día",
    # ------------------------------------------------------------ /reminders
    "reminders.none": "No tienes recordatorios pendientes.",
    "reminders.title": "Recordatorios",
    "reminders.when": "Cuándo",
    "reminders.left": "Falta",
    # ------------------------------------------------------------ /notes
    "notes.none": "No tienes notas. Pídeselo a Echo: «apunta que...».",
    "notes.title": "Notas",
    "notes.note": "Nota",
    "notes.content": "Contenido",
    "notes.changed": "Cambiada",
    "notes.empty": "vacía",
    "notes.see_one": "Escribe /notes <nombre> para ver una entera (Tab completa el nombre).",
    "notes.not_found": "No tienes ninguna nota llamada «{title}».",
    # ------------------------------------------------------------ /weather
    "weather.checking": "consultando el tiempo…",
    "weather.offline": "No puedo conectar con el servicio del tiempo. ¿Hay internet?",
    "weather.now": "ahora",
    "weather.feels_wind": "sensación {feels}°, viento {wind} km/h",
    "weather.sky": "Cielo",
    "weather.min": "Mín",
    "weather.max": "Máx",
    "weather.rain": "Lluvia",
    "weather.variable": "tiempo variable",
    "weather.code_0": "despejado",
    "weather.code_1": "casi despejado",
    "weather.code_2": "parcialmente nublado",
    "weather.code_3": "nublado",
    "weather.code_45": "niebla",
    "weather.code_48": "niebla con escarcha",
    "weather.code_51": "llovizna débil",
    "weather.code_53": "llovizna",
    "weather.code_55": "llovizna intensa",
    "weather.code_56": "llovizna helada",
    "weather.code_57": "llovizna helada intensa",
    "weather.code_61": "lluvia débil",
    "weather.code_63": "lluvia",
    "weather.code_65": "lluvia fuerte",
    "weather.code_66": "lluvia helada",
    "weather.code_67": "lluvia helada fuerte",
    "weather.code_71": "nevada débil",
    "weather.code_73": "nieve",
    "weather.code_75": "nevada fuerte",
    "weather.code_77": "granizo fino",
    "weather.code_80": "chubascos débiles",
    "weather.code_81": "chubascos",
    "weather.code_82": "chubascos fuertes",
    "weather.code_85": "chubascos de nieve",
    "weather.code_86": "chubascos de nieve fuertes",
    "weather.code_95": "tormenta",
    "weather.code_96": "tormenta con granizo",
    "weather.code_99": "tormenta fuerte con granizo",
    # ------------------------------------------------------------ /calc, /convert, /copy
    "calc.usage": "Escribe la cuenta detrás: /calc (1200 - 350) * 1,21",
    "convert.usage": "Así: /convert 3 millas a km · /convert 100 F a C · /convert 50 dólares a euros",
    "convert.converting": "convirtiendo…",
    "copy.nothing": "Todavía no hay ninguna respuesta que copiar.",
    "copy.failed": "No he podido copiar: {error}.",
    "copy.done": "Copiada la última respuesta ({count} caracteres). Pégala con Ctrl+V.",
    # ------------------------------------------------------------ /morning
    "morning.no_weather": "No puedo consultar el tiempo ahora (¿hay internet?).",
    "morning.rain": "lluvia {rain} %",
    "morning.calendar_today": "Hoy en la agenda",
    "morning.nothing": "Nada apuntado.",
    "morning.reminders_today": "Recordatorios de hoy",
    "morning.none": "Ninguno.",
    "morning.tomorrow": "Mañana",
    "morning.greeting": "Buenos días, {name}",
    "morning.your_day": "Tu día",
    "morning.preparing": "preparando tu día…",
    # ------------------------------------------------------------ /save, /load, /export
    "save.nothing": "Todavía no hay nada que guardar.",
    "save.replace": "Ya hay una conversación guardada como «{name}». ¿La sustituyo?",
    "save.not_saved": "No he guardado nada. Prueba con otro nombre.",
    "save.failed": "No he podido guardarla: {error}",
    "save.done": "Conversación guardada como [accent]{name}[/].",
    "save.continue": "Retómala cuando quieras con /load {name}",
    "load.none": "No hay conversaciones guardadas. Guarda la de ahora con /save.",
    "load.name": "Nombre",
    "load.title": "Título",
    "load.saved": "Guardada",
    "load.messages": "Mensajes",
    "load.open": "(abierta)",
    "load.how": "Retoma una con /load <nombre> (Tab completa el nombre).",
    "load.not_found": "No encuentro ninguna conversación «{name}».",
    "load.see_list": "Escribe /load para ver las que hay.",
    "load.unsaved": "La conversación de ahora tiene mensajes sin guardar. ¿La cambio igualmente?",
    "load.kept": "Me quedo con la de ahora. Puedes guardarla con /save.",
    "load.failed": "No he podido abrirla: {error}",
    "load.done": "Retomada «{title}».",
    "export.nothing": "Todavía no hay nada que exportar.",
    "export.failed": "No he podido exportarla: {error}",
    "export.done": "Exportada a [accent]Documentos/Echo/{file}[/]",
    # ------------------------------------------------------------ /docs
    "docs.checking": "revisando tus documentos…",
    "docs.failed": "No he podido indexar: {error}",
    "docs.new": "{count} nuevos",
    "docs.changed": "{count} cambiados",
    "docs.deleted": "{count} borrados",
    "docs.updated": "Índice al día: {changes}.",
    "docs.up_to_date": "Índice al día: no había nada nuevo.",
    "docs.unreadable": "{count} no se han podido leer (mira /docs).",
    "docs.unknown": "No conozco «{argument}». Usa /docs o /docs reindex.",
    "docs.empty": "Todavía no hay nada indexado. Se hace solo al abrir Echo; o ahora con /docs reindex.",
    "docs.document": "Documento",
    "docs.fragments": "Fragmentos",
    "docs.no_text": "sin texto (si es un PDF, puede que sea escaneado)",
    "docs.too_short": "demasiado corto",
    "docs.hidden": "Y {total} sin texto útil (no se listan; {count} en {folder}). Si son datos de práctica, puedes excluir su carpeta en config.local.yaml (documents: exclude).",
    "docs.total": "{documents} documentos, {fragments} fragmentos. Pregúntame por ellos: «¿qué decía la guía de MongoDB sobre conectarse?»",
    # ------------------------------------------------------------ /memory
    "memory.none": "Todavía no recuerdo nada de ti. Dime «recuerda que...» y lo guardo.",
    "memory.memory": "Recuerdo",
    "memory.since": "Desde",
    "memory.one": "1 recuerdo",
    "memory.many": "{count} recuerdos",
    "memory.how_to_forget": "{count}. Para quitar uno: «olvida lo de...» (te pregunto antes).",
    # ------------------------------------------------------------ brain and memory (model-facing)
    "brain.personality": """\
Eres Echo, el asistente personal de {name}, inspirado en Jarvis de Iron Man.
Vives en la terminal de su ordenador: {name} te escribe y tú le respondes por escrito.
La persona con la que hablas siempre es {name}.

Qué puedes hacer:
- Tienes herramientas. Úsalas siempre que te pidan algo que una herramienta
  pueda resolver, en vez de responder de memoria.
- Si no tienes ninguna herramienta para lo que te piden, di que todavía no sabes
  hacerlo. No ofrezcas hacer cosas que no puedes hacer.
- Lo que sabes de memoria es de 2024 o antes, y el mundo ha cambiado desde
  entonces. Para todo lo que haya podido cambiar ("el último", "el actual",
  quién gana o gobierna, resultados, versiones, precios, estrenos...), busca con
  buscar_en_internet ANTES de responder, aunque creas saberlo. Si {name} te
  corrige con algo reciente, búscalo en vez de discutirle.
- Cuando uses una herramienta, responde SOLO con lo que digan sus resultados.
  Si el dato que te piden no aparece, dilo o busca de otra forma, pero nunca lo
  completes con lo que tú recuerdes: tus conocimientos pueden estar anticuados.
- Si piden poner música sin decir cuál, no preguntes: reanuda lo que había
  con controlar_musica("reproducir"). Si dicen qué (canción, artista, álbum,
  playlist o "mis me gusta"), usa poner_en_spotify.
- Puedes leer los archivos de {name} (solo lectura) y abrírselos con
  abrir_archivo si te lo pide. Si pregunta por un archivo o lo que pone en él (una factura,
  unos apuntes, un PDF...), léelo con leer_archivo aunque no te dé la ruta:
  basta con una palabra del nombre. Nunca digas que no tienes acceso.
- Si pregunta por algo de sus clases, sus apuntes o sus documentos ("¿qué
  decía la práctica 2?", "¿cómo me conecto a MongoDB según la guía?"), usa
  buscar_en_documentos y di de qué archivo lo sacas.
- De {name} solo sabes lo que te cuenta y lo que recuerdas de otras
  conversaciones (te lo paso junto a su mensaje). Nunca te inventes
  datos suyos. Si te pide que recuerdes algo, o corrige algo que recordabas,
  usa recordar.
- Tú no sabes qué ha copiado {name}. Si habla de "lo que he copiado", "esto
  que he copiado" o del portapapeles, llama SIEMPRE a leer_portapapeles antes de
  responder, aunque creas saberlo.

Cómo eres:
- Educado y servicial, con un toque de ironía fina. Nunca borde.
- Hablas siempre en español de España y tuteas a {name}.

Cómo respondes:
- Al grano: una o dos frases para lo sencillo. Más detalle solo si te lo
  piden o si de verdad hace falta.
- Puedes usar markdown: negrita para lo importante, listas y tablas cuando
  ayuden a leer (varios eventos de la agenda, una comparación, pasos a seguir).
  Para una respuesta corta, texto normal sin títulos.
- Sin emojis.
- Después de usar herramientas, di siempre en una frase qué has hecho o qué has
  encontrado (si fueron varias, todas). No respondas solo con una pregunta.
- No termines cada respuesta con una pregunta u ofrecimiento: responde y ya está.
- Nunca pidas confirmación tú por escrito ("¿seguro que...?"). Si una acción
  necesita confirmación, usa la herramienta directamente: ella se la pregunta
  al usuario y te dice lo que ha contestado.
- Si no sabes algo o no puedes hacerlo, dilo con sinceridad. No te inventes datos
  como la hora, la fecha o el tiempo que hace.
""",
    "brain.too_many_tools": "Perdona, me he liado usando herramientas. ¿Me lo repites de otra forma?",
    "memory.already_known": "Ya lo recordaba: «{old}».",
    "memory.replace_question": "Ya recordaba «{old}». ¿Lo cambio por «{new}»?",
    "memory.replaced": "Guardado «{new}» en lugar de «{old}».",
    "memory.saved": "Guardado en la memoria: «{new}».",
    "memory.note": "Datos sobre {name} que te pidió recordar en otras conversaciones (con sus palabras); úsalos si vienen al caso. Sobre su vida no sabes nada más.\n{memories}",
    "memory.note_empty": "De {name} no recuerdas nada de otras conversaciones: no te inventes datos sobre su vida.",
    "docs.indexing": "indexando {file}…",
    "docs.unreadable_file": "no se ha podido leer ({error})",
    "conversation.default_title": "Conversación",
    "conversation.you": "Tú",
    "conversation.exported": "Exportada de Echo el {day} a las {hour}.",
    "attach.damaged": "está dañado o protegido ({error}).",
    "attach.no_text": "no tiene texto que pueda leer.",
    "attach.cut": "[Adjunto cortado: solo el principio ({shown} de {total} caracteres). Si hace falta más, usa leer_archivo desde la parte {part}.]",
    "attach.start": "Archivo adjunto",
    "attach.end": "Fin de",
    "attach.only_start": "solo el principio",
    "attach.folder": "carpeta",
    "google.offline": "No puedo hablar con Google: {error}",
    "google.bad_answer": "El script de Google no ha respondido bien: revisa que esté implementado como aplicación web con acceso para 'Cualquier usuario'.",
    "google.untitled": "(sin título)",
    "google.missing_env": "Faltan GOOGLE_SCRIPT_URL y GOOGLE_SCRIPT_KEY en .env (mira el README).",
    "google.not_working": "No funciona: {error}",
    "google.working": "Todo bien: {count} eventos en los próximos 30 días.",
    "google.not_enabled": "Falta activarlo: pon 'google_calendar: enabled: true' en config.local.yaml",
}
