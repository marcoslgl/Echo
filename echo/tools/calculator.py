"""Calculator: the code does the maths, not the model.

Language models calculate "from memory" and get it wrong, especially with
decimals and big numbers. Here Python does the maths safely:
- eval() is not used: it would run any code passed to it.
- ast is used: Python turns the expression into a tree (number, addition,
  number...) and it's walked accepting ONLY numbers, operations and a closed
  list of maths functions. Anything else is an error.
"""

import ast
import math
import operator
import re

from echo.language import current, t
from echo.tools import tool

# Allowed operations: the tree's node type -> the function that does it.
OPERATIONS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
SIGNS = {ast.UAdd: operator.pos, ast.USub: operator.neg}

# Trigonometric functions work in degrees, which is how people usually ask.
# Spanish and English names.
FUNCTIONS = {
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
CONSTANTS = {"pi": math.pi, "e": math.e}

# Limits so that a huge calculation (9^9^9^9) doesn't leave Echo hanging.
MAX_EXPONENT = 10_000
MAX_FACTORIAL = 1_000


class CalculationError(ValueError):
    """The expression has something the calculator doesn't accept."""


def _prepare(expression: str) -> str:
    """Turns what a person writes into the form Python understands."""
    text = expression.strip().lower().replace("raíz", "raiz")
    for symbol, python in (("×", "*"), ("·", "*"), ("÷", "/"), ("^", "**")):
        text = text.replace(symbol, python)
    text = re.sub(r"(?<=\d)\s*x\s*(?=\d)", "*", text)  # "3 x 4" -> "3*4"
    if current() == "en":
        text = re.sub(r"(?<=\d),(?=\d{3})", "", text)  # thousands: "1,500" -> "1500"
    else:
        text = re.sub(r"(?<=\d),(?=\d)", ".", text)  # decimal comma: "3,5" -> "3.5"
    number = r"(\d+(?:\.\d+)?)"
    # Root with the symbol: "√2" -> "raiz(2)" and "√(2+2)" -> "raiz(2+2)".
    text = re.sub(r"√\s*" + number, r"raiz(\1)", text).replace("√", "raiz")
    # Percentages like on a calculator:
    #   "80 + 21%"         -> 80 plus its 21 % -> "80*(1+21/100)"
    #   "15% de/of 80"     -> 15 % of 80        -> "(15/100)*80"
    #   "21%"              -> "(21/100)"
    text = re.sub(number + r"\s*([+-])\s*" + number + r"\s*%", r"\1*(1\2\3/100)", text)
    text = re.sub(number + r"\s*%\s*(?:de|of)\s+", r"(\1/100)*", text)
    return re.sub(number + r"\s*%", r"(\1/100)", text)


def _evaluate(node: ast.AST):
    """Walks the expression's tree and calculates its value."""
    if isinstance(node, ast.Expression):
        return _evaluate(node.body)
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in OPERATIONS:
        left, right = _evaluate(node.left), _evaluate(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > MAX_EXPONENT:
            raise CalculationError(t("calculator.big_exponent"))
        return OPERATIONS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in SIGNS:
        return SIGNS[type(node.op)](_evaluate(node.operand))
    if isinstance(node, ast.Name) and node.id in CONSTANTS:
        return CONSTANTS[node.id]
    if (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id in FUNCTIONS
        and not node.keywords
    ):
        arguments = [_evaluate(a) for a in node.args]
        if node.func.id == "factorial" and arguments and arguments[0] > MAX_FACTORIAL:
            raise CalculationError(t("calculator.big_factorial"))
        return FUNCTIONS[node.func.id](*arguments)
    raise CalculationError(t("calculator.only"))


def evaluate(expression: str) -> int | float:
    """Calculates an expression. Raises CalculationError, ZeroDivisionError... if it can't."""
    tree = ast.parse(_prepare(expression), mode="eval")  # SyntaxError if badly written
    return _evaluate(tree)


def format_number(value: float) -> str:
    """A readable result: 2.5 -> '2,5' in Spanish ('2.5' in English); 4.0 -> '4'."""
    if isinstance(value, float):
        if math.isinf(value) or math.isnan(value):
            raise CalculationError(t("calculator.too_big"))
        if value.is_integer() and abs(value) < 1e15:
            value = int(value)
    comma = current() != "en"
    if isinstance(value, int):
        try:
            digits = str(abs(value))
        except ValueError:  # Python doesn't turn integers of over 4300 digits into text
            raise CalculationError(t("calculator.too_big")) from None
        if len(digits) <= 30:
            return str(value)  # exact, not rounded
        # Huge: scientific notation by hand, because it doesn't fit in a float.
        sign = "-" if value < 0 else ""
        point = "," if comma else "."
        return f"{sign}{digits[0]}{point}{digits[1:10]}e+{len(digits) - 1}"
    text = f"{value:.10g}"  # up to 10 significant digits
    return text.replace(".", ",") if comma else text


def calculate_text(expression: str) -> str:
    """'2+2 = 4', or a text explaining why it can't be calculated."""
    try:
        return f"{expression.strip()} = {format_number(evaluate(expression))}"
    except ZeroDivisionError:
        return t("calculator.zero_division", expression=expression)
    except (SyntaxError, ValueError, TypeError, OverflowError) as error:
        detail = (
            t("calculator.badly_written")
            if isinstance(error, SyntaxError)
            else str(error)
        )
        return t("calculator.failed", expression=expression, detail=detail)


@tool
def calculate(expression: str) -> str:
    """Does an exact calculation. ALWAYS use it when something must be calculated (sums, prices, percentages, powers, roots...): never calculate in your head. Give the result as it is.

    Args:
        expression: The calculation, e.g. "(1200 - 350) * 1.21", "15% of 80", "sqrt(144)", "2^10". Functions: sqrt, sin, cos and tan (in degrees), log, ln, abs, round and factorial. Constants: pi and e.
    """
    return calculate_text(expression)
