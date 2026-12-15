"""What the tools tell the model (and some questions to the user), in Spanish,
and the tools' descriptions in Spanish.

TEXTS has the same keys as tools_en.py. DESCRIPTIONS has one entry per tool,
written like its docstring (first the description, then "Args:" with the same
parameters): the model sees these instead of the English docstrings when Echo
speaks Spanish. The tool and parameter names stay in English.
"""

TEXTS = {
    # ------------------------------------------------------------ shared
    "tools.cancelled": (
        "Acción cancelada: el usuario ha dicho que no. Díselo en una frase, sin "
        "repetirla ni ofrecerte a hacerla otra vez."
    ),
    "tools.unknown": "Error: no existe ninguna herramienta llamada '{name}'.",
    "tools.failed": "Error al ejecutar '{name}': {error}",
    "tools.day_not_understood": (
        "No entiendo el día '{day}'. Si el usuario ya ha dicho la fecha, vuelve a "
        "llamar a la herramienta con el día en formato DD/MM (p. ej. '16/10'). "
        "Pregúntale solo si de verdad no ha dicho qué día."
    ),
    "tools.copies_question": "Hay {count} copias iguales de '{item}'. ¿Borro una y dejo las demás?",
    "tools.copy_deleted": "Borrada una copia repetida de: {item}.",
    # ------------------------------------------------------------ system
    "system.date_time": "{date}. Son las {time}.",
    "system.usage": "CPU al {cpu} %. Memoria RAM: {used} GB usados de {total} GB ({percent} %).",
    "system.no_battery": "Este ordenador no tiene batería.",
    "system.battery": "Batería al {percent} %, {plugged}.",
    "system.plugged": "enchufado",
    "system.unplugged": "sin enchufar",
    # ------------------------------------------------------------ control
    "control.question": "¿Me apago?",
    "control.closing": "Echo se cerrará al terminar esta respuesta. Despídete en una frase corta.",
    # ------------------------------------------------------------ documents (RAG)
    "rag.failed": "No he podido buscar en los documentos: {error}",
    "rag.nothing": (
        "No hay nada sobre eso en los documentos del usuario. Díselo; no lo "
        "completes con lo que tú sepas."
    ),
    "rag.source": "Fuente",
    "rag.header": "Fragmentos de los documentos del usuario:",
    "rag.footer": (
        "Responde SOLO con lo que digan estos fragmentos y di de qué archivo "
        "lo sacas (el nombre, sin la carpeta). Si no responden a la pregunta, dilo."
    ),
    # ------------------------------------------------------------ memory
    "memory_tool.missing": "Falta qué hay que recordar.",
    "memory_tool.save_failed": "No he podido guardarlo: {error}",
    "memory_tool.search_failed": "No he podido mirar la memoria: {error}",
    "memory_tool.nothing": "No recuerdo nada sobre '{text}'.",
    "memory_tool.question": "¿Olvido {list}?",
    "memory_tool.forgotten": "Olvidado: {list}.",
    # ------------------------------------------------------------ web
    "web.failed": "La búsqueda ha fallado (DuckDuckGo no responde). Díselo al usuario; no respondas de memoria.",
    "web.nothing": "No he encontrado nada sobre '{query}'.",
    "web.source": "Fuente",
    "web.news_failed": "La búsqueda de noticias ha fallado (DuckDuckGo no responde). Díselo al usuario.",
    "web.no_news": "No he encontrado noticias sobre '{topic}'.",
    "web.unknown_date": "fecha desconocida",
    # ------------------------------------------------------------ weather
    "weather_tool.no_city": "No sé de qué ciudad. Pide al usuario que la diga o que la ponga en config.local.yaml.",
    "weather_tool.unknown_city": "No encuentro ninguna ciudad llamada '{city}'.",
    "weather_tool.now": (
        "Tiempo en {place} ahora: {sky}, {temperature} grados (sensación de {feels}), "
        "viento de {wind} km/h."
    ),
    "weather_tool.day": "{day}: {sky}, entre {low} y {high} grados, {rain} % de probabilidad de lluvia.",
    "weather_tool.default_city": ": se usará la del usuario, {city}",
    # ------------------------------------------------------------ apps
    "apps.unknown": "No tengo '{name}' en la lista de programas. Puedo abrir: {available}.",
    "apps.opened": "He abierto {name}.",
    "apps.bad_address": "No puedo abrir '{address}': solo abro páginas web normales (http o https).",
    "apps.opened_website": "He abierto {address} en el navegador.",
    # ------------------------------------------------------------ close
    "close.unknown": "No tengo '{name}' en la lista de programas que puedo cerrar.",
    "close.not_open": "{name} no está abierto (o no he encontrado su proceso).",
    "close.closed": "He cerrado {name}.",
    "close.force_question": "{name} no se ha cerrado. ¿Lo cierro a la fuerza? Se perderá lo que no esté guardado",
    "close.not_forced": (
        "{name} sigue abierto y el usuario no quiere forzarlo. Puede que esté "
        "preguntando si guardar algo. No lo intentes otra vez."
    ),
    "close.failed": "Ni a la fuerza he podido cerrar {name}.",
    "close.forced": "He cerrado {name} a la fuerza.",
    # ------------------------------------------------------------ open a file
    "open_file.refused": (
        "No abro archivos '{extension}' por seguridad (podrían ejecutarse). Solo "
        "documentos, imágenes, audio, vídeo y carpetas."
    ),
    "open_file.no_extension": "sin extensión",
    "open_file.failed": "No he podido abrir '{file}': {error}",
    "open_file.folder_opened": "Abierta la carpeta '{file}'.",
    "open_file.opened": "Abierto '{file}'.",
    # ------------------------------------------------------------ calculator
    "calculator.big_exponent": "el exponente es demasiado grande",
    "calculator.big_factorial": "el factorial es demasiado grande",
    "calculator.too_big": "el resultado es demasiado grande",
    "calculator.only": "solo acepto números, operaciones (+ - * / ^ %) y funciones como raiz(), sen() o log()",
    "calculator.zero_division": "No puedo calcular «{expression}»: hay una división entre cero.",
    "calculator.badly_written": "está mal escrita",
    "calculator.failed": "No puedo calcular «{expression}»: {detail}.",
    # ------------------------------------------------------------ conversions
    "conversions.unknown_currency": "No tengo el cambio de {source} a {target}: ¿existe esa moneda?",
    "conversions.offline": "No puedo consultar el tipo de cambio ahora (¿hay internet?).",
    "conversions.no_rate": "No tengo el cambio de {source} a {target}.",
    "conversions.currency": (
        "{amount} {source} = {result} {target} (cambio del Banco Central Europeo del "
        "{date}: 1 {source} = {rate} {target})."
    ),
    "conversions.not_a_number": "La cantidad '{amount}' no es un número.",
    "conversions.different_kinds": "No se puede pasar de {source} ({source_kind}) a {target} ({target_kind}).",
    "conversions.unknown_unit": "No conozco la unidad o moneda '{unit}'.",
    "conversions.kind_length": "longitud",
    "conversions.kind_mass": "masa",
    "conversions.kind_volume": "volumen",
    "conversions.kind_time": "tiempo",
    "conversions.kind_speed": "velocidad",
    "conversions.kind_area": "superficie",
    "conversions.kind_data": "datos",
    "conversions.kind_energy": "energía",
    # ------------------------------------------------------------ files
    "files.folder_desktop": "Escritorio",
    "files.folder_documents": "Documentos",
    "files.folder_downloads": "Descargas",
    "files.missing": "Falta qué archivo.",
    "files.a_file": "archivo",
    "files.a_folder": "carpeta",
    "files.not_found": "No encuentro ningún {what} que se llame '{text}' en {folders}.",
    "files.several": "Hay varios: {list}. Pregunta al usuario cuál.",
    "files.not_allowed": "No tengo permiso para mirar '{text}'. Solo puedo leer en: {folders}.",
    "files.does_not_exist": "No existe '{file}'.",
    "files.is_folder": "es una carpeta",
    "files.is_file": "es un archivo",
    "files.page": "Página",
    "files.unknown_type": "no sé leer archivos {extension} (sí: texto, código, PDF y Word .docx)",
    "files.decimal_point": ",",
    "files.description": "{name} ({size}, cambiado el {date})",
    "files.missing_search": "Falta qué buscar.",
    "files.no_file_with": "No hay ningún archivo con '{text}' en {folders}.",
    "files.more": "... y {count} más.",
    "files.cannot_read": "No puedo leer {file}: {error}.",
    "files.damaged": "No puedo leer {file}: está dañado o protegido ({error}).",
    "files.no_text": "{file} no tiene texto que pueda leer (¿es un PDF escaneado?).",
    "files.part_header": "{file} (parte {part} de {total}):",
    "files.part_footer": (
        "[Esto es solo la parte {part} de {total}. Si resumes, di que es solo el "
        "principio. Lee la parte {next} solo si el usuario la pide.]"
    ),
    "files.end": "[Fin del archivo.]",
    "files.can_look": "Puedo mirar en: {folders}.",
    "files.folder": "carpeta",
    "files.empty": "{folder} está vacía.",
    # ------------------------------------------------------------ clipboard
    "clipboard.only_windows": "el portapapeles solo funciona en Windows",
    "clipboard.busy": "otro programa está usando el portapapeles; prueba otra vez",
    "clipboard.no_memory": "no hay memoria para copiar",
    "clipboard.refused": "Windows no ha aceptado el texto",
    "clipboard.cannot_read": "No puedo leer el portapapeles: {error}.",
    "clipboard.empty": "El portapapeles está vacío o lo copiado no es texto (una imagen, archivos...).",
    "clipboard.only_start": "Solo el principio: {shown} de {total} caracteres; dilo si resumes.",
    "clipboard.title": "📋 Portapapeles · {count} caracteres",
    "clipboard.copied_text": "Texto copiado",
    "clipboard.after_shown": (
        "Lo que ha pedido el usuario: «{request}»\n"
        "Hazlo ahora con este texto (resumir, traducir, corregir, explicar...) y da "
        "el resultado completo en el chat. El original ya le ha salido en pantalla: "
        "si solo preguntaba qué tiene copiado, no lo escribas otra vez, dile en una "
        "frase de qué trata."
    ),
    "clipboard.after_text": (
        "Ahora haz con este texto exactamente lo que ha pedido el usuario (resumir, "
        "traducir, corregir...) y da solo el resultado, sin repetir antes el texto. "
        "Si solo pregunta qué ha copiado, enséñaselo."
    ),
    "clipboard.more_lines": "… ({count} líneas más)",
    "clipboard.nothing_to_copy": "No hay nada que copiar.",
    "clipboard.cannot_copy": "No he podido copiar: {error}.",
    "clipboard.copied": "Copiado al portapapeles ({count} caracteres). Ya puede pegarlo con Ctrl+V.",
    # ------------------------------------------------------------ music and volume
    "media.pressed_play": "No había nada en pausa; he pulsado reproducir.",
    "media.no_player": "No hay ningún reproductor de música abierto.",
    "media.playing": "Reproduciendo en {app}.",
    "media.paused": "Pausado en {app}.",
    "media.next": "Siguiente canción.",
    "media.previous": "Canción anterior.",
    "media.restart": "Canción desde el principio.",
    "media.shuffle_on": "Modo aleatorio activado.",
    "media.shuffle_off": "Modo aleatorio desactivado.",
    "media.repeat_song": "Repitiendo esta canción.",
    "media.repeat_list": "Repitiendo la lista.",
    "media.repeat_off": "Sin repetir.",
    "media.bad_action": (
        "Acción '{action}' no válida. Usa: play, pause, next, previous, restart, "
        "shuffle_on, shuffle_off, repeat_song, repeat_list o repeat_off."
    ),
    "media.only_windows": "De momento solo sé controlar la música y el volumen en Windows.",
    "media.untitled": "algo sin título",
    "media.by": "{song}, de {artist}",
    "media.is_playing": "Está sonando {song}, en {app}.",
    "media.is_paused": "Está en pausa {song}, en {app}.",
    "media.volume_up": "He subido el volumen un {percent} %.",
    "media.volume_down": "He bajado el volumen un {percent} %.",
    "media.volume_set": "Volumen al {percent} %.",
    "media.muted": "Ordenador silenciado.",
    "media.unmuted": "Sonido activado.",
    "media.bad_volume_action": "Acción '{action}' no válida. Usa: up, down, set, mute o unmute.",
    # ------------------------------------------------------------ Spotify
    "spotify.by": "{name}, de {artists}",
    "spotify.music_by": "música de {name}",
    "spotify.the_playlist": "la playlist {name}",
    "spotify.not_configured": "Spotify no está configurado: falta SPOTIFY_CLIENT_ID en el archivo .env.",
    "spotify.bad_kind": "Tipo no válido. Usa song, artist, album, playlist o liked.",
    "spotify.missing": "Falta qué buscar.",
    "spotify.liked": "tus canciones que te gustan",
    "spotify.nothing": "No he encontrado nada en Spotify para '{search}'.",
    "spotify.no_device": "No encuentro ningún Spotify abierto donde ponerlo. Abre Spotify y repítelo.",
    "spotify.no_device_short": "No encuentro ningún Spotify abierto. Abre Spotify y repítelo.",
    "spotify.playing": "Poniendo {description}.",
    "spotify.song_not_found": "No he encontrado la canción '{search}'.",
    "spotify.queued": "Añadida a la cola: {description}.",
    # ------------------------------------------------------------ notes
    "notes_tool.empty_note": "vacía",
    "notes_tool.description": "Nota '{title}'. Contenido: {content}.",
    "notes_tool.not_found": "No hay ninguna nota llamada '{title}'.",
    "notes_tool.several": "Hay varias notas parecidas a '{title}': {options}. Pregunta al usuario cuál.",
    "notes_tool.missing_title": "Falta el título de la nota.",
    "notes_tool.exists": "Ya existe una nota llamada '{title}'. Usa add_to_note para añadirle cosas.",
    "notes_tool.saved": "Nota guardada. {note}",
    "notes_tool.missing_text": "Falta qué añadir.",
    "notes_tool.created_instead": "(no existía, así que la he creado)",
    "notes_tool.added": "Añadido. {note}",
    "notes_tool.none": "No hay ninguna nota guardada.",
    "notes_tool.missing_search": "Falta qué buscar.",
    "notes_tool.nothing": "No hay ninguna nota con '{text}'.",
    "notes_tool.written": "{note} (apuntada {day})",
    "notes_tool.remove_question": "¿Quito '{text}' de la nota '{title}'?",
    "notes_tool.not_in_note": "No hay nada con '{text}' en la nota '{title}'.",
    "notes_tool.removed": "Quitado. {note}",
    "notes_tool.delete_question": "¿Borro la nota '{title}'?",
    "notes_tool.delete_whole_question": "¿Borro la nota '{title}' entera?",
    "notes_tool.deleted": "Nota borrada: {title}.",
    # ------------------------------------------------------------ reminders
    "reminders_tool.was_for": "(era para {when})",
    "reminders_tool.bad_duration": "El temporizador tiene que durar entre 1 segundo y 24 horas.",
    "reminders_tool.timer": "Temporizador",
    "reminders_tool.timer_for": "Temporizador de {name}",
    "reminders_tool.timer_set": "Temporizador de {duration} puesto: avisaré a las {time}.",
    "reminders_tool.missing_text": "Falta qué hay que recordar.",
    "reminders_tool.missing_time": "Falta la hora (formato HH:MM). Pregunta al usuario a qué hora.",
    "reminders_tool.past": "Esa hora ya ha pasado. Pregunta al usuario para cuándo lo quiere.",
    "reminders_tool.saved": "Recordatorio guardado para {when}: {text}.",
    "reminders_tool.none": "No hay recordatorios pendientes.",
    "reminders_tool.missing_delete": "Falta qué recordatorio borrar.",
    "reminders_tool.not_found": "No hay ningún recordatorio con '{text}'.",
    "reminders_tool.delete_several_question": "¿Borro estos {count} recordatorios: {list}?",
    "reminders_tool.deleted_several": "Borrados {count} recordatorios: {list}.",
    "reminders_tool.several": (
        "Hay varios recordatorios con '{text}': {options}. Pregunta al usuario cuál, "
        "o vuelve a llamarla con all=true si quiere borrarlos todos."
    ),
    "reminders_tool.delete_question": "¿Borro el recordatorio '{item}'?",
    "reminders_tool.deleted": "Borrado: {text}.",
    # ------------------------------------------------------------ calendar
    "calendar_tool.google_delete_failed": (
        "No he podido borrarlo de Google Calendar ({error}). Sigue en la agenda: "
        "díselo al usuario para que lo intente cuando haya conexión."
    ),
    "calendar_tool.missing_title": "Falta qué evento es.",
    "calendar_tool.missing_day": "Falta el día. Pregunta al usuario qué día es.",
    "calendar_tool.bad_time": "Hora no válida (formato HH:MM). Pregunta al usuario a qué hora es.",
    "calendar_tool.added": "Apuntado en la agenda: {event}.",
    "calendar_tool.added_google": "Apuntado en la agenda y en Google Calendar: {event}.",
    "calendar_tool.added_offline": (
        "Apuntado en la agenda (sin conexión con Google Calendar: lo subiré en cuanto "
        "pueda): {event}."
    ),
    "calendar_tool.alert_question": "¿Quieres que te avise {minutes} minutos antes?",
    "calendar_tool.alert_text": "{title} a las {time}",
    "calendar_tool.alert_set": "También he puesto un aviso {when}.",
    "calendar_tool.bad_period": "No entiendo el periodo '{period}'.",
    "calendar_tool.nothing_next_days": "No hay nada en la agenda en los próximos {days} días.",
    "calendar_tool.nothing_in_period": "No hay nada en la agenda en ese periodo.",
    "calendar_tool.next": "Lo siguiente: {event}.",
    "calendar_tool.try_documents": "Si preguntaba por su horario de clases, búscalo también con search_documents.",
    "calendar_tool.missing_search": "Falta qué buscar.",
    "calendar_tool.not_found_search": (
        "No hay nada en la agenda con '{text}'. Si puede estar en sus documentos (un "
        "horario, una guía de clase...), búscalo con search_documents antes de responder."
    ),
    "calendar_tool.past": "Ya pasados",
    "calendar_tool.missing_delete": "Falta qué evento borrar.",
    "calendar_tool.not_found": "No hay ningún evento con '{text}' en la agenda.",
    "calendar_tool.delete_several_question": "¿Borro estos {count} eventos de la agenda: {list}?",
    "calendar_tool.deleted_several": "Borrados {count} eventos de la agenda: {list}.",
    "calendar_tool.several": (
        "Hay varios eventos con '{text}': {options}. Pregunta al usuario cuál quiere "
        "borrar, o vuelve a llamarla con all=true si quiere borrarlos todos."
    ),
    "calendar_tool.delete_question": "¿Borro de la agenda '{event}'?",
    "calendar_tool.deleted": "Borrado de la agenda: {title}.",
}


