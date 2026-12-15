# Instalar Echo desde cero

*[Read in English](INSTALL.md)*

Guía paso a paso para instalar Echo en un ordenador nuevo, aunque nunca hayas
programado. Se tarda unos 30 minutos, la mayoría esperando descargas.

Echo es un asistente personal que vive en la terminal: le escribes en español y
hace cosas en tu ordenador (también en inglés) (abrir programas, buscar en internet, tu agenda, tus
notas, tus apuntes...). La inteligencia artificial funciona **en tu propio
ordenador**: es gratis y tus datos no salen de él.

## Qué necesitas

| | Mínimo | Recomendado |
|---|---|---|
| Sistema | Windows 10 u 11 | Windows 11 |
| Memoria RAM | 8 GB | 16 GB o más |
| Tarjeta gráfica | No hace falta (va más lento) | NVIDIA con 8 GB o más |
| Espacio libre | 10 GB | 15 GB |
| Internet | Para instalarlo | — |

Echo está pensado para Windows. En macOS o Linux arranca, pero partes como la
música, el portapapeles o las notificaciones no funcionan.

## 1. Instalar Python 3.12

1. Entra en <https://www.python.org/downloads/windows/> y descarga la última
   versión **3.12** ("Windows installer (64-bit)"). Las versiones más nuevas
   pueden no funcionar con todas las librerías.
2. Abre el instalador y **marca la casilla "Add python.exe to PATH"** antes de
   pulsar *Install Now*.
3. Comprueba que funciona: abre **PowerShell** (tecla Windows, escribe
   "PowerShell" e Intro) y escribe:
   ```powershell
   py -3.12 --version
   ```
   Debe responder `Python 3.12.x`.

## 2. Instalar Git

Git sirve para descargar Echo y actualizarlo después.

1. Descárgalo de <https://git-scm.com/download/win> e instálalo con las opciones
   que trae por defecto (siguiente, siguiente...).
2. **Cierra PowerShell y ábrelo de nuevo** para que lo encuentre.

> Si no quieres instalar Git, puedes descargar Echo como ZIP (paso 4), pero luego
> no podrás actualizarlo con un comando.

## 3. Instalar Ollama y descargar los modelos

Ollama es el programa que hace funcionar la inteligencia artificial en tu ordenador.

1. Descárgalo de <https://ollama.com/download> e instálalo. No hace falta crear
   una cuenta: basta con usarlo en local.
2. **Cierra PowerShell y ábrelo de nuevo.** Después descarga los dos modelos:
   ```powershell
   ollama pull qwen3:8b
   ollama pull qwen3-embedding:0.6b
   ```
   - `qwen3:8b` (unos 5 GB) es el "cerebro". Si tu ordenador tiene **menos de
     16 GB de RAM**, descarga mejor `ollama pull qwen3:4b` (unos 2,5 GB) y en el
     paso 6 pon `model: qwen3:4b`.
   - `qwen3-embedding:0.6b` (unos 640 MB) sirve para buscar dentro de tus documentos.
3. Pruébalo (sal escribiendo `/bye`):
   ```powershell
   ollama run qwen3:8b
   ```

## 4. Descargar Echo

En PowerShell, ve a la carpeta donde quieras guardarlo (por ejemplo, el
Escritorio) y descárgalo:

```powershell
cd $HOME\Desktop
git clone https://github.com/marcoslgl/Echo.git Echo
cd Echo
```

**Sin Git:** en la página del repositorio, *Code → Download ZIP*, descomprímelo
en el Escritorio, renombra la carpeta a `Echo` y en PowerShell escribe
`cd $HOME\Desktop\Echo`.

## 5. Instalar lo que necesita Echo

Dentro de la carpeta de Echo (como al final del paso 4):

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

El primer comando crea un "entorno virtual" (`.venv`): una carpeta con un Python
solo para Echo, para no mezclar sus librerías con las del resto del ordenador.
El segundo instala esas librerías; tarda un par de minutos.

## 6. Tu configuración personal

Echo funciona sin configurar nada, pero es mejor decirle tu nombre y tu ciudad
(para el tiempo). Crea en la carpeta de Echo un archivo llamado
**`config.local.yaml`** (con el Bloc de notas: *Guardar como → Tipo: Todos los
archivos*) con esto, cambiando los datos por los tuyos:

