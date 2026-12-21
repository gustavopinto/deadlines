"""Valida data/confs.json contra as regras descritas no README."""

import json
from datetime import date

import pytest

from deadlines.cli import DADOS

EVENTOS = json.loads(DADOS.read_text(encoding='utf-8'))['events']


@pytest.mark.parametrize('e', EVENTOS, ids=lambda e: f"{e['acronym']}-{e['year']}")
def test_evento(e):
    assert e['area'] in {'SE', 'PL', 'Edu', 'CGI'} and e['group'] in {'intl', 'br'}
    assert e['name'] and e['url'].startswith('http') and 'deadline' in e
    for r in [e, *e.get('cycles', []), *e.get('tracks', [])]:
        for campo in ('abstract', 'deadline', 'notification', 'previous_deadline', 'start', 'end'):
            if r.get(campo):
                date.fromisoformat(r[campo])
        if r.get('abstract') and r.get('deadline'):
            assert r['abstract'] <= r['deadline']


def test_um_registro_por_edicao():
    chaves = [(e['acronym'], e['year']) for e in EVENTOS]
    assert len(chaves) == len(set(chaves))
