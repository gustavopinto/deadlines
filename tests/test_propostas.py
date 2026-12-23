"""As tabelas usam rótulos reais do researchr."""

import json

import pytest

from deadlines import cli
from deadlines.propostas import aplicar, linhas_principais, propor, tipo
from deadlines.verificador import Achado

INI = '2026-12-23'


def tabela(*pares, url='https://x/main'):
    return [(d, 'Trilha', rotulo, url) for d, rotulo in pares]


@pytest.mark.parametrize('rotulo, esperado', [
    ('Mandatory Abstract submission', 'abstract'),
    ('Artifact registration deadline', 'abstract'),
    ('Full Paper', 'deadline'),
    ('Position papers due', 'deadline'),
    ('Initial notification', 'notification'),
    ('Camera-ready copy of abstract due', None),
    ('(Optional) Abstract registration', None),
    ('Author registration deadline', None),
    ('Major Revision Submission', None),
    ('Full Paper Submission to EMSE', None),
])
def test_tipo(rotulo, esperado):
    assert tipo(rotulo) == esperado


def test_prorrogacao_atualiza_tudo():
    r = {'deadline': '2027-01-13', 'abstract': '2027-01-06', 'notification': '2027-02-19'}
    linhas = tabela(('2027-01-13', 'Abstract Submission'), ('2027-01-20', 'Paper Submission'), ('2027-02-26', 'Notification'))
    assert propor(r, linhas, INI) == (
        {'deadline': '2027-01-20', 'abstract': '2027-01-13', 'notification': '2027-02-26'}, [])


def test_prorrogado_depois_de_vencer():
    mudancas, _ = propor({'deadline': '2026-12-18'}, tabela(('2027-01-05', 'Paper Deadline')), INI)
    assert mudancas == {'deadline': '2027-01-05'}


def test_ambiguo_vira_aviso():
    linhas = tabela(('2027-01-20', 'Submission (Round 1)'), ('2027-06-20', 'Submission (Round 2)'))
    mudancas, avisos = propor({'deadline': '2027-01-13'}, linhas, INI)
    assert not mudancas and avisos


def test_mudanca_grande_vira_aviso():
    mudancas, avisos = propor({'deadline': '2027-01-13'}, tabela(('2027-09-15', 'Paper Submission')), INI)
    assert not mudancas and avisos


def test_cada_rodada_recebe_a_sua_notificacao():
    linhas = tabela(('2027-01-26', 'Artifact Submission (Round 1)'), ('2027-03-09', 'Notification (Round 1)'),
                    ('2027-08-03', 'Artifact Submission (Round 2)'), ('2027-09-15', 'Notification (Round 2)'))
    assert propor({'deadline': '2027-01-26'}, linhas, INI)[0] == {'notification': '2027-03-09'}
    assert propor({'deadline': '2027-08-03'}, linhas, INI)[0] == {'notification': '2027-09-15'}


def test_trilha_a_definir():
    linhas = tabela(('2027-05-31', 'Poster Submission'), ('2027-06-21', 'Notification'))
    assert propor({'deadline': None}, linhas, INI)[0] == {'deadline': '2027-05-31', 'notification': '2027-06-21'}


def test_trilha_principal_pelas_datas_salvas():
    e = {'deadline': '2027-03-10', 'abstract': '2027-03-04', 'tracks': [{'url': 'https://x/demo'}]}
    principal = tabela(('2027-03-04', 'Abstract submission'), ('2027-03-17', 'Paper submission'))
    demo = tabela(('2027-03-10', 'Paper submission'), url='https://x/demo')
    assert linhas_principais(e, principal + demo) == principal


def test_aplicar_mantem_a_ordem_dos_campos():
    r = {'track': 'Demos', 'deadline': '2027-01-20', 'url': 'u'}
    aplicar(r, 'notification', '2027-02-26')
    aplicar(r, 'abstract', '2027-01-13')
    assert list(r) == ['track', 'deadline', 'abstract', 'notification', 'url']


def test_atualizar_grava_so_o_que_e_seguro(tmp_path, monkeypatch, capsys):
    dados = tmp_path / 'confs.json'
    dados.write_text(json.dumps({'updated': 'x', 'events': [{'acronym': 'A', 'year': 2027, 'deadline': '2027-01-13'}]}))
    monkeypatch.setattr(cli, 'verificar', lambda e, *_: [
        Achado('REVISAR', 'segura', (e, 'deadline', '2027-01-20')), Achado('REVISAR', 'duvidosa')])
    assert cli.main(['--dados', str(dados)]) == 1
    assert json.loads(dados.read_text())['events'][0]['deadline'] == '2027-01-13'
    assert cli.main(['--dados', str(dados), '--atualizar']) == 1
    assert json.loads(dados.read_text())['events'][0]['deadline'] == '2027-01-20'
    assert 'GRAVADO' in capsys.readouterr().out
