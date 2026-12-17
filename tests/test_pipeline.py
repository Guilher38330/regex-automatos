import os
import subprocess
import sys

import pytest

from simulador_afnd.conversao import ErroConversao
from simulador_afnd.nucleo import EPSILON, aceita
from simulador_afnd.persistencia import carregar_json, salvar_json
from simulador_afnd.pipeline import descricao_com_legenda, executar_pipeline

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_pipeline_completo():
    r = executar_pipeline("a(b|c)*")
    assert len(r.minimo.estados) == 2
    for automato in (r.afnd, r.afd, r.minimo):
        assert aceita(automato, "abcb")
        assert not aceita(automato, "ba")


def test_pipeline_ate_afd():
    r = executar_pipeline("a(b|c)*", ate="afd")
    assert r.afd is not None
    assert r.minimo is None


def test_pipeline_limite():
    with pytest.raises(ErroConversao):
        executar_pipeline("(a|b)*a(a|b){10}")


def test_espaco_ida_e_volta_json(tmp_path):
    r = executar_pipeline("a b")
    caminho = str(tmp_path / "espaco.json")
    salvar_json(r.minimo, caminho, "espaço", "")
    recarregado, _, _ = carregar_json(caminho)
    assert EPSILON not in recarregado.alfabeto
    assert aceita(recarregado, "a b")
    assert not aceita(recarregado, "ab")


def test_descricao_com_legenda():
    assert descricao_com_legenda("", {"M0": frozenset({"D0"})}) == "Legenda: M0 = {D0}"
    assert descricao_com_legenda("x", {"M0": frozenset({"D0"})}) == "x\nLegenda: M0 = {D0}"


def rodar(*args):
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    return subprocess.run(
        [sys.executable, "main.py", *args],
        cwd=RAIZ, capture_output=True, text=True, encoding="utf-8", env=env,
    )


def test_cli_regex():
    resultado = rodar("--regex", "a(b|c)*")
    assert resultado.returncode == 0, resultado.stderr
    for trecho in ("Pós-fixa", "D0", "M0"):
        assert trecho in resultado.stdout


def test_cli_regex_erro():
    resultado = rodar("--regex", "a(b")
    assert resultado.returncode != 0
    assert "^" in resultado.stdout + resultado.stderr
