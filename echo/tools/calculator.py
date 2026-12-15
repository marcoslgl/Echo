"""Calculadora: las cuentas las hace el código, no el modelo.

Los modelos de lenguaje calculan "de memoria" y se equivocan, sobre todo con
decimales y números grandes. Aquí la cuenta la hace Python de forma segura:
- No se usa eval(), que ejecutaría cualquier código que le pasen.
- Se usa ast: Python convierte la expresión en un árbol (número, suma,
  número...) y lo recorremos aceptando SOLO números, operaciones y una lista
  cerrada de funciones matemáticas. Cualquier otra cosa da error.
"""

import ast
import math
import operator
import re

from echo.tools import herramienta

# Operaciones permitidas: el tipo de nodo del árbol -> la función que la hace.
OPERACIONES = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
SIGNOS = {ast.UAdd: operator.pos, ast.USub: operator.neg}

# Las trigonométricas trabajan en grados, que es como se suele preguntar.
FUNCIONES = {
    "raiz": math.sqrt,
    "sqrt": math.sqrt,
    "sen": lambda x: math.sin(math.radians(x)),
    "sin": lambda x: math.sin(math.radians(x)),
    "cos": lambda x: math.cos(math.radians(x)),
    "tan": lambda x: math.tan(math.radians(x)),
    "log": math.log10,
    "ln": math.log,
    "abs": abs,
    "redondear": round,
    "round": round,
    "factorial": math.factorial,
}
CONSTANTES = {"pi": math.pi, "e": math.e}

# Límites para que una cuenta enorme (9^9^9^9) no deje a Echo colgado.
MAX_EXPONENTE = 10_000
MAX_FACTORIAL = 1_000


class ErrorCalculo(ValueError):
    """La expresión tiene algo que la calculadora no acepta."""


def _preparar(expresion: str) -> str:
    """Pasa lo que escribe una persona a la forma que entiende Python."""
    texto = expresion.strip().lower().replace("raíz", "raiz")
    for simbolo, python in (("×", "*"), ("·", "*"), ("÷", "/"), ("^", "**")):
        texto = texto.replace(simbolo, python)
    texto = re.sub(r"(?<=\d)\s*x\s*(?=\d)", "*", texto)  # "3 x 4" -> "3*4"
    texto = re.sub(r"(?<=\d),(?=\d)", ".", texto)  # coma decimal: "3,5" -> "3.5"
    numero = r"(\d+(?:\.\d+)?)"
    # Raíz con el símbolo: "√2" -> "raiz(2)" y "√(2+2)" -> "raiz(2+2)".
    texto = re.sub(r"√\s*" + numero, r"raiz(\1)", texto).replace("√", "raiz")
    # Porcentajes como en una calculadora:
    #   "80 + 21%"  -> 80 más su 21 %   -> "80*(1+21/100)"
    #   "15% de 80" -> el 15 % de 80     -> "(15/100)*80"
    #   "21%"       -> "(21/100)"
    texto = re.sub(
        numero + r"\s*([+-])\s*" + numero + r"\s*%", r"\1*(1\2\3/100)", texto
    )
    texto = re.sub(numero + r"\s*%\s*de\s+", r"(\1/100)*", texto)
    return re.sub(numero + r"\s*%", r"(\1/100)", texto)


def _evaluar(nodo: ast.AST):
    """Recorre el árbol de la expresión y calcula su valor."""
    if isinstance(nodo, ast.Expression):
        return _evaluar(nodo.body)
    if isinstance(nodo, ast.Constant) and type(nodo.value) in (int, float):
        return nodo.value
    if isinstance(nodo, ast.BinOp) and type(nodo.op) in OPERACIONES:
        izquierda, derecha = _evaluar(nodo.left), _evaluar(nodo.right)
        if isinstance(nodo.op, ast.Pow) and abs(derecha) > MAX_EXPONENTE:
            raise ErrorCalculo("el exponente es demasiado grande")
        return OPERACIONES[type(nodo.op)](izquierda, derecha)
    if isinstance(nodo, ast.UnaryOp) and type(nodo.op) in SIGNOS:
        return SIGNOS[type(nodo.op)](_evaluar(nodo.operand))
    if isinstance(nodo, ast.Name) and nodo.id in CONSTANTES:
        return CONSTANTES[nodo.id]
    if (
        isinstance(nodo, ast.Call)
        and isinstance(nodo.func, ast.Name)
        and nodo.func.id in FUNCIONES
        and not nodo.keywords
    ):
        argumentos = [_evaluar(a) for a in nodo.args]
        if nodo.func.id == "factorial" and argumentos and argumentos[0] > MAX_FACTORIAL:
            raise ErrorCalculo("el factorial es demasiado grande")
        return FUNCIONES[nodo.func.id](*argumentos)
    raise ErrorCalculo(
        "solo acepto números, operaciones (+ - * / ^ %) y funciones como raiz(), sen() o log()"
    )


def evaluar(expresion: str) -> int | float:
    """Calcula una expresión. Lanza ErrorCalculo, ZeroDivisionError... si no puede."""
    arbol = ast.parse(
        _preparar(expresion), mode="eval"
    )  # SyntaxError si está mal escrita
    return _evaluar(arbol)


def formatear(valor: float) -> str:
    """Resultado legible, con coma decimal: 2.5 -> '2,5'; 4.0 -> '4'."""
    if isinstance(valor, float):
        if math.isinf(valor) or math.isnan(valor):
            raise ErrorCalculo("el resultado es demasiado grande")
        if valor.is_integer() and abs(valor) < 1e15:
            valor = int(valor)
    if isinstance(valor, int):
        try:
            cifras = str(abs(valor))
        except ValueError:  # Python no convierte a texto enteros de más de 4300 cifras
            raise ErrorCalculo("el resultado es demasiado grande") from None
        if len(cifras) <= 30:
            return str(valor)  # exacto, sin redondear
        # Enorme: notación científica a mano, porque no cabe en un float.
        signo = "-" if valor < 0 else ""
        return f"{signo}{cifras[0]},{cifras[1:10]}e+{len(cifras) - 1}"
    return f"{valor:.10g}".replace(".", ",")  # hasta 10 cifras significativas


def calcular_texto(expresion: str) -> str:
    """'2+2 = 4', o un texto explicando por qué no se puede calcular."""
    try:
        return f"{expresion.strip()} = {formatear(evaluar(expresion))}"
    except ZeroDivisionError:
        return f"No puedo calcular «{expresion}»: hay una división entre cero."
    except (SyntaxError, ValueError, TypeError, OverflowError) as error:
        detalle = "está mal escrita" if isinstance(error, SyntaxError) else str(error)
        return f"No puedo calcular «{expresion}»: {detalle}."


@herramienta
def calcular(expresion: str) -> str:
    """Hace una cuenta exacta. Úsala SIEMPRE que haya que calcular algo (sumas, precios, porcentajes, potencias, raíces...): nunca calcules de cabeza. Da el resultado tal cual.

    Args:
        expresion: La cuenta, p. ej. "(1200 - 350) * 1.21", "15% de 80", "raiz(144)", "2^10". Funciones: raiz, sen, cos y tan (en grados), log, ln, abs, redondear y factorial. Constantes: pi y e.
    """
    return calcular_texto(expresion)
