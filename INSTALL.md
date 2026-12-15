# Installing Echo from scratch

*[Leer en español](INSTALL.es.md)*

A step by step guide to install Echo on a new computer, even if you've never programmed.
It takes about 30 minutes, most of it waiting for downloads.

Echo is a personal assistant that lives in the terminal: you write to it in English or
Spanish and it does things on your computer (opening programs, searching the internet, your
calendar, your notes, your class notes...). The artificial intelligence runs **on your own
computer**: it's free and your data doesn't leave it.

## What you need

| | Minimum | Recommended |
|---|---|---|
| System | Windows 10 or 11 | Windows 11 |
| RAM | 8 GB | 16 GB or more |
| Graphics card | Not needed (it's slower) | NVIDIA with 8 GB or more |
| Free space | 10 GB | 15 GB |
| Internet | To install it | — |

Echo is made for Windows. On macOS or Linux it starts, but parts like the music, the
clipboard or the notifications don't work.

## 1. Install Python 3.12

1. Go to <https://www.python.org/downloads/windows/> and download the latest **3.12**
   version ("Windows installer (64-bit)"). Newer versions may not work with every library.
2. Open the installer and **tick the box "Add python.exe to PATH"** before clicking
   *Install Now*.
3. Check that it works: open **PowerShell** (Windows key, type "PowerShell" and Enter) and
   type:
   ```powershell
   py -3.12 --version
   ```
   It must answer `Python 3.12.x`.

## 2. Install Git

Git is used to download Echo and update it later.

1. Download it from <https://git-scm.com/download/win> and install it with the default
   options (next, next...).
2. **Close PowerShell and open it again** so it finds it.

> If you don't want to install Git, you can download Echo as a ZIP (step 4), but then you
> won't be able to update it with a command.

## 3. Install Ollama and download the models

Ollama is the program that runs the artificial intelligence on your computer.

1. Download it from <https://ollama.com/download> and install it. You don't need to create
   an account: using it locally is enough.
2. **Close PowerShell and open it again.** Then download the two models:
   ```powershell
   ollama pull qwen3:8b
   ollama pull qwen3-embedding:0.6b
   ```
   - `qwen3:8b` (about 5 GB) is the "brain". If your computer has **less than 16 GB of
     RAM**, better download `ollama pull qwen3:4b` (about 2.5 GB) and in step 6 set
     `model: qwen3:4b`.
   - `qwen3-embedding:0.6b` (about 640 MB) is used to search inside your documents.
3. Try it (exit by typing `/bye`):
   ```powershell
   ollama run qwen3:8b
   ```

## 4. Download Echo

In PowerShell, go to the folder where you want to keep it (for example, the Desktop) and
download it:

```powershell
cd $HOME\Desktop
git clone https://github.com/marcoslgl/Echo.git Echo
cd Echo
```

**Without Git:** on the repository's page, *Code → Download ZIP*, unzip it on the Desktop,
rename the folder to `Echo` and in PowerShell type `cd $HOME\Desktop\Echo`.

## 5. Install what Echo needs

Inside Echo's folder (as at the end of step 4):

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

The first command creates a "virtual environment" (`.venv`): a folder with a Python just
for Echo, so its libraries don't mix with the rest of the computer's. The second installs
those libraries; it takes a couple of minutes.

## 6. Your personal settings

Echo works without setting anything, but it's better to tell it your name and your city
(for the weather). Create in Echo's folder a file called **`config.local.yaml`** (with
Notepad: *Save as → Type: All files*) with this, changing the data for yours:

```yaml
user:
  name: Ana

location:
  city: London

# Only if you downloaded the small model in step 3:
# brain:
#   model: qwen3:4b
```

This file is only yours: it's never committed. Everything you can change is explained in
`config.yaml` (for example, which folders Echo can read or the console's colour); copy to
your `config.local.yaml` only what you want to change.

For Spotify or Google Calendar (optional) you also need a `.env` file: copy `.env.example`
as `.env` and follow the **Spotify** and **Google Calendar** sections of the
[README](README.md).

## 7. Open Echo for the first time

```powershell
.venv\Scripts\python.exe main.py
```

- If Ollama is closed, Echo opens it by itself (and closes it on exit).
- The first time it asks which language you want (Spanish or English); change it whenever
  you want with `/language`.
- The first answer takes about 30 seconds: it loads the model into memory. The next ones
  are much faster.
- The first time it also reads your documents to be able to search them (you'll see it as
  `indexing…` in the bar at the bottom).

Try typing `/help` to see the commands, or ask it "what's the weather like tomorrow?". To
close it: `/exit`.

## 8. Shortcut and keyboard shortcut

So you don't have to use PowerShell every time:

1. Right click on the desktop → **New → Shortcut**.
2. As the location put (changing the path if you saved Echo somewhere else):
   ```
   "%USERPROFILE%\Desktop\Echo\.venv\Scripts\python.exe" main.py
   ```
   Next, call it **Echo** and Finish.
3. Right click on the shortcut → **Properties**:
   - **Start in:** `"%USERPROFILE%\Desktop\Echo"`
   - **Shortcut key:** click on the box and press `Ctrl + Alt + Shift + E`.
   - OK.

Now `Ctrl + Alt + Shift + E` opens Echo from anywhere. For it to look right, use
**Windows Terminal** as the default terminal (on Windows 11 it already is).

## Updating Echo

When there's a new version, from Echo's folder:

```powershell
git pull
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Your settings, your notes, your calendar and what Echo remembers are in
`config.local.yaml`, `.env` and the `data/` folder: updating doesn't touch them.

## Uninstalling

1. Delete Echo's folder (your Echo data goes with it: `data/`).
2. If you don't want them for anything else, uninstall Ollama, Git and Python from
   *Settings → Apps*. Ollama's models are in `%USERPROFILE%\.ollama`.

## If something fails

- **`py` isn't recognised:** reinstall Python ticking "Add python.exe to PATH".
- **`ollama` or `git` aren't recognised:** close PowerShell and open it again.
- **"I can't reach Ollama":** open the Ollama app (a llama shows up next to the clock) and
  try again.
- **It's very slow:** without an NVIDIA graphics card it's normal for it to take several
  seconds. Try the small model (`qwen3:4b`).
- **The keyboard shortcut does nothing:** if you deleted and restored the shortcut, Windows
  forgets it. Restart the Explorer: `Ctrl + Shift + Esc` → *Windows Explorer* → right click
  → *Restart*.
- **Odd symbols:** open Echo in Windows Terminal, not in the old console.
- **Echo closes when opening it:** the error is in `logs/errors.log`, inside Echo's folder.

More problems and solutions in the *Troubleshooting* section of the [README](README.md).

## For those who want to code in Echo

Turn on the automatic checks before your first commit:

```powershell
.venv\Scripts\pre-commit.exe install --hook-type pre-commit --hook-type commit-msg
```

They check every commit (the code's format, secrets, that no personal data slips in) and
that the message follows [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/).
How to add a new tool is in the [README](README.md).
