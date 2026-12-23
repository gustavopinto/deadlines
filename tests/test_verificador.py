"""Testes sem internet: as páginas vêm de um dicionário no lugar do download."""

import pytest

from deadlines import paginas, researchr, verificador
from deadlines.verificador import verificar

SITE = 'https://exemplo.org/2027/'
DATES = 'https://conf.researchr.org/dates/conf-2027'
TRILHA = 'https://conf.researchr.org/track/conf-2027/conf-2027-'


def linha(quando, trilha, oque, slug):
    return f'<tr href="{TRILHA}{slug}"><td>{quando}</td><td>{trilha}</td><td>{oque}</td></tr>'


@pytest.fixture
def web(monkeypatch):
    conteudo = {}
    for modulo in (paginas, researchr, verificador):
        monkeypatch.setattr(modulo, 'baixar', lambda url: conteudo.get(url, ''))
    monkeypatch.setattr(paginas, 'renderizar', lambda url, **_: '')
    return conteudo


def evento(**campos):
    return {'acronym': 'CONF', 'year': 2027, 'url': SITE, 'source': SITE, 'deadline': '2027-05-11', **campos}


def situacoes(e):
    return [x.situacao for x in verificar(e, '2027-01-01', '9999')]


def test_site_confirma_a_data(web):
    web[SITE] = 'Paper submission: May 11, 2027'
    assert situacoes(evento()) == ['OK']


def test_prazo_prorrogado(web):
    web[SITE] = 'Paper submission: <s>May 11, 2027</s> May 18, 2027'
    (situacao, mensagem, mudanca), = verificar(evento(), '2027-01-01', '9999')
    assert situacao == 'REVISAR' and '2027-05-18' in mensagem
    assert mudanca is None  # fora do researchr, nunca grava sozinho


def test_resumo_nao_registrado(web):
    web[SITE] = 'Abstract submission: May 4, 2027. Full paper submission: May 11, 2027'
    assert 'NOVO' in situacoes(evento())
    assert situacoes(evento(abstract='2027-05-04')) == ['OK', 'OK']


def test_prazo_publicado_para_evento_a_definir(web):
    web[SITE] = 'Paper submission: May 11, 2027'
    assert situacoes(evento(deadline=None)) == ['NOVO']


def test_site_fora_do_ar(web):
    assert situacoes(evento()) == ['MANUAL']


def test_data_de_outra_trilha_nao_confirma(web):
    web[DATES] = linha('Tue 11 May 2027', 'Workshops', 'Submission', 'workshops') \
        + linha('Tue 18 May 2027', 'Posters', 'Submission', 'posters')
    e = evento(deadline='2026-10-01', source=DATES, tracks=[
        {'track': 'Posters', 'deadline': '2027-05-11', 'url': TRILHA + 'posters'}])
    assert situacoes(e) == ['REVISAR']


def test_prazo_fora_da_janela_e_ignorado(web):
    assert verificar(evento(), '2027-01-01', '2027-02-01') == []


def test_notificacao_mudou_no_site(web):
    web[SITE] = 'Paper submission: May 11, 2027. Notification: June 28, 2027'
    assert situacoes(evento(notification='2027-06-21')) == ['OK', 'REVISAR']


def test_notificacao_nao_registrada(web):
    web[SITE] = 'Paper submission: May 11, 2027. Notification: June 28, 2027'
    assert situacoes(evento()) == ['OK', 'NOVO']


def test_trilha_a_definir_ganha_data(web):
    web[SITE] = 'Paper submission: May 11, 2027'
    web[SITE + 'demos'] = 'Submission: May 18, 2027'
    e = evento(tracks=[{'track': 'Demos', 'deadline': None, 'url': SITE + 'demos'}])
    assert situacoes(e) == ['OK', 'NOVO']


def test_trilha_sem_pagina_propria_ignora_datas_do_evento(web):
    web[SITE] = 'Paper submission: May 11, 2027'
    e = evento(tracks=[{'track': 'Demos', 'deadline': None, 'url': SITE}])
    assert situacoes(e) == ['OK', 'OK']


def test_tabela_fora_do_ar_nao_passa_em_silencio(web):
    assert situacoes(evento(deadline='2026-10-01', source=DATES)) == ['MANUAL']