DESCRIPTIONS = {
    # ------------------------------------------------------------ system
    "get_date_time": "Devuelve la fecha y la hora actuales. Úsala siempre que pregunten qué hora es, qué día es hoy o la fecha.",
    "computer_status": "Devuelve el uso de CPU, de memoria RAM y la batería del ordenador. Úsala cuando pregunten cómo va el ordenador, si va cargado o cuánta batería queda.",
    "shut_down_echo": 'Apaga y cierra Echo, el propio asistente. Úsala cuando el usuario diga "apágate", "cierra Echo", "sal" o "desconéctate". Llámala directamente, sin preguntar tú antes: la propia herramienta pide confirmación al usuario. No sirve para cerrar otros programas.',
    "change_language": """Cambia el idioma en el que habla Echo (español o inglés). Úsala solo si pide cambiar de idioma: "cambia el idioma a inglés", "habla en inglés", "switch to English", "change the language".

    Args:
        new_language: "español" o "inglés" ("spanish" o "english").
    """,
    # ------------------------------------------------------------ documents and memory
    "search_documents": """Busca en los documentos del usuario (apuntes, guías, prácticas, PDFs y Word de sus clases...) los fragmentos que responden a una pregunta. Úsala cuando pregunte por algo de sus clases (también su horario de clases o fechas de exámenes), sus apuntes o "mis documentos", o por algo que solo puede estar en sus archivos, aunque no diga qué archivo.

    Args:
        question: La pregunta con palabras clave claras, por ejemplo "comandos de HDFS de la clase 5".
    """,
    "remember": """Guarda para siempre un dato sobre el usuario, para usarlo en otras conversaciones. Úsala cuando lo pida ("recuerda que...", "acuérdate de que...", "que no se te olvide que...") y cuando corrija algo que ya recordabas. Para citas o tareas con fecha usa la agenda o los recordatorios, no esto.

    Args:
        fact: El dato con lo que ha dicho, sin añadir nada, por ejemplo "Prefiere las respuestas cortas" o "Su club entrena los martes".
    """,
    "forget": """Borra de la memoria uno o varios datos que se guardaron con remember. Úsala cuando diga "olvida que...", "olvida lo de...". Llámala directamente, sin preguntar tú antes: la propia herramienta pide confirmación al usuario.

    Args:
        text: De qué trata lo que hay que olvidar, por ejemplo "pádel".
        all: true si quiere olvidar varios ("olvida todo lo del pádel"); si no, false.
    """,
    # ------------------------------------------------------------ internet and weather
    "web_search": """Busca en internet y devuelve los primeros resultados. Úsala para datos concretos (quién ganó algo, cuánto mide, cuándo fue...), para todo lo que haya podido cambiar desde 2024 ("el último", "el actual") o cualquier cosa que no sepas con seguridad. Responde con los datos concretos que encuentres; no mandes al usuario a mirar los enlaces.

    Args:
        query: Lo que hay que buscar, con palabras clave claras. Por ejemplo: altura torre Eiffel
    """,
    "search_news": """Busca noticias recientes sobre un tema (con fecha y medio). Úsala solo para saber la actualidad general de un tema: qué ha pasado hoy o estos días. Para un dato concreto usa web_search. Cuenta lo más relevante en dos o tres frases, sin listas.

    Args:
        topic: Tema de las noticias. Por ejemplo: inteligencia artificial
    """,
    "get_weather": """Da el tiempo actual y el pronóstico de los próximos días. Úsala siempre que pregunten por el tiempo, la temperatura, la lluvia o si hace frío o calor. Del resultado, cuenta SOLO el momento por el que preguntan (ahora, hoy, mañana...), no todos los días.

    Args:
        city: Ciudad por la que preguntan. Déjalo vacío ("") si no dicen ninguna{city}.
        days: Días de pronóstico (siempre se dan al menos hoy, mañana y pasado mañana): hasta 7 si preguntan por otro día de la semana.
    """,
    # ------------------------------------------------------------ programs and files
    "open_app": """Abre un programa del ordenador. Programas disponibles: {apps}.

    Args:
        name: Nombre del programa tal y como aparece en la lista de disponibles.
    """,
    "open_website": """Abre una página web en el navegador.

    Args:
        address: Dirección de la web, por ejemplo youtube.com o https://www.wikipedia.org
    """,
    "close_app": """Cierra un programa abierto. Programas disponibles: {closable_apps}. Si no se cierra, la herramienta ya pregunta al usuario si forzarlo.

    Args:
        name: Nombre del programa tal y como aparece en la lista de disponibles.
    """,
    "open_file": """Abre un archivo o una carpeta del usuario en su programa (PDF, Word, imagen, carpeta...) para que lo vea él. Úsala solo si pide abrirlo; para saber qué pone, usa read_file.

    Args:
        file: Ruta como "Escritorio/apuntes/tema1.pdf" o unas palabras de su nombre.
    """,
    "find_files": """Busca archivos del usuario por su nombre (en Documentos, Escritorio y Descargas). Úsala para "¿dónde tengo los apuntes de física?", "busca mis PDF de...".

    Args:
        text: Parte del nombre del archivo, p. ej. "fisica", "factura" o ".pdf".
    """,
    "read_file": """Lee un archivo del usuario (texto, código, PDF o Word) para resumirlo o responder sobre él. Solo lectura. Los largos van por partes.

    Args:
        path: La ruta que da find_files ("Escritorio/apuntes.txt") o, si no la sabes, una palabra del nombre ("factura"): la herramienta lo busca.
        part: Qué parte leer (1 la primera). Pide la siguiente solo si hace falta.
    """,
    "list_folder": """Lista lo que hay en una carpeta del usuario. Sin carpeta, dice qué carpetas puede mirar Echo.

    Args:
        folder: P. ej. "Descargas" o "Documentos/clase". Vacío ("") para ver las disponibles.
    """,
    "read_clipboard": 'Lee el texto que el usuario ha copiado (Ctrl+C). Úsala SIEMPRE que hable de "lo que he copiado", "esto que he copiado" o "el portapapeles" (verlo, resumirlo, traducirlo, corregirlo...): no pidas que te lo pegue.',
    "copy_to_clipboard": """Copia un texto al portapapeles (sustituye lo que el usuario tuviera copiado). Úsala SOLO si lo pide expresamente: "cópiame eso", "cópialo", "copia el resumen". Para traducir, resumir o corregir, responde en el chat y NO copies.

    Args:
        text: El texto exacto que hay que copiar.
    """,
    # ------------------------------------------------------------ calculations
    "calculate": """Hace una cuenta exacta. Úsala SIEMPRE que haya que calcular algo (sumas, precios, porcentajes, potencias, raíces...): nunca calcules de cabeza. Da el resultado tal cual.

    Args:
        expression: La cuenta, p. ej. "(1200 - 350) * 1.21", "15% de 80", "raiz(144)", "2^10". Funciones: raiz, sen, cos y tan (en grados), log, ln, abs, redondear y factorial. Constantes: pi y e.
    """,
    "convert": """Convierte unidades (longitud, peso, volumen, tiempo, velocidad, superficie, datos, energía, temperatura) o monedas con el cambio del día. Úsala SIEMPRE para convertir; no lo calcules de cabeza.

    Args:
        amount: El número a convertir, p. ej. 3 o 2.5.
        source: Unidad o moneda de origen tal cual la dicen: "millas", "kg", "grados fahrenheit", "dólares", "USD"...
        target: Unidad o moneda de destino: "km", "libras", "celsius", "euros", "EUR"...
    """,
    # ------------------------------------------------------------ music
    "control_music": """Controla la música o el vídeo que suena en el ordenador (Spotify, YouTube...). Úsala para pausar, reanudar, quitar la pausa, poner o seguir con la música, pasar de canción, volver a la anterior, empezar la canción de nuevo, el modo aleatorio y repetir.

    Args:
        action: Una de: "play" (también para reanudar, quitar la pausa o poner música sin decir cuál), "pause", "next", "previous", "restart" (desde el principio), "shuffle_on", "shuffle_off", "repeat_song", "repeat_list", "repeat_off".
    """,
    "now_playing": "Dice qué canción o vídeo está sonando (título y artista) y si está en pausa. Úsala cuando pregunten qué canción es, quién la canta o qué está sonando.",
    "set_volume": """Cambia el volumen general del ordenador: subir, bajar, ponerlo a un porcentaje, silenciarlo o quitar el silencio.

    Args:
        action: Una de: "up" (subir), "down" (bajar), "set" (ponerlo a un porcentaje exacto), "mute" (silenciar), "unmute" (quitar el silencio).
        percent: Para "set", el volumen final (0 a 100). Para "up" o "down", cuánto (10 si no lo dicen). Para el resto, 0.
    """,
    "play_on_spotify": """Pone en Spotify una canción, un artista, un álbum o una playlist concretos, o mis canciones que me gustan. Úsala cuando digan QUÉ quieren escuchar. Para pausar, pasar de canción o reanudar sin decir qué, usa control_music.

    Args:
        search: Lo que hay que buscar. Para canciones y álbumes incluye SIEMPRE el artista si lo dicen, por ejemplo "Scarface James Gabarres" o "Un Verano Sin Ti Bad Bunny". Para artistas, su nombre ("Camin"); para playlists, su nombre ("gym"). Vacío ("") para kind liked.
        kind: Uno de: "song" (canción), "artist" (artista), "album", "playlist" (busca primero entre las mías) o "liked" (mis canciones que me gustan).
    """,
    "add_to_queue": """Añade una canción a la cola de Spotify, para que suene después de la actual. Úsala cuando pidan añadir o poner a continuación una canción.

    Args:
        search: Canción a buscar, mejor con el artista, por ejemplo "Santo Camin".
    """,
    # ------------------------------------------------------------ reminders
    "set_timer": """Pone un temporizador que avisa cuando pasa el tiempo. Úsala para "pon un temporizador de 10 minutos", "avísame en 30 segundos", "temporizador de hora y media"...

    Args:
        hours: Horas de duración (0 si no hay).
        minutes: Minutos de duración (0 si no hay).
        seconds: Segundos de duración (0 si no hay).
        name: Para qué es, por ejemplo "pasta". Vacío ("") si no lo dicen.
    """,
    "create_reminder": """Crea un recordatorio que avisará en un momento concreto. Úsala para "recuérdame mañana a las 10 llamar al médico", "recuérdame el lunes...", "recuérdame en 20 minutos sacar la ropa"...

    Args:
        text: Qué hay que recordar, por ejemplo "Llamar al médico".
        day: Tal cual lo dicen: "hoy", "mañana", "pasado mañana", un día de la semana ("lunes") o una fecha ("2026-10-15" o "15/10"). Vacío ("") si dicen "dentro de X minutos".
        time: Hora en formato 24 h "HH:MM", por ejemplo "09:30" o "18:00". Vacío ("") si dicen "dentro de X minutos".
        in_minutes: Si dicen "dentro de X minutos u horas", los minutos (2 horas = 120). 0 si dan día y hora.
    """,
    "list_reminders": "Lista los recordatorios y temporizadores pendientes. Úsala cuando pregunten qué recordatorios tienen.",
    "delete_reminder": """Borra o cancela uno o varios recordatorios o temporizadores pendientes, buscándolos por lo que dicen. Llámala directamente, sin preguntar tú antes: la propia herramienta pide confirmación al usuario.

    Args:
        text: Palabras del recordatorio, por ejemplo "médico" o "temporizador".
        all: true si quiere borrar TODOS los que coinciden ("borra los dos", "quita todos los temporizadores"); si no, false.
    """,
    # ------------------------------------------------------------ calendar
    "add_event": """Apunta un evento en la agenda (examen, cita médica, cumpleaños...). Úsala cuando digan "apunta", "tengo un examen el...", "añade a la agenda"...

    Args:
        title: Qué es, por ejemplo "Examen de física" o "Cita con el dentista".
        day: Tal cual lo dicen: "mañana", "pasado mañana", un día de la semana ("lunes") o una fecha ("2026-10-15" o "15/10").
        time: Hora en formato 24 h "HH:MM", por ejemplo "09:00", SOLO si la dicen. Si no dicen hora, vacío (""): nunca te la inventes.
    """,
    "view_calendar": """Dice qué eventos hay en la agenda en un periodo. Úsala para "¿qué tengo en la agenda?", "¿qué tengo hoy?", "¿qué tengo esta semana?", "¿tengo algo el lunes?"...

    Args:
        period: "próximos días" si el usuario no dice ningún periodo (p. ej. "¿qué tengo en la agenda?", "¿qué tengo pendiente?"): mira los próximos 7 días. Si lo dice: "hoy", "mañana", "esta semana", "próxima semana", "fin de semana", "este mes", "próximo mes" o un día ("lunes", "15/10"). Usa "hoy" solo si dice "hoy".
    """,
    "search_calendar": """Busca eventos de la agenda por su nombre. Úsala para "¿cuándo es el examen de física?", "¿cuándo tenía el dentista?"...

    Args:
        text: Palabra o palabras a buscar, por ejemplo "física" o "dentista".
    """,
    "delete_event": """Borra uno o varios eventos de la agenda, buscándolos por su nombre. Llámala directamente, sin preguntar tú antes: la propia herramienta pide confirmación al usuario.

    Args:
        text: Palabras del evento tal y como las dice el usuario, por ejemplo "dentista", "examen de física" o "citas del 16".
        all: true si quiere borrar TODOS los que coinciden ("borra las dos", "borra todos los exámenes"); si no, false.
    """,
    # ------------------------------------------------------------ notes
    "create_note": """Apunta una nota nueva. Úsala para "apunta que...", "anota...", "haz una lista de...". Para añadir a una nota que ya existe usa add_to_note.

    Args:
        title: Título corto, por ejemplo "Wifi de los abuelos" o "Lista de la compra".
        content: Lo que hay que apuntar. Si es una lista, separa los elementos con comas: "leche, pan, huevos".
    """,
    "add_to_note": """Añade una o varias cosas a una nota que ya existe, por ejemplo "añade queso a la lista de la compra". Si la nota no existe, la crea.

    Args:
        title: Título de la nota (vale una parte: "compra" para "Lista de la compra").
        text: Lo que hay que añadir. Varias cosas separadas por comas: "queso, tomates".
    """,
    "list_notes": 'Lista todas las notas guardadas con su contenido. Úsala para "¿qué notas tengo?".',
    "search_notes": """Busca notas por palabras (en el título o en el contenido) y dice lo que pone. Úsala para "¿qué hay en la lista de la compra?", "¿qué apunté del wifi?"...

    Args:
        text: Palabra o palabras a buscar, por ejemplo "compra" o "wifi".
    """,
    "remove_from_note": """Quita una cosa de una nota, por ejemplo "quita la leche de la lista de la compra". Llámala directamente, sin preguntar tú antes: la propia herramienta pide confirmación al usuario.

    Args:
        title: Título de la nota (vale una parte: "compra").
        text: Lo que hay que quitar, por ejemplo "leche".
    """,
    "delete_note": """Borra una nota entera. Llámala directamente, sin preguntar tú antes: la propia herramienta pide confirmación al usuario.

    Args:
        title: Título de la nota (vale una parte: "wifi" para "Wifi de los abuelos").
    """,
}
