"""Comparação entre as datas salvas e as publicadas nos sites oficiais."""

from datetime import date
from typing import NamedTuple

from .datas import datas
from .paginas import baixar, paginas_do_site
from .propostas import CAMPOS, IGNORAR, NOTIFICACAO, RESUMO, SUBMISSAO, linhas_da_trilha, linhas_principais, propor, somar, tipo
from .researchr import linhas_dates, pagina_dates

NOMES = {'deadline': 'prazo', 'abstract': 'resumo', 'notification': 'notificação'}


class Achado(NamedTuple):
    situacao: str  # OK, REVISAR, NOVO ou MANUAL
    mensagem: str
    mudanca: tuple | None = None  # (registro, campo, valor), se puder ser gravada sem revisão


def registros(e):
    """[(rótulo, registro, trilha ou None)]: o evento (ou cada ciclo) e as trilhas."""
    ciclos = [(c['label'], c, None) for c in e.get('cycles', [])]
    return (ciclos or [('', e, None)]) + [(t['track'], t, t) for t in e.get('tracks', [])]


def trechos(paginas, ano):
    """[(data, contexto antes da data, url)] de todas as páginas."""
    return [(d, t[max(0, p - 60):p + 12], u) for u, t in paginas.items() for d, p in datas(t, ano)]


def pela_tabela(nome, r, linhas, url, ini, fim):
    """Compara um registro com as linhas da trilha dele no researchr."""
    mudancas, avisos = propor(r, linhas, ini)
    saida = [Achado('REVISAR', f'{nome}: {a} | {url}') for a in avisos]
    for campo in CAMPOS:
        salvo, novo = r.get(campo), mudancas.get(campo)
        if novo:
            if salvo or novo <= fim:
                situacao = 'REVISAR' if salvo else 'NOVO'
                mensagem = f'{nome}: {NOMES[campo]} {salvo or "a definir"} → {novo} | {url}'
                saida.append(Achado(situacao, mensagem, (r, campo, novo)))
        elif salvo and ini <= salvo <= fim and not avisos:
            rotulo = next((lin[2] for lin in linhas if lin[0] == salvo and tipo(lin[2]) == campo), '')
            saida.append(Achado('OK', f'{nome}: {NOMES[campo]} {salvo} | {rotulo}'))
    return saida


def pelo_site(nome, r, fontes, ini, fim):
    """Confere se as datas do registro aparecem nas páginas oficiais; `fontes` vai da mais específica à mais geral."""
    alvo = [(c, r[c]) for c in CAMPOS if r.get(c) and ini <= r[c] <= fim]
    if not alvo:
        return []
    saida, paginas = [], {}
    fontes = list(dict.fromkeys(f for f in fontes if f))
    for fonte in fontes:
        paginas.update(paginas_do_site([fonte]))
        if all(any(x == d for x, _, _ in trechos(paginas, d[:4])) for _, d in alvo):
            break
    for campo, d in alvo:
        achados = trechos(paginas, d[:4])
        # Prefere o trecho cujo texto combina com o campo.
        certos = sorted((a for a in achados if a[0] == d), key=lambda a: tipo(a[1]) != campo)
        if certos:
            saida.append(Achado('OK', f'{nome}: {NOMES[campo]} {d} | …{certos[0][1]}… | {certos[0][2]}'))
        elif not achados:
            saida.append(Achado('MANUAL', f'{nome}: {NOMES[campo]} {d}: não achei datas no site | {fontes[0]}'))
        else:
            perto = [f'{x} «{ctx.strip()}»' for x, ctx, _ in achados
                     if abs((date.fromisoformat(x) - date.fromisoformat(d)).days) <= 45]
            info = '; '.join(list(dict.fromkeys(perto))[:4]) or 'nenhuma data próxima'
            saida.append(Achado('REVISAR', f'{nome}: {NOMES[campo]} salvo {d} não aparece no site: {info} | {fontes[0]}'))

    prazo = r.get('deadline')
    achados = trechos(paginas, (prazo or ini)[:4])
    if ('deadline', prazo) in alvo and any(x == prazo for x, _, _ in achados):
        pagina = next(u for x, _, u in achados if x == prazo)
        na_pagina = sorted(a for a in achados if a[2] == pagina)
        if not r.get('abstract'):
            falta = next((x for x, ctx, _ in na_pagina if max(ini, somar(prazo, -21)) <= x < prazo
                          and RESUMO.search(ctx) and not IGNORAR.search(ctx) and not NOTIFICACAO.search(ctx)), None)
            if falta:
                saida.append(Achado('NOVO', f'{nome}: parece ter resumo em {falta}, não registrado | {pagina}'))
        if not r.get('notification'):
            falta = next((x for x, ctx, _ in na_pagina if prazo < x <= somar(prazo, 200) and NOTIFICACAO.search(ctx[-45:])), None)
            if falta:
                saida.append(Achado('NOVO', f'{nome}: parece ter notificação em {falta}, não registrada | {pagina}'))
    return saida


