"""What the tools tell the model (and some questions to the user), in English.

The same keys as tools_es.py. The tools' English descriptions are their own
docstrings (in echo/tools/).
"""

TEXTS = {
    # ------------------------------------------------------------ shared
    "tools.cancelled": (
        "Action cancelled: the user said no. Tell them in one sentence, without "
        "repeating it or offering to do it again."
    ),
    "tools.unknown": "Error: there's no tool called '{name}'.",
    "tools.failed": "Error running '{name}': {error}",
    "tools.day_not_understood": (
        "I don't understand the day '{day}'. If the user already said the date, call "
        "the tool again with the day in DD/MM format (e.g. '16/10'). Ask them only if "
        "they really didn't say which day."
    ),
    "tools.copies_question": "There are {count} identical copies of '{item}'. Shall I delete one and keep the rest?",
    "tools.copy_deleted": "Deleted a repeated copy of: {item}.",
    # ------------------------------------------------------------ system
    "system.date_time": "{date}. It's {time}.",
    "system.usage": "CPU at {cpu} %. RAM: {used} GB used of {total} GB ({percent} %).",
    "system.no_battery": "This computer has no battery.",
    "system.battery": "Battery at {percent} %, {plugged}.",
    "system.plugged": "plugged in",
    "system.unplugged": "unplugged",
    # ------------------------------------------------------------ control
    "control.question": "Shall I shut down?",
    "control.closing": "Echo will close after this answer. Say goodbye in a short sentence.",
    # ------------------------------------------------------------ documents (RAG)
    "rag.failed": "I couldn't search the documents: {error}",
    "rag.nothing": (
        "There's nothing about that in the user's documents. Tell them; don't fill it "
        "in with what you know."
    ),
    "rag.source": "Source",
    "rag.header": "Fragments of the user's documents:",
    "rag.footer": (
        "Answer ONLY with what these fragments say and say which file it comes from "
        "(the name, without the folder). If they don't answer the question, say so."
    ),
    # ------------------------------------------------------------ memory
    "memory_tool.missing": "What to remember is missing.",
    "memory_tool.save_failed": "I couldn't save it: {error}",
    "memory_tool.search_failed": "I couldn't look at the memory: {error}",
    "memory_tool.nothing": "I don't remember anything about '{text}'.",
    "memory_tool.question": "Shall I forget {list}?",
    "memory_tool.forgotten": "Forgotten: {list}.",
    # ------------------------------------------------------------ web
    "web.failed": "The search failed (DuckDuckGo isn't answering). Tell the user; don't answer from memory.",
    "web.nothing": "I didn't find anything about '{query}'.",
    "web.source": "Source",
    "web.news_failed": "The news search failed (DuckDuckGo isn't answering). Tell the user.",
    "web.no_news": "I didn't find any news about '{topic}'.",
    "web.unknown_date": "unknown date",
    # ------------------------------------------------------------ weather
    "weather_tool.no_city": "I don't know which city. Ask the user to say it or to put it in config.local.yaml.",
    "weather_tool.unknown_city": "I can't find any city called '{city}'.",
    "weather_tool.now": "Weather in {place} now: {sky}, {temperature} degrees (feels like {feels}), wind of {wind} km/h.",
    "weather_tool.day": "{day}: {sky}, between {low} and {high} degrees, {rain} % chance of rain.",
    "weather_tool.default_city": ": the user's will be used, {city}",
    # ------------------------------------------------------------ apps
    "apps.unknown": "I don't have '{name}' in the list of programs. I can open: {available}.",
    "apps.opened": "I've opened {name}.",
    "apps.bad_address": "I can't open '{address}': I only open normal web pages (http or https).",
    "apps.opened_website": "I've opened {address} in the browser.",
    # ------------------------------------------------------------ close
    "close.unknown": "I don't have '{name}' in the list of programs I can close.",
    "close.not_open": "{name} isn't open (or I didn't find its process).",
    "close.closed": "I've closed {name}.",
    "close.force_question": "{name} didn't close. Shall I force it closed? Anything unsaved will be lost",
    "close.not_forced": (
        "{name} is still open and the user doesn't want to force it. It may be asking "
        "whether to save something. Don't try again."
    ),
    "close.failed": "Not even by force could I close {name}.",
    "close.forced": "I've force-closed {name}.",
    # ------------------------------------------------------------ open a file
    "open_file.refused": (
        "I don't open '{extension}' files for safety (they could run). Only documents, "
        "images, audio, video and folders."
    ),
    "open_file.no_extension": "without extension",
    "open_file.failed": "I couldn't open '{file}': {error}",
    "open_file.folder_opened": "Opened the folder '{file}'.",
    "open_file.opened": "Opened '{file}'.",
    # ------------------------------------------------------------ calculator
    "calculator.big_exponent": "the exponent is too big",
    "calculator.big_factorial": "the factorial is too big",
    "calculator.too_big": "the result is too big",
    "calculator.only": "I only accept numbers, operations (+ - * / ^ %) and functions like sqrt(), sin() or log()",
    "calculator.zero_division": "I can't calculate «{expression}»: there's a division by zero.",
    "calculator.badly_written": "it's badly written",
    "calculator.failed": "I can't calculate «{expression}»: {detail}.",
    # ------------------------------------------------------------ conversions
    "conversions.unknown_currency": "I don't have the rate from {source} to {target}: does that currency exist?",
    "conversions.offline": "I can't check the exchange rate right now (is there internet?).",
    "conversions.no_rate": "I don't have the rate from {source} to {target}.",
    "conversions.currency": (
        "{amount} {source} = {result} {target} (European Central Bank rate of {date}: "
        "1 {source} = {rate} {target})."
    ),
    "conversions.not_a_number": "The amount '{amount}' isn't a number.",
    "conversions.different_kinds": "You can't go from {source} ({source_kind}) to {target} ({target_kind}).",
    "conversions.unknown_unit": "I don't know the unit or currency '{unit}'.",
    "conversions.kind_length": "length",
    "conversions.kind_mass": "mass",
    "conversions.kind_volume": "volume",
    "conversions.kind_time": "time",
    "conversions.kind_speed": "speed",
    "conversions.kind_area": "area",
    "conversions.kind_data": "data",
    "conversions.kind_energy": "energy",
    # ------------------------------------------------------------ files
    "files.folder_desktop": "Desktop",
    "files.folder_documents": "Documents",
    "files.folder_downloads": "Downloads",
    "files.missing": "Which file is missing.",
    "files.a_file": "file",
    "files.a_folder": "folder",
    "files.not_found": "I can't find any {what} called '{text}' in {folders}.",
    "files.several": "There are several: {list}. Ask the user which one.",
    "files.not_allowed": "I'm not allowed to look at '{text}'. I can only read in: {folders}.",
    "files.does_not_exist": "'{file}' doesn't exist.",
    "files.is_folder": "is a folder",
    "files.is_file": "is a file",
    "files.page": "Page",
    "files.unknown_type": "I can't read {extension} files (I can: text, code, PDF and Word .docx)",
    "files.decimal_point": ".",
    "files.description": "{name} ({size}, changed on {date})",
    "files.missing_search": "What to search for is missing.",
    "files.no_file_with": "There's no file with '{text}' in {folders}.",
    "files.more": "... and {count} more.",
    "files.cannot_read": "I can't read {file}: {error}.",
    "files.damaged": "I can't read {file}: it's damaged or protected ({error}).",
    "files.no_text": "{file} has no text I can read (is it a scanned PDF?).",
    "files.part_header": "{file} (part {part} of {total}):",
    "files.part_footer": (
        "[This is only part {part} of {total}. If you summarise, say it's only the "
        "beginning. Read part {next} only if the user asks for it.]"
    ),
    "files.end": "[End of the file.]",
    "files.can_look": "I can look in: {folders}.",
    "files.folder": "folder",
    "files.empty": "{folder} is empty.",
    # ------------------------------------------------------------ clipboard
    "clipboard.only_windows": "the clipboard only works on Windows",
    "clipboard.busy": "another program is using the clipboard; try again",
    "clipboard.no_memory": "there's no memory to copy",
    "clipboard.refused": "Windows didn't accept the text",
    "clipboard.cannot_read": "I can't read the clipboard: {error}.",
    "clipboard.empty": "The clipboard is empty or what's copied isn't text (an image, files...).",
    "clipboard.only_start": "Only the beginning: {shown} of {total} characters; say so if you summarise.",
    "clipboard.title": "📋 Clipboard · {count} characters",
    "clipboard.copied_text": "Copied text",
    "clipboard.after_shown": (
        "What the user asked: «{request}»\n"
        "Do it now with this text (summarise, translate, correct, explain...) and give "
        "the full result in the chat. The original has already been shown on screen: "
        "if they only asked what they copied, don't write it again, tell them in one "
        "sentence what it's about."
    ),
    "clipboard.after_text": (
        "Now do with this text exactly what the user asked (summarise, translate, "
        "correct...) and give only the result, without repeating the text first. If "
        "they only ask what they copied, show it to them."
    ),
    "clipboard.more_lines": "… ({count} more lines)",
    "clipboard.nothing_to_copy": "There's nothing to copy.",
    "clipboard.cannot_copy": "I couldn't copy: {error}.",
    "clipboard.copied": "Copied to the clipboard ({count} characters). They can paste it with Ctrl+V.",
    # ------------------------------------------------------------ music and volume
    "media.pressed_play": "Nothing was paused; I've pressed play.",
    "media.no_player": "There's no music player open.",
    "media.playing": "Playing on {app}.",
    "media.paused": "Paused on {app}.",
    "media.next": "Next song.",
    "media.previous": "Previous song.",
    "media.restart": "Song from the start.",
    "media.shuffle_on": "Shuffle on.",
    "media.shuffle_off": "Shuffle off.",
    "media.repeat_song": "Repeating this song.",
    "media.repeat_list": "Repeating the list.",
    "media.repeat_off": "Not repeating.",
    "media.bad_action": (
        "Action '{action}' isn't valid. Use: play, pause, next, previous, restart, "
        "shuffle_on, shuffle_off, repeat_song, repeat_list or repeat_off."
    ),
    "media.only_windows": "For now I can only control the music and the volume on Windows.",
    "media.untitled": "something untitled",
    "media.by": "{song}, by {artist}",
    "media.is_playing": "{song} is playing, on {app}.",
    "media.is_paused": "{song} is paused, on {app}.",
    "media.volume_up": "I've turned the volume up {percent} %.",
    "media.volume_down": "I've turned the volume down {percent} %.",
    "media.volume_set": "Volume at {percent} %.",
    "media.muted": "Computer muted.",
    "media.unmuted": "Sound on.",
    "media.bad_volume_action": "Action '{action}' isn't valid. Use: up, down, set, mute or unmute.",
    # ------------------------------------------------------------ Spotify
    "spotify.by": "{name}, by {artists}",
    "spotify.music_by": "music by {name}",
    "spotify.the_playlist": "the playlist {name}",
    "spotify.not_configured": "Spotify isn't set up: SPOTIFY_CLIENT_ID is missing in the .env file.",
    "spotify.bad_kind": "Kind not valid. Use song, artist, album, playlist or liked.",
    "spotify.missing": "What to search for is missing.",
    "spotify.liked": "your liked songs",
    "spotify.nothing": "I didn't find anything on Spotify for '{search}'.",
    "spotify.no_device": "I can't find any open Spotify to play it on. Open Spotify and say it again.",
    "spotify.no_device_short": "I can't find any open Spotify. Open Spotify and say it again.",
    "spotify.playing": "Playing {description}.",
    "spotify.song_not_found": "I didn't find the song '{search}'.",
    "spotify.queued": "Added to the queue: {description}.",
    # ------------------------------------------------------------ notes
    "notes_tool.empty_note": "empty",
    "notes_tool.description": "Note '{title}'. Content: {content}.",
    "notes_tool.not_found": "There's no note called '{title}'.",
    "notes_tool.several": "There are several notes like '{title}': {options}. Ask the user which one.",
    "notes_tool.missing_title": "The note's title is missing.",
    "notes_tool.exists": "There's already a note called '{title}'. Use add_to_note to add things to it.",
    "notes_tool.saved": "Note saved. {note}",
    "notes_tool.missing_text": "What to add is missing.",
    "notes_tool.created_instead": "(it didn't exist, so I created it)",
    "notes_tool.added": "Added. {note}",
    "notes_tool.none": "There are no saved notes.",
    "notes_tool.missing_search": "What to search for is missing.",
    "notes_tool.nothing": "There's no note with '{text}'.",
    "notes_tool.written": "{note} (written down {day})",
    "notes_tool.remove_question": "Shall I remove '{text}' from the note '{title}'?",
    "notes_tool.not_in_note": "There's nothing with '{text}' in the note '{title}'.",
    "notes_tool.removed": "Removed. {note}",
    "notes_tool.delete_question": "Shall I delete the note '{title}'?",
    "notes_tool.delete_whole_question": "Shall I delete the whole note '{title}'?",
    "notes_tool.deleted": "Note deleted: {title}.",
    # ------------------------------------------------------------ reminders
    "reminders_tool.was_for": "(it was for {when})",
    "reminders_tool.bad_duration": "The timer must last between 1 second and 24 hours.",
    "reminders_tool.timer": "Timer",
    "reminders_tool.timer_for": "Timer for {name}",
    "reminders_tool.timer_set": "Timer of {duration} set: I'll alert at {time}.",
    "reminders_tool.missing_text": "What to remember is missing.",
    "reminders_tool.missing_time": "The time is missing (HH:MM format). Ask the user at what time.",
    "reminders_tool.past": "That time has already passed. Ask the user when they want it.",
    "reminders_tool.saved": "Reminder saved for {when}: {text}.",
    "reminders_tool.none": "There are no pending reminders.",
    "reminders_tool.missing_delete": "Which reminder to delete is missing.",
    "reminders_tool.not_found": "There's no reminder with '{text}'.",
    "reminders_tool.delete_several_question": "Shall I delete these {count} reminders: {list}?",
    "reminders_tool.deleted_several": "Deleted {count} reminders: {list}.",
    "reminders_tool.several": (
        "There are several reminders with '{text}': {options}. Ask the user which one, "
        "or call it again with all=true if they want to delete them all."
    ),
    "reminders_tool.delete_question": "Shall I delete the reminder '{item}'?",
    "reminders_tool.deleted": "Deleted: {text}.",
    # ------------------------------------------------------------ calendar
    "calendar_tool.google_delete_failed": (
        "I couldn't delete it from Google Calendar ({error}). It's still in the "
        "calendar: tell the user so they can try when there's a connection."
    ),
    "calendar_tool.missing_title": "Which event it is is missing.",
    "calendar_tool.missing_day": "The day is missing. Ask the user which day it is.",
    "calendar_tool.bad_time": "Time not valid (HH:MM format). Ask the user at what time it is.",
    "calendar_tool.added": "Added to the calendar: {event}.",
    "calendar_tool.added_google": "Added to the calendar and to Google Calendar: {event}.",
    "calendar_tool.added_offline": (
        "Added to the calendar (no connection with Google Calendar: I'll upload it as "
        "soon as I can): {event}."
    ),
    "calendar_tool.alert_question": "Do you want me to alert you {minutes} minutes before?",
    "calendar_tool.alert_text": "{title} at {time}",
    "calendar_tool.alert_set": "I've also set an alert {when}.",
    "calendar_tool.bad_period": "I don't understand the period '{period}'.",
    "calendar_tool.nothing_next_days": "There's nothing in the calendar in the next {days} days.",
    "calendar_tool.nothing_in_period": "There's nothing in the calendar in that period.",
    "calendar_tool.next": "Next: {event}.",
    "calendar_tool.try_documents": "If they were asking about their class timetable, also look for it with search_documents.",
    "calendar_tool.missing_search": "What to search for is missing.",
    "calendar_tool.not_found_search": (
        "There's nothing in the calendar with '{text}'. If it can be in their documents "
        "(a timetable, a class guide...), look for it with search_documents before answering."
    ),
    "calendar_tool.past": "Already past",
    "calendar_tool.missing_delete": "Which event to delete is missing.",
    "calendar_tool.not_found": "There's no event with '{text}' in the calendar.",
    "calendar_tool.delete_several_question": "Shall I delete these {count} events from the calendar: {list}?",
    "calendar_tool.deleted_several": "Deleted {count} events from the calendar: {list}.",
    "calendar_tool.several": (
        "There are several events with '{text}': {options}. Ask the user which one to "
        "delete, or call it again with all=true if they want to delete them all."
    ),
    "calendar_tool.delete_question": "Shall I delete '{event}' from the calendar?",
    "calendar_tool.deleted": "Deleted from the calendar: {title}.",
}
