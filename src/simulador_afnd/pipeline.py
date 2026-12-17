# Encadeia tudo: regex -> AFND-ε -> AFD -> AFD mínimo

from dataclasses import dataclass, field

from .conversao import afnd_para_afd
from .minimizacao import minimizar_afd
from .passos import formatar_legenda
from .regex import analisar
from .thompson import regex_para_afnd


@dataclass
class ResultadoPipeline:
    regex: str
    arvore: object
    alfabeto: list
    afnd: object
    passos_thompson: list
    afd: object = None
    passos_afd: list = field(default_factory=list)
    legenda_afd: dict = field(default_factory=dict)
    minimo: object = None
    passos_minimo: list = field(default_factory=list)
    legenda_minimo: dict = field(default_factory=dict)


# ate pode ser "afnd", "afd" ou "minimo"
# ErroRegex e ErroConversao passam direto para quem chamou
def executar_pipeline(regex, alfabeto=None, ate="minimo"):
    arvore, alfabeto_final = analisar(regex, alfabeto)
    afnd, passos = regex_para_afnd(arvore, alfabeto_final)
    resultado = ResultadoPipeline(regex, arvore, alfabeto_final, afnd, passos)
    if ate == "afnd":
        return resultado

    resultado.afd, resultado.passos_afd, resultado.legenda_afd = afnd_para_afd(afnd)
    if ate == "afd":
        return resultado

    resultado.minimo, resultado.passos_minimo, resultado.legenda_minimo = minimizar_afd(resultado.afd)
    return resultado


# a legenda vai no campo descricao do JSON, assim o formato não muda
def descricao_com_legenda(descricao, legenda):
    texto = "Legenda: " + "; ".join(formatar_legenda(legenda))
    if descricao:
        return descricao + "\n" + texto
    return texto
