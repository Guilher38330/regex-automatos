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
