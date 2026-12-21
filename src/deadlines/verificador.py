"""Comparação entre os prazos salvos e os publicados nos sites oficiais."""

import re
from datetime import date, timedelta

from .datas import datas
from .paginas import paginas_do_site
from .researchr import linhas_dates, norm, pagina_dates

SUBMISSAO = re.compile(r'submi|deadline|abstract|due|proposal|registration|paper|artifact|nominat', re.I)
NAO_SUBMISSAO = re.compile(r'notif|camera|rebuttal|response|discussion|decision|bidding|review|publication|revision|early', re.I)
RESUMO = re.compile(r'abstract|resumo|registro|registration', re.I)


def itens(e):
    """[(rótulo, data, trilha ou None)] de tudo que tem prazo no registro."""
    saida = []

    def add(rotulo, d, t=None):
        if d and (rotulo, d) not in [(r, x) for r, x, _ in saida]:
            saida.append((rotulo, d, t))
    add('resumo', e.get('abstract'))
    for c in e.get('cycles', []):
        add('resumo ' + c['label'], c.get('abstract'))
        add(c['label'], c.get('deadline'))
    if not e.get('cycles'):
        add(e.get('deadline_label') or 'artigo', e.get('deadline'))
    for t in e.get('tracks', []):
        add(t['track'] + ' (resumo)', t.get('abstract'), t)
        add(t['track'], t.get('deadline'), t)
    return saida


def resumo_faltando(pares, ini, d):
    """Data de resumo até 21 dias antes do prazo `d`, em pares (data, contexto)."""
    piso = max(ini, (date.fromisoformat(d) - timedelta(days=21)).isoformat())
    return next((x for x, ctx in sorted(pares) if piso <= x < d and RESUMO.search(ctx) and not NAO_SUBMISSAO.search(ctx)), None)


def verificar(e, ini, fim):
    """[(situação, mensagem)] com situação OK, REVISAR, NOVO ou MANUAL."""
    nome = f"{e['acronym']} {e['year']}"
    alvo = [i for i in itens(e) if ini <= i[1] <= fim]
    vazio = not e.get('deadline') and not e.get('cycles')
    if not alvo and not (vazio and fim == '9999'):
        return []
    saida = []
    dates = pagina_dates(e)
    linhas = [lin for u in dates for lin in linhas_dates(u)]
    if vazio:
        # A página /dates pode ser dividida com outros eventos (ex.: GPCE no SPLASH).
        sigla = e['acronym'].lower()
        proprias = [lin for lin in linhas if sigla in lin[3] or sigla in lin[1].lower()]
        fut = sorted({lin[:3] for lin in proprias
                      if lin[0] >= ini and SUBMISSAO.search(lin[2]) and not NAO_SUBMISSAO.search(lin[2])})
        if fut:
            saida += [('NOVO', f'{nome}: site publicou {d} | {t} | {o}') for d, t, o in fut]
        elif not linhas:
            fonte = e.get('source') or ''
            # Se a fonte já é a chamada desta edição, ela basta: a página inicial pode ter prazos de outros eventos.
            pags = paginas_do_site([fonte if str(e['year']) in fonte else e['url']], exige_data=False)
            ev = {e.get('start'), e.get('end')}
            ach = {}
            for u, t in pags.items():
                for d, p in datas(t):
                    ctx = t[max(0, p - 70):p + 50]
                    if ini <= d and d not in ev and d < (e.get('start') or '9999') and SUBMISSAO.search(ctx):
                        ach.setdefault(d, f'{nome}: possível prazo {d} | …{ctx}… | {u}')
            saida += [('NOVO', m) for _, m in sorted(ach.items())[:4]]
            if not pags:
                saida.append(('MANUAL', f"{nome}: site não abriu | {e['url']}"))
        if not saida:
            saida.append(('OK', f'{nome}: continua sem prazo publicado'))
    pags = None
    for rotulo, d, t in alvo:
        url = norm(t.get('url')) if t else (norm(e.get('source')) if '/track/' in (e.get('source') or '') else '')
        da_trilha = [lin for lin in linhas if url and lin[3] == url]
        # Trilha com página própria, mas ausente da tabela: não vale a data de outra trilha.
        candidatas = da_trilha if t and url else da_trilha or linhas
        achada = sorted((lin for lin in candidatas if lin[0] == d), key=lambda lin: not SUBMISSAO.search(lin[2]))
        sem_resumo = 'resumo' not in rotulo and not (t or e).get('abstract') and not e.get('cycles')
        if achada:
            saida.append(('OK', f'{nome}: {rotulo} {d} | {achada[0][1]}: {achada[0][2]}'))
            r = resumo_faltando([(lin[0], lin[2]) for lin in linhas if lin[3] == achada[0][3]], ini, d)
            if r and sem_resumo:
                saida.append(('NOVO', f'{nome}: {rotulo} tem resumo em {r}, não registrado | {dates[0]}'))
            continue
        if da_trilha:
            info = '; '.join(f'{lin[0]} {lin[2]}' for lin in da_trilha[:8])
            saida.append(('REVISAR', f'{nome}: {rotulo} salvo {d}, mas o site diz: {info} | {dates[0]}'))
            continue
        # Fora do researchr: a data salva precisa aparecer em alguma página oficial.
        if t:
            p_item = paginas_do_site([t.get('url') or e.get('source')])
        else:
            if pags is None:
                pags = paginas_do_site([e.get('source')])
                if not any(x == d for p in pags.values() for x, _ in datas(p, d[:4])):
                    pags = {**pags, **paginas_do_site([e['url']])}
            p_item = pags
        onde = next(((u, p, x) for u, p in p_item.items() for x, _ in datas(p, d[:4]) if x == d), None)
        link = (t or {}).get('url') or e.get('source') or e['url']
        if onde:
            u, p, _ = onde
            pos = next(q for x, q in datas(p, d[:4]) if x == d)
            r = resumo_faltando([(x, p[max(0, q - 50):q + 12]) for x, q in datas(p, d[:4])], ini, d)
            if r and sem_resumo:
                saida.append(('NOVO', f'{nome}: {rotulo} parece ter resumo em {r}, não registrado | {u}'))
            saida.append(('OK', f'{nome}: {rotulo} {d} | …{p[max(0, pos - 50):pos + 50]}… | {u}'))
        elif not any(datas(p, d[:4]) for p in p_item.values()):
            saida.append(('MANUAL', f'{nome}: {rotulo} {d}: não achei datas no site | {link}'))
        else:
            perto = []
            for p in p_item.values():
                for x, q in datas(p, d[:4]):
                    if abs((date.fromisoformat(x) - date.fromisoformat(d)).days) <= 45:
                        perto.append(f'{x} «{p[max(0, q - 45):q + 35].strip()}»')
            info = '; '.join(list(dict.fromkeys(perto))[:4]) or 'nenhuma data próxima'
            saida.append(('REVISAR', f'{nome}: {rotulo} salvo {d} não aparece no site: {info} | {link}'))
    return saida
