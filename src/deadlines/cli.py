"""Linha de comando do verificador."""

import argparse
import json
import logging
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .propostas import aplicar
from .verificador import Achado, verificar

DADOS = Path(__file__).resolve().parents[2] / 'data' / 'confs.json'
AOE = timezone(timedelta(hours=-12))
TITULOS = {
    'REVISAR': 'REVISAR (data salva difere do site)',
    'NOVO': 'NOVO (prazo no site que não está no JSON)',
    'MANUAL': 'CONFERIR À MÃO (site não pôde ser lido)',
    'OK': 'OK',
}


def argumentos(argv=None):
    ap = argparse.ArgumentParser(
        prog='deadlines-verificar',
        description='Compara data/confs.json com os sites oficiais. Só altera o arquivo com --atualizar.',
        epilog='Sai com 0 se está tudo certo, 1 se há algo a revisar e 2 se houve erro de uso.')
    ap.add_argument('siglas', nargs='*', help='só estes eventos (todos os prazos futuros), ex.: ICSE SBES')
    ap.add_argument('--dias', type=int, default=60, help='janela de prazos, em dias (padrão: 60)')
    ap.add_argument('--todos', action='store_true', help='todos os prazos futuros e os eventos "a definir"')
    ap.add_argument('--atualizar', action='store_true',
                    help='grava no JSON as mudanças seguras (researchr) de todos os prazos futuros')
    ap.add_argument('--dados', type=Path, default=DADOS, help='outro arquivo no formato de confs.json')
    ap.add_argument('-v', '--verbose', action='store_true', help='mostra as páginas abertas no Chrome e o tempo')
    a = ap.parse_args(argv)
    try:
        a.conteudo = json.loads(a.dados.read_text(encoding='utf-8'))
        a.eventos = a.conteudo['events']
    except (OSError, ValueError, KeyError) as erro:
        ap.error(f'não consegui ler {a.dados}: {erro!r}')
    if a.siglas:
        siglas = {s.lower() for s in a.siglas}
        faltam = siglas - {e['acronym'].lower() for e in a.eventos}
        if faltam:
            ap.error('sigla não encontrada: ' + ', '.join(sorted(faltam)))
        a.eventos = [e for e in a.eventos if e['acronym'].lower() in siglas]
    return a


def gravar(a, achados):
    """Aplica as mudanças seguras e devolve os achados que ainda pedem revisão."""
    mudancas = [x for x in achados if x.mudanca]
    if not mudancas:
        print('\nNada a gravar.')
        return achados
    for x in mudancas:
        aplicar(*x.mudanca)
    a.conteudo['updated'] = datetime.now().date().isoformat()
    temporario = a.dados.with_suffix('.tmp')
    temporario.write_text(json.dumps(a.conteudo, ensure_ascii=False, indent=1), encoding='utf-8')
    temporario.replace(a.dados)
    print(f'\n== GRAVADO em {a.dados.name} (revise com git diff): {len(mudancas)}')
    print('\n'.join('  ' + x.mensagem for x in mudancas))
    return [x for x in achados if not x.mudanca]


def main(argv=None):
    a = argumentos(argv)
    logging.basicConfig(level=logging.INFO if a.verbose else logging.WARNING, format='%(message)s')
    hoje = datetime.now(AOE).date()
    ini = hoje.isoformat()
    fim = '9999' if a.todos or a.siglas or a.atualizar else (hoje + timedelta(days=a.dias)).isoformat()

    def seguro(e):
        # Um site com defeito não pode derrubar a varredura inteira.
        try:
            return verificar(e, ini, fim)
        except Exception as erro:
            return [Achado('MANUAL', f"{e['acronym']} {e['year']}: erro ao verificar ({erro!r})")]
    with ThreadPoolExecutor(12) as pool:
        res = [r for rs in pool.map(seguro, a.eventos) for r in rs]
    if a.atualizar:
        res = gravar(a, res)
    for situacao, titulo in TITULOS.items():
        mensagens = [x.mensagem for x in res if x.situacao == situacao]
        if mensagens:
            print(f'\n== {titulo}: {len(mensagens)}')
            print('\n'.join('  ' + m for m in mensagens))
    return int(any(x.situacao != 'OK' for x in res))


if __name__ == '__main__':
    sys.exit(main())
