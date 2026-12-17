import pytest

from apoio import REGEXES_EQUIVALENCIA, cadeias_para_testar
from simulador_afnd.conversao import afnd_para_afd
from simulador_afnd.exemplos import EXEMPLOS
from simulador_afnd.minimizacao import minimizar_afd
from simulador_afnd.nucleo import Automato, aceita
from simulador_afnd.regex import analisar
from simulador_afnd.thompson import regex_para_afnd


def afd_de(regex):
    arvore, alfabeto = analisar(regex)
    return afnd_para_afd(regex_para_afnd(arvore, alfabeto)[0])[0]


@pytest.mark.parametrize("regex, tamanho", [("(a|b)*abb", 4), ("a(b|c)*", 2), ("a*", 1)])
def test_tamanhos_conhecidos(regex, tamanho):
    minimo, _, _ = minimizar_afd(afd_de(regex))
    assert len(minimo.estados) == tamanho


@pytest.mark.parametrize("regex", REGEXES_EQUIVALENCIA)
def test_idempotente(regex):
    minimo, _, _ = minimizar_afd(afd_de(regex))
    de_novo, _, _ = minimizar_afd(minimo)
    assert len(de_novo.estados) == len(minimo.estados)


def casos():
    for regex in REGEXES_EQUIVALENCIA:
        yield regex, afd_de(regex), []
    for item in EXEMPLOS:
        afd = afnd_para_afd(item["construtor"]())[0]
        yield item["nome"], afd, item["aceitas"] + item["rejeitadas"]


@pytest.mark.parametrize("nome, afd, extras", list(casos()), ids=lambda x: str(x)[:20])
def test_equivalente(nome, afd, extras):
    minimo, _, legenda = minimizar_afd(afd)
    assert set(legenda) == minimo.estados
    for s in cadeias_para_testar(sorted(afd.alfabeto), extras):
        assert aceita(minimo, s) == aceita(afd, s), (nome, s)


def test_rejeita_nao_deterministico():
    arvore, alfabeto = analisar("a|b")
    afnd, _ = regex_para_afnd(arvore, alfabeto)
    with pytest.raises(ValueError):
        minimizar_afd(afnd)


def test_linguagem_vazia():
    afd = Automato(["a"], ["p", "r"], "p", [])
    afd.adicionar_transicao("p", "a", "r")
    minimo, _, _ = minimizar_afd(afd)
    assert minimo.estados == {"M0"}
    assert minimo.estados_finais == set()
    assert minimo.transicoes == {}


def test_afd_parcial_com_inalcancavel():
    afd = Automato(["a", "b"], ["s0", "s1", "s2", "x"], "s0", ["s2", "x"])
    afd.adicionar_transicao("s0", "a", "s1")
    afd.adicionar_transicao("s1", "b", "s2")
    afd.adicionar_transicao("x", "a", "x")
    minimo, passos, _ = minimizar_afd(afd)
    assert len(minimo.estados) == 3
    for s in cadeias_para_testar(["a", "b"]):
        assert aceita(minimo, s) == (s == "ab"), s
    assert "x" in " ".join(passos[0].linhas)
