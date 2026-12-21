"""Extração de texto e de datas (português e inglês) de páginas HTML."""

import html
import re
from datetime import date
from functools import lru_cache

MESES = {m: i // 3 + 1 for i, m in enumerate(
    'jan january janeiro feb february fevereiro mar march março apr april abril may mai maio jun june junho '
    'jul july julho aug august agosto sep september setembro oct october outubro nov november novembro '
    'dec december dezembro'.split())}
MESES.update(fev=2, abr=4, ago=8, sept=9, set=9, out=10, dez=12)
M = r'(' + '|'.join(sorted(MESES, key=len, reverse=True)) + r')\b\.?'


@lru_cache(None)
def texto(pagina):
    """Texto visível, sem datas riscadas (prazo antigo de uma prorrogação)."""
    pagina = re.sub(r'(?is)<!--.*?-->|<(script|style|s|del|strike)\b[^>]*>.*?</\1>', ' ', pagina)
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', pagina)))


@lru_cache(None)
def datas(t, ano=None):
    """((data, posição), …). Datas sem ano só contam se `ano` for informado."""
    achadas = []

    def add(a, m, d, pos):
        try:
            m = MESES[m.lower()] if not m.isdigit() else int(m)
            achadas.append((date(int(a), m, int(d)).isoformat(), pos))
        except (ValueError, KeyError):
            pass
    o = r'(?:st|nd|rd|th|º)?'
    for x in re.finditer(r'\b(20\d\d)-(\d\d)-(\d\d)', t):
        add(x[1], x[2], x[3], x.start())
    for x in re.finditer(r'\b(\d\d?)/(\d\d?)/(20\d\d)\b', t):
        add(x[3], x[2], x[1], x.start())
    for x in re.finditer(rf'(?i)\b(\d\d?){o}\s*(?:de\s+|of\s+)?{M},?\s*(?:de\s+)?(20\d\d)?', t):
        if x[3] or ano:
            add(x[3] or ano, x[2], x[1], x.start())
    for x in re.finditer(rf'(?i)\b{M}\s*(\d\d?){o}\b(?:\s*\([^)]*\))?(?:,?\s*(20\d\d)\b)?', t):
        if x[3] or ano:
            add(x[3] or ano, x[1], x[2], x.start())
    return tuple(achadas)
