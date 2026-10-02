# Echo

Asistente personal por voz para el ordenador, en español, inspirado en Jarvis.
Funciona **100 % en local y gratis**: escucha "Hey Echo", entiende lo que dices,
usa herramientas (abrir programas, buscar en internet, el tiempo...) y responde hablando.

> **Estado:** en desarrollo. Fase 0 (entorno preparado). Todavía no hay asistente que ejecutar.

## Qué sabe hacer

Nada todavía. Las herramientas llegarán en la Fase 2.

## Requisitos

| | Mínimo | Recomendado |
|---|---|---|
| Sistema | Windows, macOS o Linux | — |
| RAM | 8 GB (con `qwen3:4b`) | 16 GB o más (con `qwen3:8b`) |
| Tarjeta gráfica | No obligatoria | NVIDIA con 8 GB de VRAM o más |
| Python | 3.11 o 3.12 | 3.12 |
| Otros | [Ollama](https://ollama.com/download), git | — |

## Instalación

1. **Instala Ollama** desde <https://ollama.com/download>. No hace falta crear una cuenta:
   basta con usarlo en local. Después descarga el modelo:
   ```bash
   ollama pull qwen3:8b      # o qwen3:4b si tu equipo va justo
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
   - Crea `config.local.yaml` con los valores de `config.yaml` que quieras cambiar (tu nombre, tu ciudad...).
   - Copia `.env.example` como `.env` (ahora mismo no hace falta ninguna clave).
5. **Activa las comprobaciones automáticas de git:**
   ```bash
   pre-commit install --hook-type pre-commit --hook-type commit-msg
   ```

## Uso

Todavía no disponible (llega en la Fase 1, primero por texto).

## Estructura del proyecto

```
├── config.yaml              ajustes por defecto (sin datos personales)
├── config.local.yaml        tus ajustes personales (no se sube)
├── requirements.txt         dependencias de Python
├── .pre-commit-config.yaml  comprobaciones automáticas de cada commit
├── .env.example             plantilla de secretos
└── CHANGELOG.md             cambios por versión
```

## Fases

- [x] **Fase 0** – Preparar el entorno
- [ ] **Fase 1** – Cerebro por texto
- [ ] **Fase 2** – Herramientas
- [ ] **Fase 3** – Oído y voz
- [ ] **Fase 4** – Siempre escuchando
- [ ] **Fase 5** – Mejoras

## Contribuir

Los mensajes de commit siguen [Conventional Commits](https://www.conventionalcommits.org/es/v1.0.0/):
`tipo(ámbito): descripción`, por ejemplo `feat(tools): añadir herramienta del tiempo`.
El hook `commit-msg` rechaza los mensajes que no cumplen el formato.

## Problemas frecuentes

- **`ollama` no se reconoce en la terminal tras instalarlo:** cierra y vuelve a abrir la terminal (o VS Code) para que se actualice el PATH.
- **`py` usa una versión de Python demasiado nueva:** indica la versión al crear el entorno (`py -3.12 -m venv .venv`). Algunas librerías de voz pueden no soportar aún la versión más reciente.
- **PowerShell no deja activar el entorno:** ejecuta `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` una vez.
- **La primera respuesta del modelo tarda mucho:** es normal; la primera vez lo carga en memoria. Las siguientes son mucho más rápidas.
- **Windows dice que la gráfica tiene 4 GB:** es una limitación de Windows al mostrarlo; usa `nvidia-smi` para ver la memoria real.
