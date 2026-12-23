"""Download das páginas oficiais, com o Chrome para as que dependem de JavaScript."""

import html
import http.client
import logging
import os
import re
import shutil
import subprocess
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from functools import lru_cache
from threading import Semaphore

from .datas import datas, texto

log = logging.getLogger(__name__)

LINKS = re.compile(r'dates|deadline|call|cfp|cfc|submi|chamada|paper|author', re.I)
CHROME = next((c for c in (
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    shutil.which('google-chrome'), shutil.which('chromium')) if c and os.path.exists(c)), None)
VAGAS_CHROME = Semaphore(max(2, min(5, (os.cpu_count() or 4) // 2)))


@lru_cache(None)
def baixar(url):
    """HTML da página, ou '' se não abrir."""
    pedido = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (deadline-checker)'})
    for espera in (1, 4, None):
        try:
            with urllib.request.urlopen(pedido, timeout=20) as r:
                if 'html' not in r.headers.get('Content-Type', 'html'):
                    return ''
                return r.read(5_000_000).decode('utf-8', 'replace')
        except urllib.error.HTTPError as erro:
            log.info('HTTP %s %s', erro.code, url)
            if erro.code != 429 and erro.code < 500:
                return ''
        except (OSError, http.client.HTTPException) as erro:
            log.info('%r %s', erro, url)
        if espera:
            time.sleep(espera)
    return ''


@lru_cache(None)
def renderizar(url, espera=6000):
    """HTML depois do JavaScript (sites da SBC, CBSoft etc.); `espera` é o tempo virtual, em ms."""
    if not CHROME:
        return ''
    with VAGAS_CHROME, tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as perfil:
        inicio = time.monotonic()
        try:
            return subprocess.run(
                [CHROME, '--headless=new', f'--user-data-dir={perfil}', f'--virtual-time-budget={espera}', '--dump-dom', url],
                capture_output=True, text=True, errors='replace', timeout=30).stdout
        except subprocess.TimeoutExpired:
            return ''
        finally:
            log.info('Chrome: %.1fs %s', time.monotonic() - inicio, url)


def paginas_do_site(urls, exige_data=True, seguir=True):
    """As páginas dadas e os links delas, no mesmo site, que parecem falar de prazos.

    Sem datas no HTML, tenta de novo com JavaScript; se `exige_data` for falso, só quando a página vem quase vazia.
    Com `seguir` falso, lê só as páginas dadas.
    """
    urls = [u for u in dict.fromkeys(urls) if u and 'cgi.gustavopinto.org' not in u]
    pags = {}
    for u in urls:
        pags[u] = baixar(u)
        # O ano só serve para contar também as datas escritas sem ano.
        if not datas(texto(pags[u]), '2000') and (exige_data or len(texto(pags[u])) < 1500):
            pags[u] = renderizar(u) or pags[u]
            if len(texto(pags[u])) < 1500 and not datas(texto(pags[u]), '2000'):
                # Ainda vazia: com a máquina ocupada, o Chrome pode devolver a página antes de carregar.
                pags[u] = renderizar(u, espera=15000) or pags[u]
    extras = []
    for u, p in list(pags.items()) if seguir else []:
        for h, rotulo in re.findall(r'(?is)<a\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>', p):
            alvo = urllib.parse.urljoin(u, html.unescape(h)).split('#')[0]
            if urllib.parse.urlparse(alvo).netloc == urllib.parse.urlparse(u).netloc \
                    and LINKS.search(h + ' ' + texto(rotulo)) and alvo not in pags and not alvo.endswith('.pdf'):
                extras.append(alvo)
    extras = sorted(dict.fromkeys(extras), key=lambda a: not re.search(r'date|deadline', a, re.I))[:12]
    for a in extras:
        pags[a] = baixar(a)
    return {u: texto(p) for u, p in pags.items() if p}
