import itertools
import re

import pytest

from apoio import CASOS_EXEMPLOS, REGEXES_EQUIVALENCIA, cadeias_para_testar
from simulador_afnd.exemplos import EXEMPLOS
from simulador_afnd.nucleo import aceita
from simulador_afnd.regex import analisar
from simulador_afnd.thompson import regex_para_afnd


def afnd_de(regex, alfabeto=None):
    arvore, alfabeto_final = analisar(regex, alfabeto)
    return regex_para_afnd(arvore, alfabeto_final)


def extras_do_exemplo(regex):
    if regex not in CASOS_EXEMPLOS:
        return []
    item = EXEMPLOS[CASOS_EXEMPLOS[regex]]
    return item["aceitas"] + item["rejeitadas"]


def test_thompson_contagem():
    afnd, passos = afnd_de("a(b|c)*")
    assert len(afnd.estados) == 10
    # um passo por nó da árvore (6) + o resumo final
    assert len(passos) == 7
    assert passos[-1].titulo == "Resultado"
    assert len(afnd.estados_finais) == 1


@pytest.mark.parametrize("regex", REGEXES_EQUIVALENCIA)
def test_equivalencia_re(regex):
    afnd, _ = afnd_de(regex)
    alfabeto = sorted(afnd.alfabeto)
    for s in cadeias_para_testar(alfabeto, extras_do_exemplo(regex)):
        assert aceita(afnd, s) == bool(re.fullmatch(regex, s)), (regex, s)


def test_vitrine_placas_igual_ao_automato_feito_a_mao():
    regex = "[A-Z]{3}(-?[0-9]{4}|[0-9][A-Z][0-9]{2})"
    afnd, _ = afnd_de(regex)
    exemplo = EXEMPLOS[3]
    for s in exemplo["aceitas"]:
        assert aceita(afnd, s), s
    for s in exemplo["rejeitadas"]:
        assert not aceita(afnd, s), s


@pytest.mark.parametrize(
    "regex, alfabeto",
    [
        ("[+-]", None),
        ("[.]", None),
        (r"\.", None),
        ("[-a]", None),
        ("[a-]", None),
        ("a]", None),
        ("[]a]", None),
        ("[^]a]", ["a", "b", "]"]),
    ],
)
def test_literais_como_python(regex, alfabeto):
    afnd, _ = afnd_de(regex, alfabeto)
    simbolos = sorted(afnd.alfabeto)
    for n in range(0, 3):
        for t in itertools.product(simbolos, repeat=n):
            s = "".join(t)
            assert aceita(afnd, s) == bool(re.fullmatch(regex, s)), (regex, s)
