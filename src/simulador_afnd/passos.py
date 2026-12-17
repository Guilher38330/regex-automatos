# Estrutura comum dos passos que os algoritmos devolvem para mostrar no terminal

from dataclasses import dataclass, field


@dataclass
class Passo:
    titulo: str
    linhas: list = field(default_factory=list)


# ordena nomes como D2 antes de D10 (ordem "natural")
def _chave_natural(nome):
    prefixo = nome.rstrip("0123456789")
    numero = nome[len(prefixo):]
    return (prefixo, int(numero) if numero else -1, nome)


# transforma {"D1": {"q1", "q2"}} em ["D1 = {q1, q2}"]
def formatar_legenda(legenda):
    linhas = []
    for nome in sorted(legenda, key=_chave_natural):
        membros = ", ".join(sorted(legenda[nome], key=_chave_natural))
        linhas.append(f"{nome} = {{{membros}}}")
    return linhas


# agrupa símbolos consecutivos em faixas: a, b, c, d -> a-d
def compactar(simbolos):
    ordenados = sorted(simbolos)
    grupos = []
    i = 0
    while i < len(ordenados):
        j = i
        while j + 1 < len(ordenados) and ord(ordenados[j + 1]) == ord(ordenados[j]) + 1:
            j += 1
        if j - i >= 2:
            grupos.append(f"{ordenados[i]}-{ordenados[j]}")
        else:
            grupos.extend(ordenados[i:j + 1])
        i = j + 1
    return "".join(grupos)


# rótulo de uma aresta nos passos: a  |  '-'  |  [A-Z0-9]
def rotulo_simbolos(simbolos):
    simbolos = sorted(simbolos)
    if len(simbolos) == 1:
        s = simbolos[0]
        if s.isascii() and s.isalnum():
            return s
        return f"'{s}'"
    return "[" + compactar(simbolos) + "]"


# agrupa os símbolos que levam ao mesmo destino, mantendo a ordem do primeiro símbolo
# ex.: {'a': X, 'b': X, 'c': Y} -> [(['a', 'b'], X), (['c'], Y)]
def agrupar_por_destino(destino_por_simbolo):
    grupos = {}
    for simbolo in sorted(destino_por_simbolo):
        grupos.setdefault(destino_por_simbolo[simbolo], []).append(simbolo)
    return [(simbolos, destino) for destino, simbolos in grupos.items()]
