from simulador_afnd.exemplos import EXEMPLOS
from simulador_afnd.nucleo import aceita
from simulador_afnd.passos import formatar_legenda


def test_aceita_exemplos():
    for item in EXEMPLOS:
        automato = item["construtor"]()
        for entrada in item["aceitas"]:
            assert aceita(automato, entrada), (item["nome"], entrada)
        for entrada in item["rejeitadas"]:
            assert not aceita(automato, entrada), (item["nome"], entrada)


def test_formatar_legenda_ordem_numerica():
    legenda = {"D10": frozenset({"q1"}), "D2": frozenset({"q3", "q0"})}
    assert formatar_legenda(legenda) == ["D2 = {q0, q3}", "D10 = {q1}"]


# ---------------------------------------------------------------------------
# Task 4: simulador com AFND-ε de Thompson
# ---------------------------------------------------------------------------

import time  # noqa: E402

from simulador_afnd.nucleo import LIMITE_RAMOS, Simulador  # noqa: E402
from simulador_afnd.regex import analisar  # noqa: E402
from simulador_afnd.thompson import regex_para_afnd  # noqa: E402


def test_simulador_nao_explode():
    arvore, alfabeto = analisar("(a*)*b")
    afnd, _ = regex_para_afnd(arvore, alfabeto)
    inicio = time.perf_counter()
    sim = Simulador(afnd, "a" * 14 + "b")
    assert len(sim.ramos_ativos) <= LIMITE_RAMOS
    while not sim.terminou():
        sim.passo()
        assert len(sim.ramos_ativos) <= LIMITE_RAMOS
    assert sim.aceitou()
    assert time.perf_counter() - inicio < 2


ANTES = {
    (0, '0'): (3, 1),
    (0, '42'): (3, 3),
    (0, '-3.14'): (3, 5),
    (0, '+0.5'): (3, 3),
    (0, '1e10'): (2, 5),
    (0, '2.5E-3'): (2, 6),
    (0, '-1.0e+2'): (2, 6),
    (0, ''): (2, 0),
    (0, '+'): (1, 1),
    (0, '.'): (0, 2),
    (0, '1.'): (1, 3),
    (0, '.5'): (0, 2),
    (0, '1.2.3'): (0, 6),
    (0, '1e'): (2, 3),
    (0, '1e+'): (1, 4),
    (0, '--2'): (0, 2),
    (1, 'if'): (1, 6),
    (1, 'else'): (1, 6),
    (1, 'for'): (1, 6),
    (1, 'while'): (1, 6),
    (1, 'def'): (1, 6),
    (1, 'return'): (1, 6),
    (1, ''): (7, 0),
    (1, 'i'): (1, 6),
    (1, 'iff'): (0, 7),
    (1, 'elif'): (0, 7),
    (1, 'fora'): (0, 7),
    (1, 'ret'): (1, 6),
    (1, 'print'): (0, 7),
    (1, 'class'): (0, 7),
    (2, '101'): (3, 1),
    (2, '00'): (3, 0),
    (2, '01010'): (4, 2),
    (2, '1100'): (3, 2),
    (2, '10100'): (4, 2),
    (2, '00101'): (3, 3),
    (2, ''): (1, 0),
    (2, '0'): (2, 0),
    (2, '1'): (2, 0),
    (2, '001'): (2, 2),
    (2, '1001'): (2, 3),
    (2, '0110'): (3, 2),
    (2, '111'): (2, 2),
    (3, 'ABC1D23'): (1, 3),
    (3, 'BRA2E19'): (1, 3),
    (3, 'ABC1234'): (1, 3),
    (3, 'ABC-1234'): (1, 3),
    (3, 'XYZ-0000'): (1, 3),
    (3, ''): (1, 0),
    (3, 'ABC-1D23'): (0, 4),
    (3, 'AB1234'): (0, 1),
    (3, 'ABCD123'): (0, 4),
    (3, 'ABC123'): (1, 3),
    (3, 'ABC12345'): (0, 4),
    (3, 'ABC--1234'): (0, 4),
    (3, '123ABCD'): (0, 1),
}


def test_simulador_exemplos_inalterados():
    # números de ramos (ativos, mortos) gravados antes da mudança no Simulador
    for (indice, entrada), esperado in ANTES.items():
        sim = Simulador(EXEMPLOS[indice]["construtor"](), entrada)
        sim.executar_tudo()
        assert (len(sim.ramos_ativos), len(sim.ramos_mortos)) == esperado, (indice, entrada)
