"""Decide o que mudar em um registro a partir das linhas da trilha dele no researchr.

Uma mudança só é proposta quando há uma única leitura possível; o que for ambíguo vira aviso para revisão manual.
"""

import re
from datetime import date, timedelta

from .researchr import norm

IGNORAR = re.compile(
    r'camera|final version|author registration|optional|accepted (rr|report)|emse|arxiv|\bcall\b|revis|rebuttal|response'
    r'|clarification|discussion|bidding|review|publication|published|public\b|early', re.I)
NOTIFICACAO = re.compile(r'notif|decision|resultado', re.I)
RESUMO = re.compile(r'abstract|resumo|registro|registration', re.I)
SUBMISSAO = re.compile(r'submi|deadline|due|proposal|paper|artifact|nominat|chamada|envio|open until', re.I)
CAMPOS = ('deadline', 'abstract', 'notification')
DIAS_PRORROGACAO = 21  # prazo vencido há pouco ainda pode ter sido prorrogado
DIAS_MUDANCA = 90  # mudança maior que isso não é gravada sozinha


def tipo(rotulo):
    """'deadline', 'abstract', 'notification' ou None, pelo texto da coluna What."""
    if NOTIFICACAO.search(rotulo) and not re.search(r'camera', rotulo, re.I):
        return 'notification'
    if IGNORAR.search(rotulo):
        return None
    if RESUMO.search(rotulo):
        return 'abstract'
    return 'deadline' if SUBMISSAO.search(rotulo) else None


def somar(d, dias):
    return (date.fromisoformat(d) + timedelta(days=dias)).isoformat()


def linhas_da_trilha(t, linhas):
    url = norm(t.get('url'))
    return [lin for lin in linhas if url and lin[3] == url]


def linhas_principais(e, linhas):
    """Linhas do research track: pela URL em `source` ou, sem ela, pela trilha que tem as datas já salvas."""
    if '/track/' in (e.get('source') or ''):
        achadas = linhas_da_trilha({'url': e['source']}, linhas)
        if achadas:
            return achadas
    outras = {norm(t.get('url')) for t in e.get('tracks', [])}
    salvas = {(c, r[c]) for r in [e, *e.get('cycles', [])] for c in CAMPOS if r.get(c)}
    pontos = {}
    for d, _, rotulo, url in set(linhas):
        if url and url not in outras and (tipo(rotulo), d) in salvas:
            pontos[url] = pontos.get(url, 0) + 1
    melhor = [u for u, p in pontos.items() if p == max(pontos.values())]
    return [lin for lin in linhas if lin[3] == melhor[0]] if len(melhor) == 1 else []


def propor(r, linhas, ini):
    """(mudanças {campo: valor}, avisos [texto]) para um registro: evento, ciclo ou trilha."""
    por_tipo = {c: sorted({lin[0] for lin in linhas if tipo(lin[2]) == c}) for c in CAMPOS}
    mudancas, avisos = {}, []
    prazo = r.get('deadline')
    if not prazo:
        futuras = [d for d in por_tipo['deadline'] if d >= ini]
        if len(futuras) > 1:
            avisos.append('mais de um prazo possível: ' + ', '.join(futuras))
        if len(futuras) != 1:
            return mudancas, avisos
        prazo = mudancas['deadline'] = futuras[0]
    elif prazo >= somar(ini, -DIAS_PRORROGACAO) and prazo not in por_tipo['deadline']:
        unica = por_tipo['deadline'][0] if len(por_tipo['deadline']) == 1 else None
        if unica and somar(prazo, -DIAS_MUDANCA) <= unica <= somar(prazo, DIAS_MUDANCA):
            prazo = mudancas['deadline'] = unica
        else:
            avisos.append(f'prazo salvo {prazo} não está na tabela')
            return mudancas, avisos

    if prazo >= ini:
        resumos = [d for d in por_tipo['abstract'] if somar(prazo, -60) <= d < prazo]
        salvo = r.get('abstract')
        if salvo not in resumos:
            if len(resumos) == 1:
                mudancas['abstract'] = resumos[0]
            elif salvo or resumos:
                avisos.append(f'resumo salvo {salvo}; na tabela: {", ".join(resumos) or "nenhum"}')

    # A primeira notificação depois do prazo é a dele, mesmo com várias rodadas na tabela.
    notificacoes = [d for d in por_tipo['notification'] if d > prazo]
    salva = r.get('notification')
    if (not salva or salva >= ini) and salva not in notificacoes:
        if notificacoes:
            mudancas['notification'] = notificacoes[0]
        elif salva:
            avisos.append(f'notificação salva {salva} não está na tabela')
    return mudancas, avisos


def aplicar(r, campo, valor):
    """Grava o campo, mantendo resumo e notificação logo depois do prazo."""
    if campo in r:
        r[campo] = valor
        return
    itens = list(r.items())
    antes = CAMPOS[:CAMPOS.index(campo)]
    pos = max(i for i, (c, _) in enumerate(itens) if c in antes) + 1
    itens.insert(pos, (campo, valor))
    r.clear()
    r.update(itens)
