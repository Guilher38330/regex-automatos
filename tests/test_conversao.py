import pytest

from apoio import REGEXES_EQUIVALENCIA, cadeias_para_testar
from simulador_afnd.conversao import ErroConversao, afnd_para_afd, e_deterministico
from simulador_afnd.exemplos import EXEMPLOS
from simulador_afnd.nucleo import aceita
from simulador_afnd.regex import analisar
from simulador_afnd.thompson import regex_para_afnd


def afnd_de(regex):
    arvore, alfabeto = analisar(regex)
    return regex_para_afnd(arvore, alfabeto)[0]


def casos():
    for regex in REGEXES_EQUIVALENCIA:
        yield regex, afnd_de(regex), []
    for item in EXEMPLOS:
        yield item["nome"], item["construtor"](), item["aceitas"] + item["rejeitadas"]


@pytest.mark.parametrize("nome, afnd, extras", list(casos()), ids=lambda x: str(x)[:20])
def test_afd_e_deterministico_e_equivalente(nome, afnd, extras):
    afd, passos, legenda = afnd_para_afd(afnd)
    assert e_deterministico(afd)
    for s in cadeias_para_testar(sorted(afnd.alfabeto), extras):
        assert aceita(afd, s) == aceita(afnd, s), (nome, s)


def test_legenda():
    afnd = afnd_de("a(b|c)*")
    afd, passos, legenda = afnd_para_afd(afnd)
    assert legenda["D0"] == frozenset(afnd.fecho_epsilon({afnd.estado_inicial}))
    assert set(legenda) == afd.estados
    assert passos[0].linhas[0].startswith("fecho-ε(q")


def test_exemplo_binarios():
    # conferido à mão: {q0}, {q0,q4}, {q0,q1}, {q0,q4,q5}, {q0,q2,q4},
    # {q0,q1,q3}, {q0,q2,q3,q4}, {q0,q3,q4,q5}
    afd, _, legenda = afnd_para_afd(EXEMPLOS[2]["construtor"]())
    assert len(afd.estados) == 8
    assert legenda["D1"] == frozenset({"q0", "q4"})


def test_ja_deterministico_avisa():
    afd, _, _ = afnd_para_afd(afnd_de("ab"))
    _, passos, _ = afnd_para_afd(afd)
    assert "já é determinístico" in " ".join(passos[0].linhas)


def test_limite():
    with pytest.raises(ErroConversao):
        afnd_para_afd(afnd_de("(a|b)*a(a|b){10}"))
