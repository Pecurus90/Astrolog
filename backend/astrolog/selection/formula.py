"""User's selection formula, closed grammar of the Design board (v36.3, v63), no eval.
True = frame goes; missing measure or division by zero = None, frame left alone."""

import re
from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum


class Measure(StrEnum):
    """Frame measures the formula reads; columns live in selection.measures."""

    FWHM = "fwhm"
    HFD = "hfd"
    STARS = "stars"
    ECCENTRICITY = "eccentricity"
    SNR = "snr"
    BACKGROUND = "background"
    GRADIENT = "gradient"
    ALTITUDE = "altitude"
    SIGNAL_WEIGHT = "signal_weight"
    TRAILS = "trails"
    SKY_RATE = "sky_rate"
    MOON_ALTITUDE = "moon_altitude"
    MOON_SEPARATION = "moon_separation"
    MOON_ILLUMINATION = "moon_illumination"
    PSF_RESIDUAL = "psf_residual"
    FWHM_SIGMA = "fwhm_sigma"
    ECCENTRICITY_SIGMA = "eccentricity_sigma"
    SATURATED = "saturated"
    PSF_FLUX = "psf_flux"
    PSF_MEAN_FLUX = "psf_mean_flux"
    PSF_COUNT = "psf_count"
    MEDIAN = "median"
    SIGMA = "sigma"
    ENTROPY = "entropy"
    NOISE_RATIO = "noise_ratio"
    MSTAR = "mstar"
    NSTAR = "nstar"
    ROW_BANDING = "row_banding"
    COLUMN_BANDING = "column_banding"
    GRADIENT_ANGLE = "gradient_angle"
    AZIMUTH = "azimuth"
    HOUR_ANGLE = "hour_angle"
    PIER_SIDE = "pier_side"
    ZERO_POINT = "zero_point"
    SUN_ALTITUDE = "sun_altitude"


class GroupStat(StrEnum):
    """Group statistic after `_`: dispersion is Qn (ADR 0039), `_mad` its old name."""

    MEDIAN = "median"
    DISPERSION = "dispersion"
    MIN = "min"
    MAX = "max"


class Problem(StrEnum):
    """Why a formula does not read; the page says it with the board's words."""

    EMPTY = "empty"
    UNKNOWN_MEASURE = "unknown_measure"
    BAD_SUFFIX = "bad_suffix"
    BAD_SIGN = "bad_sign"
    ENDS_EARLY = "ends_early"
    MISSING_OPERAND = "missing_operand"
    MISSING_PARENTHESIS = "missing_parenthesis"
    ONE_COMPARISON = "one_comparison"
    LOGIC_NEEDS_COMPARISONS = "logic_needs_comparisons"
    TRAILING = "trailing"
    MISSING_COMPARISON = "missing_comparison"
    TOO_DEEP = "too_deep"