def sem_prazo(nome, e, t, fonte, ini):
    """Procura no site um prazo para evento ou trilha "a definir"."""
    # De uma trilha, lê só a página dela: os links levam aos prazos das outras.
    paginas = paginas_do_site([fonte], exige_data=False, seguir=not t)
    # Página dividida com o evento ou com outra trilha: as datas já salvas são dos outros.
    dividida = t and [e['url'], e.get('source'), *(x.get('url') for x in e['tracks'])].count(fonte) > 1
    conhecidas = {r.get(c) for _, r, _ in registros(e) for c in CAMPOS} if dividida else set()
    if not paginas:
        return [Achado('MANUAL', f'{nome}: site não abriu | {fonte}')]
    achadas = {}
    for x, ctx, u in sorted(trechos(paginas, None)):
        if x not in conhecidas and ini <= x < (e.get('start') or '9999') and SUBMISSAO.search(ctx) and not IGNORAR.search(ctx) \
                and not NOTIFICACAO.search(ctx):
            achadas.setdefault(x, Achado('NOVO', f'{nome}: possível prazo {x} | …{ctx}… | {u}'))
    return list(achadas.values())[:4] or [Achado('OK', f'{nome}: continua sem prazo publicado')]


def verificar(e, ini, fim):
    """Achados do evento para as datas entre `ini` e `fim` ('9999' inclui também o que está "a definir")."""
    dates = pagina_dates(e)
    linhas = [lin for u in dates for lin in linhas_dates(u)]
    evento = f"{e['acronym']} {e['year']}"
    # Uma tabela que não abre não pode passar por "nada mudou".
    saida = [Achado('MANUAL', f'{evento}: tabela de datas não abriu | {u}') for u in dates if not baixar(u)]
    principais = linhas_principais(e, linhas)
    for rotulo, r, t in registros(e):
        nome = f'{evento}: {rotulo}' if rotulo else evento
        proprias = linhas_da_trilha(t, linhas) if t else principais
        if proprias and (t or r.get('deadline')):
            saida += pela_tabela(nome, r, proprias, dates[0], ini, fim)
            if not r.get('deadline') and fim == '9999' and not any(tipo(x[2]) == 'deadline' and x[0] >= ini for x in proprias):
                saida.append(Achado('OK', f'{nome}: continua sem prazo publicado'))
        elif r.get('deadline'):
            saida += pelo_site(nome, r, [t.get('url') or e.get('source')] if t else [e.get('source'), e['url']], ini, fim)
        elif fim == '9999' and t:
            saida += sem_prazo(nome, e, t, t.get('url') or e['url'], ini)
        elif fim == '9999':
            # A página /dates pode ser dividida com outros eventos (ex.: GPCE no SPLASH).
            sigla = e['acronym'].lower()
            futuras = sorted({lin[:3] for lin in linhas if (sigla in lin[3] or sigla in lin[1].lower())
                              and lin[0] >= ini and tipo(lin[2]) == 'deadline'})
            saida += [Achado('NOVO', f'{nome}: site publicou {d} | {trilha} | {o}') for d, trilha, o in futuras]
            if linhas and not futuras:
                saida.append(Achado('OK', f'{nome}: continua sem prazo publicado'))
            elif not linhas:
                # Se a fonte já é a chamada desta edição, ela basta: a página inicial pode ter prazos de outros eventos.
                fonte = e.get('source') or ''
                saida += sem_prazo(nome, e, None, fonte if str(e['year']) in fonte else e['url'], ini)
    return saida