```yaml
user:
  name: Ana

location:
  city: Madrid

# Solo si descargaste el modelo pequeño en el paso 3:
# brain:
#   model: qwen3:4b
```

Este archivo es solo tuyo: nunca se sube a git. Todo lo que se puede cambiar está
explicado en `config.yaml` (por ejemplo, qué carpetas puede leer Echo o el color
de la consola); copia a tu `config.local.yaml` solo lo que quieras cambiar.

Para Spotify o Google Calendar (opcionales) hace falta además un archivo `.env`:
copia `.env.example` como `.env` y sigue las secciones **Spotify** y **Google
Calendar** del [README](README.es.md).

## 7. Abrir Echo por primera vez

```powershell
.venv\Scripts\python.exe main.py
```

- Si Ollama está cerrado, Echo lo abre solo (y lo cierra al salir).
- La primera respuesta tarda unos 30 segundos: carga el modelo en memoria. Las
  siguientes son mucho más rápidas.
- La primera vez también lee tus documentos para poder buscar en ellos (lo verás
  como `indexando…` en la barra de abajo).

La primera vez te pregunta en qué idioma lo quieres (español o inglés); se
cambia cuando quieras con `/language`.

Prueba a escribir `/help` para ver los comandos, o pregúntale "¿qué tiempo hace
mañana?". Para cerrarlo: `/exit`.

## 8. Acceso directo y atajo de teclado

Para no tener que usar PowerShell cada vez:

1. Clic derecho en el escritorio → **Nuevo → Acceso directo**.
2. En la ubicación pon (cambiando la ruta si guardaste Echo en otro sitio):
   ```
   "%USERPROFILE%\Desktop\Echo\.venv\Scripts\python.exe" main.py
   ```
   Siguiente, llámalo **Echo** y Finalizar.
3. Clic derecho en el acceso directo → **Propiedades**:
   - **Iniciar en:** `"%USERPROFILE%\Desktop\Echo"`
   - **Tecla de método abreviado:** haz clic en la casilla y pulsa
     `Ctrl + Alt + Shift + E`.
   - Aceptar.

Ahora `Ctrl + Alt + Shift + E` abre Echo desde cualquier sitio. Para que se vea
bien, usa **Windows Terminal** como terminal predeterminada (en Windows 11 ya lo es).

## Actualizar Echo

Cuando haya una versión nueva, desde la carpeta de Echo:

```powershell
git pull
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Tu configuración, tus notas, tu agenda y lo que recuerda Echo están en
`config.local.yaml`, `.env` y la carpeta `data/`: actualizar no los toca.

## Desinstalar

1. Borra la carpeta de Echo (con ella se van tus datos de Echo: `data/`).
2. Si ya no los quieres para nada más, desinstala Ollama, Git y Python desde
   *Configuración → Aplicaciones*. Los modelos de Ollama están en
   `%USERPROFILE%\.ollama`.

## Si algo falla

- **`py` no se reconoce:** reinstala Python marcando "Add python.exe to PATH".
- **`ollama` o `git` no se reconocen:** cierra PowerShell y ábrelo de nuevo.
- **"No puedo hablar con Ollama":** abre la aplicación Ollama (aparece una llama
  junto al reloj) y vuelve a intentarlo.
- **Va muy lento:** sin tarjeta gráfica NVIDIA es normal que tarde varios
  segundos. Prueba el modelo pequeño (`qwen3:4b`).
- **El atajo de teclado no hace nada:** si borraste y recuperaste el acceso
  directo, Windows lo olvida. Reinicia el Explorador: `Ctrl + Shift + Esc` →
  *Explorador de Windows* → clic derecho → *Reiniciar*.
- **Se ven símbolos raros:** abre Echo en Windows Terminal, no en la consola antigua.
- **Echo se cierra al abrirlo:** el error está en `logs/errors.log`, dentro de
  la carpeta de Echo.

Más problemas y soluciones en la sección *Problemas frecuentes* del [README](README.es.md).

## Para quien quiera programar en Echo

Activa las comprobaciones automáticas antes de tu primer commit:

```powershell
.venv\Scripts\pre-commit.exe install --hook-type pre-commit --hook-type commit-msg
```

Revisan cada commit (formato del código, secretos, que no se cuele ningún dato
personal) y que el mensaje siga [Conventional Commits](https://www.conventionalcommits.org/es/v1.0.0/).
Cómo añadir una herramienta nueva está en el [README](README.es.md).