# Italian names and SubframeSelector names, lower case, as the board reads them (v63 2.1).
NAMES: dict[str, Measure] = {
    "fwhm": Measure.FWHM,
    "hfd": Measure.HFD,
    "stelle": Measure.STARS,
    "eccentricità": Measure.ECCENTRICITY,  # glifo-ok: the word the user types
    "eccentricita": Measure.ECCENTRICITY,
    "ecc": Measure.ECCENTRICITY,
    "snr": Measure.SNR,
    "fondo": Measure.BACKGROUND,
    "gradiente": Measure.GRADIENT,
    "altezza": Measure.ALTITUDE,
    "peso": Measure.SIGNAL_WEIGHT,
    "psfsignalweight": Measure.SIGNAL_WEIGHT,
    "scie": Measure.TRAILS,
    "fondoalsecondo": Measure.SKY_RATE,
    "skyrate": Measure.SKY_RATE,
    "lunaaltezza": Measure.MOON_ALTITUDE,
    "lunadistanza": Measure.MOON_SEPARATION,
    "lunailluminata": Measure.MOON_ILLUMINATION,
    "psfresidual": Measure.PSF_RESIDUAL,
    "fwhmsigma": Measure.FWHM_SIGMA,
    "eccentricitysigma": Measure.ECCENTRICITY_SIGMA,
    "stellesature": Measure.SATURATED,
    "psfflux": Measure.PSF_FLUX,
    "psfmeanflux": Measure.PSF_MEAN_FLUX,
    "psfcount": Measure.PSF_COUNT,
    "median": Measure.MEDIAN,
    "sigma": Measure.SIGMA,
    "entropia": Measure.ENTROPY,
    "noiseratio": Measure.NOISE_RATIO,
    "mstar": Measure.MSTAR,
    "nstar": Measure.NSTAR,
    "banderighe": Measure.ROW_BANDING,
    "bandecolonne": Measure.COLUMN_BANDING,
    "latochiaro": Measure.GRADIENT_ANGLE,
    "azimut": Measure.AZIMUTH,
    "angoloorario": Measure.HOUR_ANGLE,
    "latopilastro": Measure.PIER_SIDE,
    "puntozero": Measure.ZERO_POINT,
    "solealtezza": Measure.SUN_ALTITUDE,
}
# Suffixes after `_` naming a group statistic, as the user types them.
SUFFIXES: dict[str, GroupStat] = {
    "mediana": GroupStat.MEDIAN,
    "dispersione": GroupStat.DISPERSION,
    "mad": GroupStat.DISPERSION,
    "min": GroupStat.MIN,
    "max": GroupStat.MAX,
}
_DIGRAPHS = {"<=": "≤", ">=": "≥", "&&": "e", "||": "o"}  # glifo-ok: the board's signs
_ONE_CHAR = {"×": "*", "÷": "/", "−": "-"}  # glifo-ok: the board's signs
_SIGNS = "<>≤≥+-−*/×÷()"  # glifo-ok: the board's signs
_NUMBER = re.compile(r"\d+(?:[.,]\d+)?")  # a number, decimal point or comma
# Latin-1 letters without times and divide, which the board read inside a word.
_WORD = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿ_]+")  # glifo-ok: accented letters of Italian words
MAX_DEPTH = 50  # [T] parentheses or minus signs one inside the other; Python's stack holds ~90
_COMPARE = "<>≤≥"  # glifo-ok: the board's signs
_PRODUCT, _SUM = "*/", "+-"  # Operators of the two precedence levels: product binds tighter.

Lookup = Callable[[Measure, GroupStat | None], float | None]
_Num = Callable[[Lookup], float | None]
_Bool = Callable[[Lookup], bool | None]


class ExpressionError(ValueError):
    """A formula that does not read: the problem and the word or sign it is about."""

    def __init__(self, problem: Problem, word: str = "") -> None:
        """Keeps the problem and the word it was found at."""
        super().__init__(f"{problem}: {word}")
        self.problem = problem
        self.word = word


@dataclass(frozen=True)
class _Token:
    """One token of a formula: an operator, a number, or a measure with its group statistic."""

    kind: str  # op, num, measure
    text: str
    number: float = 0.0
    measure: Measure | None = None
    stat: GroupStat | None = None


@dataclass(frozen=True)
class _Node:
    """A number (`num`) or a comparison (`test`), never both."""

    num: _Num | None = None
    test: _Bool | None = None


@dataclass(frozen=True)
class Expression:
    """A formula that reads: `evaluate` says True (goes), False (stays) or None (no say)."""

    text: str
    uses: frozenset[Measure]
    _test: _Bool

    def evaluate(self, lookup: Lookup) -> bool | None:
        """Runs the formula on one frame's values: True goes, False stays, None no say."""
        return self._test(lookup)


