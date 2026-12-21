"""Leitura das páginas /dates do researchr, que têm a mesma tabela em todos os eventos."""

import re
import urllib.parse

from .datas import datas, texto
from .paginas import baixar


def norm(url):
    return urllib.parse.unquote(url or '').split('#')[0].split('?')[0].rstrip('/').lower()


def pagina_dates(e):
    """URL(s) da página /dates do researchr para o evento."""
    urls = [e.get('source') or '', e['url']] + [t.get('url') or '' for t in e.get('tracks', [])]
    saida = []
    for u in urls:
        x = re.match(r'https?://([^/]+)/(?:home|track|dates)/([^/?#]+)', u)
        if x and x[1] == 'conf.researchr.org':
            saida.append(f'https://conf.researchr.org/dates/{x[2]}')
        elif re.search(r'sigplan\.org|splashcon\.org|ecoop\.org|cgo\.org|icer\.acm|sigcse-ts', u):
            saida.append('https://' + urllib.parse.urlparse(u).netloc + '/dates')
    return list(dict.fromkeys(saida))


def linhas_dates(url):
    """[(data, trilha, o quê, url da trilha)] da tabela do researchr."""
    linhas = []
    for x in re.finditer(r'(?s)<tr([^>]*)>(.*?)</tr>', baixar(url)):
        cel = [texto(c).strip() for c in re.findall(r'(?s)<td[^>]*>(.*?)</td>', x[2])]
        if len(cel) < 3:
            continue
        href = re.search(r'href="([^"]+)"', x[1])
        ds = datas(cel[0])
        if ds:
            linhas.append((ds[-1][0], cel[1], cel[2], norm(href[1]) if href else ''))
    return linhas
