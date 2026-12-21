import pytest

from deadlines.datas import datas, texto


@pytest.mark.parametrize('trecho', [
    '2027-05-11', '11/05/2027', 'May 11, 2027', 'May 11th, 2027', '11 May 2027', '11 de maio de 2027', "May 11 '27 (AoE)",
])
def test_formatos(trecho):
    assert '2027-05-11' in [d for d, _ in datas(f'Prazo: {trecho}.', '2027')]


def test_data_sem_ano_so_conta_com_ano_informado():
    assert datas('Submission Jan 11') == ()
    assert [d for d, _ in datas('Submission Jan 11', '2027')] == ['2027-01-11']


def test_data_impossivel_e_ignorada():
    assert datas('31/02/2027') == ()


def test_texto_ignora_data_riscada_e_script():
    pagina = '<p><del>May 4, 2027</del> May 11, 2027</p><script>"May 1, 2027"</script>'
    assert texto(pagina).strip() == 'May 11, 2027'