def _word_token(word: str) -> _Token:
    """A formula word as a token: `e`/`o` (and/or), or a measure with its group statistic."""
    low = word.lower()
    if low in ("e", "and"):
        return _Token("op", "e")
    if low in ("o", "or"):
        return _Token("op", "o")
    base, _, suffix = low.partition("_")
    if base not in NAMES:
        raise ExpressionError(Problem.UNKNOWN_MEASURE, word)
    if "_" in low and suffix not in SUFFIXES:
        raise ExpressionError(Problem.BAD_SUFFIX, word.split("_")[0])
    return _Token("measure", word, measure=NAMES[base], stat=SUFFIXES.get(suffix))


def _tokens(text: str) -> list[_Token]:
    """The formula split into signs, numbers and words; an unknown sign is an ExpressionError."""
    out: list[_Token] = []
    i = 0
    while i < len(text):
        c = text[i]
        if c.isspace():
            i += 1
        elif text[i : i + 2] in _DIGRAPHS:
            out.append(_Token("op", _DIGRAPHS[text[i : i + 2]]))
            i += 2
        elif c in _SIGNS:
            out.append(_Token("op", _ONE_CHAR.get(c, c)))
            i += 1
        elif number := _NUMBER.match(text, i):
            out.append(_Token("num", number[0], number=float(number[0].replace(",", "."))))
            i = number.end()
        elif word := _WORD.match(text, i):
            out.append(_word_token(word[0]))
            i = word.end()
        else:
            raise ExpressionError(Problem.BAD_SIGN, c)
    return out


def _arith(a: _Num, b: _Num, op: str) -> _Num:
    """Sum, difference, product or quotient of two terms; None if a term is missing or on x/0."""

    def run(lookup: Lookup) -> float | None:
        x, y = a(lookup), b(lookup)
        if x is None or y is None:
            return None
        if op == "+":
            return x + y
        if op == "-":
            return x - y
        if op == "*":
            return x * y
        return None if y == 0 else x / y

    return run


def _compare(a: _Num, b: _Num, op: str) -> _Bool:
    """Comparison of two terms (less, greater, or equal-to variants); None on a missing term."""

    def run(lookup: Lookup) -> bool | None:
        x, y = a(lookup), b(lookup)
        if x is None or y is None:
            return None
        if op == "<":
            return x < y
        if op == ">":
            return x > y
        return x <= y if op == "≤" else x >= y  # glifo-ok: the board's sign

    return run


def _logic(a: _Bool, b: _Bool, word: str) -> _Bool:
    """`e` (and) or `o` (or) of two comparisons; None when either has no say."""

    def run(lookup: Lookup) -> bool | None:
        x, y = a(lookup), b(lookup)
        if x is None or y is None:
            return None
        return (x and y) if word == "e" else (x or y)

    return run


def _measure(token: _Token) -> _Num:
    """A measure term: the frame's value, or its group's statistic, as the lookup gives it."""
    measure, stat = token.measure, token.stat
    assert measure is not None
    return lambda lookup: lookup(measure, stat)


def _negate(a: _Num) -> _Num:
    """Unary minus of a term; None stays None."""

    def run(lookup: Lookup) -> float | None:
        v = a(lookup)
        return None if v is None else -v

    return run


