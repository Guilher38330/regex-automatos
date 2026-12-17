# Conversão de AFND / AFND-ε para AFD (construção de subconjuntos)
#
# Cada estado do AFD representa um conjunto de estados do AFND. Começo pelo
# fecho-ε do estado inicial e, para cada símbolo, calculo para onde o conjunto
# vai (e o fecho-ε disso). Só crio os conjuntos que realmente aparecem.

from collections import deque

from .nucleo import EPSILON, Automato
from .passos import Passo, agrupar_por_destino, formatar_legenda, rotulo_simbolos

LIMITE_ESTADOS_AFD = 500


class ErroConversao(Exception):
    pass


# determinístico = sem ε e no máximo um destino por (estado, símbolo)
def e_deterministico(automato):
    for (origem, simbolo), destinos in automato.transicoes.items():
        if simbolo == EPSILON and len(destinos) > 0:
            return False
        if len(destinos) > 1:
            return False
    return True


def _texto_conjunto(conjunto):
    return "{" + ", ".join(sorted(conjunto)) + "}"


# devolve (AFD, passos, legenda) — a legenda diz qual conjunto cada Di representa
def afnd_para_afd(automato, limite=LIMITE_ESTADOS_AFD):
    passos = []
    alfabeto = sorted(automato.alfabeto)

    inicial = frozenset(automato.fecho_epsilon({automato.estado_inicial}))
    nomes = {inicial: "D0"}
    fila = deque([inicial])
    transicoes = []  # (Di, símbolo, Dj)

    linhas = [f"fecho-ε({automato.estado_inicial}) = {_texto_conjunto(inicial)} → D0"]
    if e_deterministico(automato):
        linhas.append("o autômato já é determinístico; a conversão só renomeia os estados")
    passos.append(Passo("Estado inicial", linhas))

    while len(fila) > 0:
        atual = fila.popleft()
        nome_atual = nomes[atual]
        linhas = []

        destino_por_simbolo = {}
        novos = set()
        for simbolo in alfabeto:
            alcancados = set()
            for estado in atual:
                alcancados |= automato.destinos(estado, simbolo)
            destino = frozenset(automato.fecho_epsilon(alcancados))
            destino_por_simbolo[simbolo] = destino
            if len(destino) == 0:
                continue
            if destino not in nomes:
                if len(nomes) >= limite:
                    raise ErroConversao(
                        f"O AFD passou de {limite} estados; a conversão foi interrompida."
                    )
                nomes[destino] = f"D{len(nomes)}"
                fila.append(destino)
                novos.add(destino)
            transicoes.append((nome_atual, simbolo, nomes[destino]))

        # símbolos que vão para o mesmo lugar ficam numa linha só (ex.: [A-Z])
        for simbolos, destino in agrupar_por_destino(destino_por_simbolo):
            rotulo = rotulo_simbolos(simbolos)
            if len(destino) == 0:
                linhas.append(f"{nome_atual} --{rotulo}--> ∅ (sem transição)")
            elif destino in novos:
                linhas.append(f"{nome_atual} --{rotulo}--> {_texto_conjunto(destino)} → {nomes[destino]} (novo)")
            else:
                linhas.append(f"{nome_atual} --{rotulo}--> {_texto_conjunto(destino)} (já existe: {nomes[destino]})")

        passos.append(Passo(f"Processando {nome_atual} = {_texto_conjunto(atual)}", linhas))

    finais = [nome for conjunto, nome in nomes.items() if conjunto & automato.estados_finais]
    afd = Automato(alfabeto, list(nomes.values()), "D0", finais)
    for origem, simbolo, destino in transicoes:
        afd.adicionar_transicao(origem, simbolo, destino)

    legenda = {nome: conjunto for conjunto, nome in nomes.items()}
    passos.append(Passo("Resultado", [
        f"AFD com {len(afd.estados)} estados; finais: {', '.join(sorted(finais, key=lambda n: int(n[1:]))) or 'nenhum'}",
        "Legenda:",
    ] + ["  " + linha for linha in formatar_legenda(legenda)]))
    return afd, passos, legenda
