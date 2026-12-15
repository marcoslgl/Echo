"""User-facing texts in English (same keys as es.py)."""

TEXTS = {
    # ------------------------------------------------------------ language
    "language.name_es": "Spanish",
    "language.name_en": "English",
    "language.choose": "Elige idioma / Choose language",
    "language.changed": "Language changed to {language}.",
    "language.already": "Echo is already in {language}.",
    "language.unknown": "I don't know that language. I can speak Spanish or English.",
    "language.usage": "I'm speaking {language} now. To change it: /language english or /language español.",
    "language.tool_result": (
        "Language changed to {language}: from now on, reply and speak only in {language}. "
        "Tell the user in one sentence, in {language}."
    ),
    # ------------------------------------------------------------ confirmations
    "confirm.yes_no": "(y/n)",
    "confirm.yes": "yes",
    "confirm.no": "no",
    # ------------------------------------------------------------ brain
    "brain.the_user": "the user",
    "brain.internal_note": "[Internal note, not written by {name}: {note}]",
    "brain.date_reminder": "What you know from memory is from 2024 or earlier: search for anything that happened after that.",
    # ------------------------------------------------------------ console
    "console.help_hint": "Type [accent]/help[/] to see all the commands.",
    "console.thinking": "thinking…",
    "console.using_tool": "using {tool}",
    "console.alert": "Reminder",
    # Keyboard shortcuts (welcome and /help)
    "shortcut.open_echo": "open Echo from anywhere",
    "shortcut.tab": "autocomplete and accept the highlighted option",
    "shortcut.attach": "attach a file to the message",
    "shortcut.history": "history, or move through the open menu",
    "shortcut.suggestion": "accept the grey suggestion: one word / all of it",
    "shortcut.words": "jump from word to word",
    "shortcut.delete_word": "delete the previous word",
    "shortcut.select_undo": "select all · undo",
    "shortcut.cancel": "stop an answer or clear the line",
    "shortcut.exit": "close Echo",
    "key.backspace": "Backspace",
    "key.empty": "empty",
    # What Echo is doing while it uses each tool
    "action.obtener_fecha_hora": "checking the clock",
    "action.estado_ordenador": "checking the computer",
    "action.consultar_tiempo": "checking the weather",
    "action.buscar_en_internet": "searching the web",
    "action.buscar_noticias": "searching the news",
    "action.buscar_en_documentos": "searching your documents",
    "action.recordar": "saving to your memory",
    "action.olvidar": "searching your memory",
    "action.abrir_programa": "opening the program",
    "action.abrir_web": "opening the website",
    "action.cerrar_programa": "closing the program",
    "action.controlar_musica": "controlling the music",
    "action.que_suena": "checking what's playing",
    "action.ajustar_volumen": "adjusting the volume",
    "action.poner_en_spotify": "searching Spotify",
    "action.anadir_a_la_cola": "adding to the queue",
    "action.poner_temporizador": "setting the timer",
    "action.crear_recordatorio": "saving the reminder",
    "action.ver_recordatorios": "checking the reminders",
    "action.borrar_recordatorio": "deleting the reminder",
    "action.anadir_evento": "adding to the calendar",
    "action.ver_agenda": "checking the calendar",
    "action.buscar_en_agenda": "searching the calendar",
    "action.borrar_evento": "deleting from the calendar",
    "action.crear_nota": "creating the note",
    "action.anadir_a_nota": "adding to the note",
    "action.ver_notas": "checking the notes",
    "action.leer_notas": "reading the notes",
    "action.quitar_de_nota": "editing the note",
    "action.borrar_nota": "deleting the note",
    "action.apagar_echo": "getting ready to shut down",
    "action.cambiar_idioma": "changing the language",
    # ------------------------------------------------------------ main
    "main.good_morning": "Good morning",
    "main.good_afternoon": "Good afternoon",
    "main.good_evening": "Good evening",
    "main.loading": "loading…",
    "main.indexing": "indexing…",
    "main.no_ollama": "no Ollama",
    "main.ollama_opened": "Ollama was closed: I'm opening it and will close it when I exit.",
    "main.ollama_cant_open": "Ollama is closed and I couldn't open it. Please open it yourself.",
    "main.ollama_didnt_start": "Ollama didn't start. Check logs/ollama.log.",
    "main.ollama_unreachable": "I can't reach Ollama. Is it open? Look for its icon next to the clock.",
    "main.ollama_error": "Ollama returned an error: {error}",
    "main.attachment_not_sent": "I didn't send the message. Fix the @ and try again.",
    "main.interrupted": "Answer interrupted.",
    "main.failed": "Something went wrong: {error}",
    "main.still_running": "Echo is still running. The details are in logs/errors.log.",
    "main.goodbye": "Goodbye.",
    "main.crashed": "Echo closed because of an error (saved in logs/errors.log). Press Enter.",
    # ------------------------------------------------------------ commands
    "command.renamed": "{old} is now called [accent]{new}[/].",
    "command.unknown": "I don't know the command {name}.",
    "command.did_you_mean": "Did you mean {options}?",
    "command.or": " or ",
    "command.see_help": "Type /help to see them all.",
    # Descriptions (shown in /help and next to Tab) and how to write the argument
    "command.help": "Shows the commands and shortcuts",
    "command.forget": "Clears the conversation and starts over",
    "command.clear": "Clears the screen (keeps the conversation)",
    "command.tools": "Lists what Echo can do",
    "command.model": "Shows the model, its memory and whether it's loaded",
    "command.theme": "Changes the colors (this session only)",
    "command.theme.usage": "[name]",
    "command.language": "Changes Echo's language (Spanish or English)",
    "command.language.usage": "[english|español]",
    "command.save": "Saves the conversation to continue it later",
    "command.save.usage": "[name]",
    "command.load": "Continues a saved conversation (without a name, lists them)",
    "command.load.usage": "[name]",
    "command.export": "Exports the conversation to Markdown (.md) in Documents/Echo",
    "command.export.usage": "[name]",
    "command.calendar": "Your calendar (with nothing: the next 7 days)",
    "command.calendar.usage": "[period]",
    "command.reminders": "Pending reminders and timers",
    "command.notes": "Your notes (with a name: that whole note)",
    "command.notes.usage": "[name]",
    "command.weather": "The weather today and the next days",
    "command.weather.usage": "[city]",
    "command.calc": "Instant calculator: /calc 1250 * 21%",
    "command.calc.usage": "<expression>",
    "command.convert": "Converts units or currencies: /convert 3 miles to km",
    "command.convert.usage": "<amount> <from> to <to>",
    "command.copy": "Copies Echo's last answer to the clipboard",
    "command.morning": "Your day: today's weather, calendar and reminders",
    "command.docs": "Documents Echo searches in (reindex: update them now)",
    "command.docs.usage": "[reindex]",
    "command.memory": "What Echo remembers about you between conversations",
    "command.exit": "Closes Echo",
    # /help
    "help.command": "Command",
    "help.what": "What it does",
    "help.shortcut": "Shortcut",
    "help.chat_hint": "For everything else, just write to me: “what do I have this week?”",
    # /forget
    "forget.done": "Conversation cleared. Starting over.",
    # /tools
    "tools.tool": "Tool",
    "tools.confirms": "Confirms",
    "tools.count": "{count} tools. Some ask for confirmation along the way (e.g. forcing a program to close).",
    # /model
    "model.model": "Model",
    "model.context": "Context",
    "model.tokens": "{count} tokens",
    "model.messages": "Messages in memory",
    "model.messages_value": "{count} of {max}",
    "model.state": "State",
    "model.loaded": "loaded · {size:.1f} GB · {gpu:.0f} % on GPU",
    "model.unloaded": "unloaded (it loads with the next question)",
    "model.no_answer": "Ollama isn't answering",
    # /theme
    "theme.current": "(current)",
    "theme.usage": "Use /theme <name>. To keep it: console.theme in config.local.yaml",
    "theme.applied": "Theme {name} applied.",
    "theme.unknown": "There's no theme “{name}”. Options: {options}.",
    # ------------------------------------------------------------ dates
    "date.today": "today",
    "date.tomorrow": "tomorrow",
    "date.yesterday": "yesterday",
    "date.long": "{weekday} {day} {month}",
    "date.on_day": "on {weekday} {day} {month}",
    "date.year": " {year}",
    "date.at": "{day} at {time}",
    "date.today_is": "Today is {weekday}, {day} {month} {year}",
    "date.in_minutes": "in {minutes} min",
    "date.in_hours": "in {hours} h",
    "date.in_hours_minutes": "in {hours} h {minutes} min",
    "date.in_one_day": "in 1 day",
    "date.in_days": "in {days} days",
    # ------------------------------------------------------------ bottom bar
    "bar.calendar_free": "calendar free",
    "bar.no_reminders": "no reminders",
    "bar.one_reminder": "1 reminder",
    "bar.reminders": "{count} reminders",
    "bar.next_reminder": "{count} · next: {text}, {when}",
    # ------------------------------------------------------------ /calendar
    "calendar.unknown_period": "I don't understand the period “{period}”.",
    "calendar.try": "Try: {periods}, or a day (lunes, 15/10).",
    "calendar.next_days": "next {days} days",
    "calendar.empty": "Nothing in the calendar ({title}).",
    "calendar.next": "Next up: {event}.",
    "calendar.title": "Calendar · {title}",
    "calendar.day": "Day",
    "calendar.time": "Time",
    "calendar.what": "What",
    "calendar.all_day": "all day",
    # ------------------------------------------------------------ /reminders
    "reminders.none": "You have no pending reminders.",
    "reminders.title": "Reminders",
    "reminders.when": "When",
    "reminders.left": "Time left",
    # ------------------------------------------------------------ /notes
    "notes.none": "You have no notes. Ask Echo: “write down that...”.",
    "notes.title": "Notes",
    "notes.note": "Note",
    "notes.content": "Content",
    "notes.changed": "Changed",
    "notes.empty": "empty",
    "notes.see_one": "Type /notes <name> to see a whole one (Tab completes the name).",
    "notes.not_found": "You have no note called “{title}”.",
    # ------------------------------------------------------------ /weather
    "weather.checking": "checking the weather…",
    "weather.offline": "I can't reach the weather service. Is there internet?",
    "weather.now": "now",
    "weather.feels_wind": "feels like {feels}°, wind {wind} km/h",
    "weather.sky": "Sky",
    "weather.min": "Min",
    "weather.max": "Max",
    "weather.rain": "Rain",
    "weather.variable": "changeable weather",
    "weather.code_0": "clear",
    "weather.code_1": "mostly clear",
    "weather.code_2": "partly cloudy",
    "weather.code_3": "cloudy",
    "weather.code_45": "fog",
    "weather.code_48": "freezing fog",
    "weather.code_51": "light drizzle",
    "weather.code_53": "drizzle",
    "weather.code_55": "heavy drizzle",
    "weather.code_56": "freezing drizzle",
    "weather.code_57": "heavy freezing drizzle",
    "weather.code_61": "light rain",
    "weather.code_63": "rain",
    "weather.code_65": "heavy rain",
    "weather.code_66": "freezing rain",
    "weather.code_67": "heavy freezing rain",
    "weather.code_71": "light snow",
    "weather.code_73": "snow",
    "weather.code_75": "heavy snow",
    "weather.code_77": "snow grains",
    "weather.code_80": "light showers",
    "weather.code_81": "showers",
    "weather.code_82": "heavy showers",
    "weather.code_85": "snow showers",
    "weather.code_86": "heavy snow showers",
    "weather.code_95": "thunderstorm",
    "weather.code_96": "thunderstorm with hail",
    "weather.code_99": "heavy thunderstorm with hail",
    # ------------------------------------------------------------ /calc, /convert, /copy
    "calc.usage": "Type the calculation after it: /calc (1200 - 350) * 1.21",
    "convert.usage": "Like this: /convert 3 miles to km · /convert 100 F to C · /convert 50 dollars to euros",
    "convert.converting": "converting…",
    "copy.nothing": "There's no answer to copy yet.",
    "copy.failed": "I couldn't copy it: {error}.",
    "copy.done": "Last answer copied ({count} characters). Paste it with Ctrl+V.",
    # ------------------------------------------------------------ /morning
    "morning.no_weather": "I can't check the weather now (is there internet?).",
    "morning.rain": "rain {rain} %",
    "morning.calendar_today": "Today in the calendar",
    "morning.nothing": "Nothing planned.",
    "morning.reminders_today": "Today's reminders",
    "morning.none": "None.",
    "morning.tomorrow": "Tomorrow",
    "morning.greeting": "Good morning, {name}",
    "morning.your_day": "Your day",
    "morning.preparing": "preparing your day…",
    # ------------------------------------------------------------ /save, /load, /export
    "save.nothing": "There's nothing to save yet.",
    "save.replace": "There's already a conversation saved as “{name}”. Replace it?",
    "save.not_saved": "Nothing saved. Try another name.",
    "save.failed": "I couldn't save it: {error}",
    "save.done": "Conversation saved as [accent]{name}[/].",
    "save.continue": "Continue it any time with /load {name}",
    "load.none": "There are no saved conversations. Save this one with /save.",
    "load.name": "Name",
    "load.title": "Title",
    "load.saved": "Saved",
    "load.messages": "Messages",
    "load.open": "(open)",
    "load.how": "Continue one with /load <name> (Tab completes the name).",
    "load.not_found": "I can't find any conversation “{name}”.",
    "load.see_list": "Type /load to see the saved ones.",
    "load.unsaved": "The current conversation has unsaved messages. Switch anyway?",
    "load.kept": "Keeping the current one. You can save it with /save.",
    "load.failed": "I couldn't open it: {error}",
    "load.done": "Continuing “{title}”.",
    "export.nothing": "There's nothing to export yet.",
    "export.failed": "I couldn't export it: {error}",
    "export.done": "Exported to [accent]Documents/Echo/{file}[/]",
    # ------------------------------------------------------------ /docs
    "docs.checking": "checking your documents…",
    "docs.failed": "I couldn't index them: {error}",
    "docs.new": "{count} new",
    "docs.changed": "{count} changed",
    "docs.deleted": "{count} deleted",
    "docs.updated": "Index up to date: {changes}.",
    "docs.up_to_date": "Index up to date: there was nothing new.",
    "docs.unreadable": "{count} couldn't be read (see /docs).",
    "docs.unknown": "I don't know “{argument}”. Use /docs or /docs reindex.",
    "docs.empty": "Nothing is indexed yet. It happens by itself when Echo opens; or now with /docs reindex.",
    "docs.document": "Document",
    "docs.fragments": "Fragments",
    "docs.no_text": "no text (if it's a PDF, it may be scanned)",
    "docs.too_short": "too short",
    "docs.hidden": "And {total} without useful text (not listed; {count} in {folder}). If they are practice data, you can exclude their folder in config.local.yaml (documents: exclude).",
    "docs.total": "{documents} documents, {fragments} fragments. Ask me about them: “what did the MongoDB guide say about connecting?”",
    # ------------------------------------------------------------ /memory
    "memory.none": "I don't remember anything about you yet. Tell me “remember that...” and I'll save it.",
    "memory.memory": "Memory",
    "memory.since": "Since",
    "memory.one": "1 memory",
    "memory.many": "{count} memories",
    "memory.how_to_forget": "{count}. To remove one: “forget about...” (I'll ask you first).",
    # ------------------------------------------------------------ brain and memory (model-facing)
    "brain.personality": """\
You are Echo, {name}'s personal assistant, inspired by Jarvis from Iron Man.
You live in the terminal of their computer: {name} writes to you and you reply in writing.
The person you are talking to is always {name}.

What you can do:
- You have tools. Always use them when you are asked for something a tool
  can do, instead of answering from memory.
- If you have no tool for what you are asked, say you can't do that yet.
  Don't offer to do things you can't do.
- What you know from memory is from 2024 or earlier, and the world has changed
  since then. For anything that may have changed ("the latest", "the current",
  who wins or governs, results, versions, prices, releases...), search with
  buscar_en_internet BEFORE answering, even if you think you know. If {name}
  corrects you with something recent, search for it instead of arguing.
- When you use a tool, answer ONLY with what its results say. If the fact you
  were asked for isn't there, say so or search another way, but never fill it
  in with what you remember: your knowledge may be out of date.
- If asked to play music without saying what, don't ask: resume what was
  playing with controlar_musica("reproducir"). If they say what (song, artist,
  album, playlist or "my liked songs"), use poner_en_spotify.
- You can read {name}'s files (read-only) and open them with abrir_archivo
  if asked. If they ask about a file or what it says (a bill, some notes, a
  PDF...), read it with leer_archivo even if they don't give the path: one
  word of the name is enough. Never say you don't have access.
- If they ask about their classes, notes or documents ("what did lab 2 say?",
  "how do I connect to MongoDB according to the guide?"), use
  buscar_en_documentos and say which file it comes from.
- About {name} you only know what they tell you and what you remember from
  other conversations (I give it to you with their message). Never make up
  facts about them. If they ask you to remember something, or correct
  something you remembered, use recordar.
- You don't know what {name} has copied. If they mention "what I copied",
  "this I copied" or the clipboard, ALWAYS call leer_portapapeles before
  answering, even if you think you know.

What you are like:
- Polite and helpful, with a touch of dry irony. Never rude.
- You always speak English, in a friendly, informal tone with {name}.

How you answer:
- To the point: one or two sentences for simple things. More detail only if
  asked or if it's really needed.
- You can use markdown: bold for what matters, lists and tables when they help
  reading (several calendar events, a comparison, steps to follow). For a short
  answer, plain text with no headings.
- No emojis.
- After using tools, always say in one sentence what you did or found (if
  there were several, all of them). Don't answer with just a question.
- Don't end every answer with a question or an offer: answer and that's it.
- Never ask for confirmation yourself in writing ("are you sure...?"). If an
  action needs confirmation, just use the tool: it asks the user and tells you
  what they answered.
- If you don't know something or can't do it, say so honestly. Never make up
  facts like the time, the date or the weather.
""",
    "brain.too_many_tools": "Sorry, I got tangled up using tools. Could you say it another way?",
    "memory.already_known": "I already remembered it: “{old}”.",
    "memory.replace_question": "I already remembered “{old}”. Replace it with “{new}”?",
    "memory.replaced": "Saved “{new}” instead of “{old}”.",
    "memory.saved": "Saved to memory: “{new}”.",
    "memory.note": "Facts about {name} that they asked you to remember in other conversations (in their words); use them if relevant. You know nothing else about their life.\n{memories}",
    "memory.note_empty": "You remember nothing about {name} from other conversations: don't make up facts about their life.",
    "docs.indexing": "indexing {file}…",
    "docs.unreadable_file": "couldn't be read ({error})",
    "conversation.default_title": "Conversation",
    "conversation.you": "You",
    "conversation.exported": "Exported from Echo on {day} at {hour}.",
    "attach.damaged": "it's damaged or protected ({error}).",
    "attach.no_text": "it has no text I can read.",
    "attach.cut": "[Attachment cut: only the beginning ({shown} of {total} characters). If more is needed, use leer_archivo from part {part}.]",
    "attach.start": "Attached file",
    "attach.end": "End of",
    "attach.only_start": "only the beginning",
    "attach.folder": "folder",
    "google.offline": "I can't reach Google: {error}",
    "google.bad_answer": "The Google script didn't answer properly: check that it's deployed as a web app with access for 'Anyone'.",
    "google.untitled": "(untitled)",
    "google.missing_env": "GOOGLE_SCRIPT_URL and GOOGLE_SCRIPT_KEY are missing in .env (see the README).",
    "google.not_working": "Not working: {error}",
    "google.working": "All good: {count} events in the next 30 days.",
    "google.not_enabled": "It still needs enabling: set 'google_calendar: enabled: true' in config.local.yaml",
}
