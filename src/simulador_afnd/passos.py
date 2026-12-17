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
