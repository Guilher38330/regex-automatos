import pytest

from simulador_afnd.regex import (
    Concat,
    ErroRegex,
    Estrela,
    Mais,
    Opcional,
    Simbolo,
    Uniao,
    Vazio,
    analisar,
    arvore_para_posfixa,
)


def test_precedencia():
    esperado = Uniao(Concat(Simbolo("a"), Simbolo("b")), Estrela(Simbolo("c")))
    assert analisar("ab|c*")[0] == esperado


def test_posfixos():
    assert analisar("a+b?")[0] == Concat(Mais(Simbolo("a")), Opcional(Simbolo("b")))


def test_vazio():
    assert analisar("")[0] == Vazio()
    assert analisar("a()")[0] == Concat(Simbolo("a"), Vazio())


def test_alfabeto_sem_ponto():
    assert analisar("b(a|c)*")[1] == ["a", "b", "c"]


def test_posfixa():
    assert arvore_para_posfixa(analisar("a(b|c)*")[0]) == "a b c | * ·"


def test_estrela_da_estrela_e_valida():
    assert analisar("a**")[0] == Estrela(Estrela(Simbolo("a")))


@pytest.mark.parametrize(
    "regex, posicao",
    [
        ("a(b|c", 1),
        ("a)b", 1),
        ("*a", 0),
        ("a|*", 2),
        ("aε", 1),
    ],
)
def test_erros(regex, posicao):
    with pytest.raises(ErroRegex) as erro:
        analisar(regex)
    assert erro.value.posicao == posicao


def test_apontar():
    texto = ErroRegex("parêntese não fechado", 1).apontar("a(b")
    assert texto.endswith("\n ^ parêntese não fechado")
