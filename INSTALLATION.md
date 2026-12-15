# Install Echo from scratch

This step-by-step guide installs Echo on a new Windows computer. No programming
experience is needed. It takes about 30 minutes, mostly waiting for downloads.

Echo is a personal terminal assistant. You type requests in Spanish, and it can
open applications, search the web, manage your calendar, notes, and files. Its
AI runs **on your own computer**; it is free and your local data stays there.
The application currently communicates in Spanish.

## What you need

| | Minimum | Recommended |
|---|---|---|
| Operating system | Windows 10 or 11 | Windows 11 |
| RAM | 8 GB | 16 GB or more |
| Graphics card | Not required (slower without one) | NVIDIA with 8 GB or more |
| Free disk space | 10 GB | 15 GB |
| Internet | Required for installation | — |

Echo is designed for Windows. It also starts on macOS and Linux, but some
features such as music controls, clipboard access, and notifications are
unavailable there.

## 1. Install Python 3.12

1. Download the latest Python **3.12** release from
   <https://www.python.org/downloads/windows/> ("Windows installer (64-bit)").
   Newer releases may not work with every dependency yet.
2. Run the installer and select **Add python.exe to PATH** before choosing
   **Install Now**.
3. Open PowerShell and check the installation:
   ```powershell
   py -3.12 --version
   ```
   It should report `Python 3.12.x`.

## 2. Install Git

Git downloads Echo and lets you update it later.

1. Download and install Git from <https://git-scm.com/download/win> using the
   default options.
2. Close and reopen PowerShell so it can find Git.

You can download Echo as a ZIP instead (step 4), but you will not be able to
update it with a command.

## 3. Install Ollama and download the models

Ollama runs the AI model locally.

1. Download and install Ollama from <https://ollama.com/download>. No account is
   needed.
2. Close and reopen PowerShell, then download both models:
   ```powershell
   ollama pull qwen3:8b
   ollama pull qwen3-embedding:0.6b
   ```
   - `qwen3:8b` (about 5 GB) is the assistant's main model. If your computer has
     less than 16 GB of RAM, use `ollama pull qwen3:4b` (about 2.5 GB) instead;
     set `modelo: qwen3:4b` in step 6.
   - `qwen3-embedding:0.6b` (about 640 MB) enables document search.
3. Test the main model. Type `/bye` to exit:
   ```powershell
   ollama run qwen3:8b
   ```

## 4. Download Echo

In PowerShell, switch to the folder where you want Echo (for example, your
Desktop), then clone the repository:

```powershell
cd $HOME\Desktop
git clone https://github.com/marcoslgl/Echo.git Echo
cd Echo
```

**Without Git:** on the repository page, choose **Code → Download ZIP**,
extract it to your Desktop, rename the folder to `Echo`, and run
`cd $HOME\Desktop\Echo`.

## 5. Install Echo's dependencies

From inside the Echo folder:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

The first command creates a virtual environment (`.venv`) so Echo's Python
packages stay separate from the rest of your computer. The second installs
those packages and may take a few minutes.

## 6. Personal settings

Echo works without extra configuration, but you may want to set your name and
city. Create `config.local.yaml` in the Echo folder (for example, with
Notepad's **Save as → All files**) and replace the sample values:

```yaml
usuario:
  nombre: Alex

ubicacion:
  ciudad: London

# Only if you downloaded the smaller model in step 3:
# cerebro:
#   modelo: qwen3:4b
```

This file is local and is never committed to git. Available settings are
documented in `config.yaml`; copy only the options you want to change into
`config.local.yaml`.

Spotify or Google Calendar also require a `.env` file. Copy `.env.example` to
`.env` and follow the relevant sections in the [README](README.md).

## 7. Start Echo

```powershell
.venv\Scripts\python.exe main.py
```

- If Ollama is not running, Echo starts it and closes it when Echo exits.
- The first response may take about 30 seconds while the model loads. Later
  responses are faster.
- Echo also indexes your documents for search; the status bar shows
  `indexando…` while this runs.

Type `/help` to see commands, or ask "¿qué tiempo hace mañana?". To close Echo,
type `/exit`.

## 8. Desktop shortcut and keyboard shortcut

To start Echo without opening PowerShell each time:

1. Right-click the Desktop and choose **New → Shortcut**.
2. Enter the following location (adjust the path if Echo is elsewhere):
   ```text
   "%USERPROFILE%\Desktop\Echo\.venv\Scripts\python.exe" main.py
   ```
   Choose **Next**, name it `Echo`, and finish.
3. Right-click the shortcut and choose **Properties**:
   - Set **Start in** to `"%USERPROFILE%\Desktop\Echo"`.
   - Click **Shortcut key** and press `Ctrl + Alt + Shift + E`.
   - Select **Apply** and **OK**.

Now `Ctrl + Alt + Shift + E` starts Echo from anywhere. Windows Terminal is
recommended for the best display.

## Update Echo

From the Echo folder, run:

```powershell
git pull
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Your settings, notes, calendar, and Echo's memory are stored in
`config.local.yaml`, `.env`, and `data/`; updating Echo does not change them.

## Uninstall

1. Delete the Echo folder. This also removes Echo's local data in `data/`.
2. If you no longer need them, uninstall Ollama, Git, and Python from
   **Settings → Apps**. Ollama models are stored under `%USERPROFILE%\.ollama`.

## Troubleshooting

- **`py` is not recognized:** reinstall Python and select **Add python.exe to
  PATH**.
- **`ollama` or `git` is not recognized:** close and reopen PowerShell.
- **"Cannot connect to Ollama":** open the Ollama app (look for its icon by the
  clock) and try again.
- **Echo is slow:** this is expected without an NVIDIA GPU. Try the smaller
  `qwen3:4b` model.
- **The keyboard shortcut does nothing:** Windows may have forgotten it if the
  shortcut was deleted and recreated. Restart Windows Explorer from Task
  Manager.
- **Characters look wrong:** use Echo in Windows Terminal instead of the legacy
  console.
- **Echo closes on startup:** check `logs/errores.log` in the Echo folder.

See the troubleshooting section in the [README](README.md) for more help.

## For contributors

Enable automatic checks before your first commit:

```powershell
.venv\Scripts\pre-commit.exe install --hook-type pre-commit --hook-type commit-msg
```

The hooks check formatting, secrets, and personal data, and ensure commit
messages follow [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/).
See the README for how to add a tool.
