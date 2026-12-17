# Testes dos problemas encontrados na revisão final
import os
import subprocess
import sys
import time

import pytest

from simulador_afnd.conversao import afnd_para_afd
from simulador_afnd.minimizacao import minimizar_afd
from simulador_afnd.nucleo import Automato, Simulador, aceita
from simulador_afnd.pipeline import executar_pipeline
from simulador_afnd.regex import ErroAlfabeto, ErroRegex, analisar

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


# 1. alfabeto digitado errado não pode derrubar o programa nem colocar ε no alfabeto
@pytest.mark.parametrize("alfabeto", [["01"], ["ab", "c"], ["ε", "b"]])
def test_alfabeto_invalido(alfabeto):
    with pytest.raises(ErroAlfabeto):
        analisar("a.", alfabeto)


def test_cli_alfabeto_invalido_nao_quebra():
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    r = subprocess.run(
        [sys.executable, "main.py", "--regex", "x.", "--alfabeto", "ab, c"],
        cwd=RAIZ, capture_output=True, text=True, encoding="utf-8", env=env,
    )
    assert r.returncode == 1
    assert "Traceback" not in r.stderr
    assert "alfabeto" in r.stdout.lower()


# 2. passos legíveis mesmo com classes grandes
def test_passos_das_placas_legiveis():
    r = executar_pipeline("[A-Z]{3}(-?[0-9]{4}|[0-9][A-Z][0-9]{2})")
    linhas = [linha for p in r.passos_afd + r.passos_minimo for linha in p.linhas]
    assert len(linhas) < 300
    assert max(len(linha) for linha in linhas) <= 120


def test_simbolo_hifen_aparece_entre_aspas():
    r = executar_pipeline("-a")
    texto = "\n".join(linha for p in r.passos_afd for linha in p.linhas)
    assert "--'-'-->" in texto
    assert "----->" not in texto


# 3. simulador passo a passo não explode dentro de uma expansão ε
def test_simulador_diamantes_de_epsilon():
    r = executar_pipeline("(a?|b?){16}", ate="afnd")
    inicio = time.perf_counter()
    sim = Simulador(r.afnd, "ab")
    assert sim.executar_tudo()
    assert time.perf_counter() - inicio < 2


# 4. sintaxe do Python que não suportamos vira erro, não outro significado
@pytest.mark.parametrize(
    "regex, posicao",
    [(r"\d{3}", 0), (r"a\w", 1), ("^ab", 0), ("ab$", 2), ("a+?", 2), ("a*?", 2), ("a??", 2), (r"[\d]", 1)],
)
def test_sintaxe_nao_suportada(regex, posicao):
    with pytest.raises(ErroRegex) as erro:
        analisar(regex)
    assert erro.value.posicao == posicao


def test_ancoras_e_escapes_literais_continuam_validos():
    assert aceita(executar_pipeline(r"\^\$[$^]").minimo, "^$$")
    assert analisar("a**")[1] == ["a"]


# 5. estado do usuário chamado ∅ não pode ser confundido com o estado morto
def test_estado_chamado_vazio():
    afd = Automato(["a", "b"], ["s", "∅", "f"], "s", ["f"])
    afd.adicionar_transicao("s", "a", "∅")
    afd.adicionar_transicao("∅", "a", "f")
    minimo, _, _ = minimizar_afd(afd)
    assert aceita(afd, "aa")
    assert aceita(minimo, "aa")
    assert not aceita(minimo, "a")


# 6. entradas estranhas viram ErroRegex, não exceções que fecham o menu
def test_regex_enorme():
    with pytest.raises(ErroRegex):
        analisar("a" * 5000)


def test_repeticao_com_digito_unicode():
    with pytest.raises(ErroRegex):
        analisar("a{²}")
