"""Display names for INE municipality names.

INE lists names with the article moved to the end ("Coruña, A",
"Rozas de Madrid, Las", "Hospitalet de Llobregat, L'"). Readers expect the
article first. Bilingual names ("Alicante/Alacant") are handled part by part.
"""

from __future__ import annotations

import re

ARTICLES = {"a", "o", "as", "os", "el", "la", "los", "las", "l'", "lo", "els", "les", "es", "sa", "ses", "s'", "se"}
_TRAILING = re.compile(r"^(?P<body>.+), (?P<art>[^\s,]+)$")


def _fix_part(part: str) -> str:
    m = _TRAILING.match(part.strip())
    if not m or m.group("art").lower() not in ARTICLES:
        return part
    art = m.group("art")
    art = art[0].upper() + art[1:]
    sep = "" if art.endswith("'") else " "
    return f"{art}{sep}{m.group('body')}"


def display_name(ine_name: str) -> str:
    return "/".join(_fix_part(p) for p in ine_name.split("/"))
