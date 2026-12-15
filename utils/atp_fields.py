"""Write real numbers in the fixed-width fields of ATP cards.

ATP reads some fields with implied decimals. For example, it reads the
6-column resistance field of a branch card as E6.2: "1e-05" (no decimal
point) becomes 1e-07, and "1" becomes 0.01. A number with an exponent must
also be right-adjusted in its field. So SEM always writes a decimal point.
"""

import re

from utils.errors import InputError

_EXPONENT = re.compile(r"[eEdD]")


def real_text(value: float, width: int, name: str = "value") -> str:
    """Shortest exact text of value, with a decimal point, in width columns."""
    value = float(value)
    candidates = []

    for decimals in range(18):
        text = f"{value:.{decimals}f}"
        if float(text) == value:
            if "." not in text:
                text += "."
            if text.startswith("0."):
                text = text[1:]
            elif text.startswith("-0."):
                text = "-" + text[2:]
            candidates.append(text)
            break

    for digits in range(18):
        mantissa, exponent = f"{value:.{digits}E}".split("E")
        if float(f"{mantissa}E{exponent}") == value:
            if "." not in mantissa:
                mantissa += "."
            candidates.append(f"{mantissa}E{int(exponent)}")
            break

    for text in candidates:
        if len(text) <= width:
            return text
    raise InputError(
        f"{name} = {value!r} does not fit in an ATP field of {width} columns. "
        f"Use a value with fewer significant digits."
    )


def fit_real(text, width: int, name: str = "value", align: str = "center") -> str:
    """Text for a real number in an ATP field of width columns.

    A plain decimal number with a point that fits stays as SEM wrote it
    before (centered, or right-adjusted with align="right"). Other numbers
    get a decimal point and are right-adjusted.

    Raises InputError (a ValueError) if the number does not fit.
    """
    text = str(text).strip()
    if "." in text and not _EXPONENT.search(text) and len(text) <= width:
        return text.rjust(width) if align == "right" else text.center(width)
    try:
        value = float(text)
    except ValueError:
        raise InputError(f"{name} = {text!r} is not a number.") from None
    return real_text(value, width, name).rjust(width)