class _Parser:
    """Recursive descent, the board's order: o < e < compare < + - < * / < unary minus."""

    def __init__(self, tokens: list[_Token]) -> None:
        """Starts at the first token, with no measure used yet."""
        self.tokens = tokens
        self.at = 0
        self.uses: set[Measure] = set()

    def _op(self) -> str | None:
        """The operator under the cursor, None at the end or on a number or measure."""
        if self.at < len(self.tokens) and self.tokens[self.at].kind == "op":
            return self.tokens[self.at].text
        return None

    def _is(self, text: str) -> bool:
        """Whether the current token is this operator."""
        return self._op() == text

    def _atom(self) -> _Node:
        """Parses a number, a measure or a bracketed formula; raises when the text ends or a token
        is wrong."""
        if self.at >= len(self.tokens):
            raise ExpressionError(Problem.ENDS_EARLY)
        token = self.tokens[self.at]
        if token.kind == "num":
            self.at += 1
            value = token.number
            return _Node(num=lambda _: value)
        if token.kind == "measure":
            self.at += 1
            if token.stat is None and token.measure is not None:
                self.uses.add(token.measure)
            return _Node(num=_measure(token))
        if token.text == "(":
            self.at += 1
            node = self.either()
            if not self._is(")"):
                raise ExpressionError(Problem.MISSING_PARENTHESIS)
            self.at += 1
            return node
        raise ExpressionError(Problem.MISSING_OPERAND, token.text)

    def _unary(self) -> _Node:
        """Parses a minus sign before an atom, any number of times."""
        if self._is("-"):
            self.at += 1
            inner = _number(self._unary())
            return _Node(num=_negate(inner))
        return self._atom()

    def _binary(self, sub: Callable[[], _Node], ops: str) -> _Node:
        """Parses a left-to-right chain of operands joined by the given arithmetic operators."""
        a = sub()
        while (op := self._op()) is not None and op in ops:
            self.at += 1
            a = _Node(num=_arith(_number(a), _number(sub()), op))
        return a

    def _product(self) -> _Node:
        """Parses factors joined by multiplication or division."""
        return self._binary(self._unary, _PRODUCT)

    def _sum(self) -> _Node:
        """Parses terms joined by addition or subtraction."""
        return self._binary(self._product, _SUM)

    def _comparison(self) -> _Node:
        """Parses a sum, compared with a second one when a comparison operator follows."""
        a = self._sum()
        if (op := self._op()) is not None and op in _COMPARE:
            self.at += 1
            b = self._sum()
            return _Node(test=_compare(_number(a), _number(b), op))
        return a

    def _joined(self, sub: Callable[[], _Node], word: str) -> _Node:
        """Parses operands joined by a logic word; raises when one side is not a comparison."""
        a = sub()
        while self._is(word):
            self.at += 1
            b = sub()
            if a.test is None or b.test is None:
                raise ExpressionError(Problem.LOGIC_NEEDS_COMPARISONS, word)
            a = _Node(test=_logic(a.test, b.test, word))
        return a

    def _both(self) -> _Node:
        """Parses comparisons joined by "e" (and)."""
        return self._joined(self._comparison, "e")

    def either(self) -> _Node:
        """Parses the whole formula: alternatives joined by "o" (or), the lowest precedence."""
        return self._joined(self._both, "o")


def _number(node: _Node) -> _Num:
    """A comparison where a number goes: one comparison at a time (the board's message)."""
    if node.num is None:
        raise ExpressionError(Problem.ONE_COMPARISON)
    return node.num


def _check_depth(tokens: list[_Token]) -> None:
    """The parser's nesting counted on the tokens before any recursion: the verdict never spends
    the stack, whatever wraps each call (mutmut, a debugger)."""
    carried: list[int] = []  # unary minus signs waiting on each open parenthesis
    signs = 0
    previous: _Token | None = None
    for token in tokens:
        operand_start = previous is None or (previous.kind == "op" and previous.text != ")")
        if token.text == "-" and operand_start:
            signs += 1
        elif token.text == "(":
            carried.append(signs)
            signs = 0
        else:
            if token.text == ")" and carried:
                carried.pop()
            signs = 0
        if sum(carried) + len(carried) + signs > MAX_DEPTH:
            raise ExpressionError(Problem.TOO_DEEP)
        previous = token


def parse(text: str) -> Expression:
    """Read a formula or raise ExpressionError with the board's problem."""
    stripped = text.strip()
    if not stripped:
        raise ExpressionError(Problem.EMPTY)
    tokens = _tokens(stripped)
    _check_depth(tokens)
    parser = _Parser(tokens)
    node = parser.either()
    if parser.at < len(parser.tokens):
        raise ExpressionError(Problem.TRAILING)
    if node.test is None:
        raise ExpressionError(Problem.MISSING_COMPARISON)
    return Expression(stripped, frozenset(parser.uses), node.test)
