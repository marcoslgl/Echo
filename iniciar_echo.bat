@echo off
rem Lanzador de Echo para Windows: doble clic o ejecutarlo desde cualquier cmd.

rem Ir a la carpeta donde está este archivo (la del proyecto), esté donde esté.
cd /d "%~dp0"

rem Comprobar que existe el entorno virtual.
if not exist ".venv\Scripts\python.exe" (
    echo No encuentro el entorno virtual .venv. Mira la seccion "Instalacion" del README.
    pause
    exit /b 1
)

rem Usar directamente el Python del entorno virtual (no hace falta activarlo).
".venv\Scripts\python.exe" main.py

rem Dejar la ventana abierta al salir, para poder leer los mensajes.
pause
