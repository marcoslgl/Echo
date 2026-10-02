# Changelog

Todos los cambios importantes de Echo, agrupados por versión.
Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y [Versionado Semántico](https://semver.org/lang/es/).

## [Sin publicar]

## [0.1.0] - 2026-10-02

Fase 1: cerebro por texto.

### Añadido
- Chat por texto en la terminal (`python main.py`) con Qwen3 en Ollama.
- Personalidad de Echo: respuestas cortas, en español y sin formato.
- Memoria de la conversación durante la sesión, con comando `/olvidar`.
- Configuración combinada: `config.yaml` (por defecto) + `config.local.yaml` (personal).

### Configuración inicial (Fase 0)
- Entorno con Ollama, `requirements.txt`, `.gitignore`, `.gitattributes` y `.env.example`.
- Hooks de pre-commit: secretos, archivos grandes, ruff, Conventional Commits y bloqueo de datos personales.
- README y CLAUDE.md con el contexto del proyecto.
