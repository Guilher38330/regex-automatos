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


# ---------------------------------------------------------------------------
# Task 2: classes, escape, ponto e alfabeto
# ---------------------------------------------------------------------------

from simulador_afnd.regex import Conjunto, precisa_alfabeto  # noqa: E402


def test_classe():
    assert analisar("[a-c_]")[0] == Conjunto(frozenset("abc_"))


def test_escape():
    assert analisar(r"a\*")[0] == Concat(Simbolo("a"), Simbolo("*"))


def test_ponto_alfabeto_informado():
    arvore, alfabeto = analisar("a.c", ["0", "1"])
    assert alfabeto == ["0", "1", "a", "c"]
    assert arvore == Concat(Concat(Simbolo("a"), Conjunto(frozenset("01ac"))), Simbolo("c"))


def test_ponto_alfabeto_padrao():
    assert len(analisar(".")[1]) == 62


def test_classe_negada():
    assert analisar("[^a]", ["a", "b", "c"])[0] == Conjunto(frozenset("bc"))


@pytest.mark.parametrize(
    "regex, esperado",
    [("a.b", True), ("[^x]", True), (r"a\.b", False), ("[.]", False), ("abc", False)],
)
def test_precisa_alfabeto(regex, esperado):
    assert precisa_alfabeto(regex) is esperado


@pytest.mark.parametrize(
    "regex, alfabeto, posicao",
    [
        ("[]", None, 0),
        ("[z-a]", None, 1),
        ("a\\", None, 1),
        ("[abc", None, 0),
        ("[^ab]", ["a", "b"], 0),
    ],
)
def test_erros_classes(regex, alfabeto, posicao):
    with pytest.raises(ErroRegex) as erro:
        analisar(regex, alfabeto)
    assert erro.value.posicao == posicao


@pytest.mark.parametrize(
    "regex, alfabeto, esperado",
    [
        ("[+-]", None, Conjunto(frozenset("+-"))),
        ("[.]", None, Conjunto(frozenset("."))),
        (r"\.", None, Simbolo(".")),
        ("[-a]", None, Conjunto(frozenset("-a"))),
        ("[a-]", None, Conjunto(frozenset("a-"))),
        ("a]", None, Concat(Simbolo("a"), Simbolo("]"))),
        ("[]a]", None, Conjunto(frozenset("]a"))),
        ("[^]a]", ["a", "b", "]"], Conjunto(frozenset("b"))),
    ],
)
def test_literais_arvore(regex, alfabeto, esperado):
    # a comparação com o re.fullmatch fica em test_thompson.py (Task 3)
    assert analisar(regex, alfabeto)[0] == esperado


# ---------------------------------------------------------------------------
# Task 3: repetição {n,m}
# ---------------------------------------------------------------------------

def test_repeticao_arvore():
    assert analisar("a{2,4}")[0] == analisar("aa(a(a)?)?")[0]


def test_repeticao_exata_e_aberta():
    assert analisar("a{3}")[0] == analisar("aaa")[0]
    assert analisar("a{2,}")[0] == analisar("aaa*")[0]
    assert analisar("(ab){0}")[0] == Vazio()
    assert analisar("a{0,0}")[0] == Vazio()


@pytest.mark.parametrize(
    "regex, posicao",
    [
        ("a{4,2}", 1),
        ("a{}", 1),
        ("a{a}", 1),
        ("a{,3}", 1),
        ("a{101}", 1),
        ("a{2", 1),
        ("{2}", 0),
    ],
)
def test_repeticao_erros(regex, posicao):
    with pytest.raises(ErroRegex) as erro:
        analisar(regex)
    assert erro.value.posicao == posicao
