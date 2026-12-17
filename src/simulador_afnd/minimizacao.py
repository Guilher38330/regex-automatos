# Minimização de AFD por refinamento de partições (algoritmo de Moore)
#
# Começo separando os estados em dois grupos: finais e não finais. A cada
# rodada, olho para onde cada estado vai com cada símbolo (em qual grupo cai).
# Estados do mesmo grupo que caem em grupos diferentes são separados.
# Quando nenhuma rodada separa mais nada, cada grupo vira um estado do AFD mínimo.

from collections import deque

from .conversao import e_deterministico
from .nucleo import Automato
from .passos import Passo, _chave_natural, agrupar_por_destino, formatar_legenda, rotulo_simbolos

MORTO_PADRAO = "∅"


def _ordenar(estados):
    return sorted(estados, key=_chave_natural)


def _texto(estados):
    return "{" + ", ".join(_ordenar(estados)) + "}"


def _alcancaveis(automato, alfabeto):
    vistos = {automato.estado_inicial}
    fila = deque([automato.estado_inicial])
    while len(fila) > 0:
        estado = fila.popleft()
        for simbolo in alfabeto:
            for destino in automato.destinos(estado, simbolo):
                if destino not in vistos:
                    vistos.add(destino)
                    fila.append(destino)
    return vistos


# devolve (AFD mínimo, passos, legenda) — a legenda diz quais estados cada Mi juntou
def minimizar_afd(automato):
    if not e_deterministico(automato):
        raise ValueError("O autômato não é determinístico; converta para AFD antes.")

    passos = []
    alfabeto = sorted(automato.alfabeto)

    # 1. tiro os estados que não dá para alcançar a partir do inicial
    estados = _alcancaveis(automato, alfabeto)
    removidos = automato.estados - estados
    if removidos:
        linhas = [f"removidos: {_texto(removidos)}"]
    else:
        linhas = ["nenhum estado inalcançável"]
    passos.append(Passo("Estados inalcançáveis", linhas))

    # 2. completo o AFD: transição que falta vai para o estado morto
    # (se já existir um estado com esse nome, uso outro para não misturar)
    morto = MORTO_PADRAO
    while morto in automato.estados:
        morto += "'"
    transicao = {}
    faltando = []
    for estado in _ordenar(estados):
        sem_transicao = []
        for simbolo in alfabeto:
            destinos = automato.destinos(estado, simbolo)
            if destinos:
                transicao[(estado, simbolo)] = next(iter(destinos))
            else:
                transicao[(estado, simbolo)] = morto
                sem_transicao.append(simbolo)
        if sem_transicao:
            faltando.append(f"{estado} --{rotulo_simbolos(sem_transicao)}--> {morto}")
    if faltando:
        estados = estados | {morto}
        for simbolo in alfabeto:
            transicao[(morto, simbolo)] = morto
        linhas = [f"criei o estado morto {morto} para as transições que faltavam:"] + ["  " + f for f in faltando]
    else:
        linhas = ["o AFD já é completo, não precisa de estado morto"]
    passos.append(Passo("Completando o AFD", linhas))

    # 3. partição inicial: finais x não finais
    finais = {e for e in estados if e in automato.estados_finais}
    grupos = [g for g in (finais, estados - finais) if g]
    passos.append(Passo("Partição inicial (finais × não finais)",
                        [f"G{i} = {_texto(g)}" for i, g in enumerate(grupos)]))

    # 4. rodadas de refinamento
    rodada = 0
    while True:
        rodada += 1
        grupo_de = {}
        for i, grupo in enumerate(grupos):
            for estado in grupo:
                grupo_de[estado] = i

        linhas = []
        novos_grupos = []
        divididos = []
        for i, grupo in enumerate(grupos):
            por_assinatura = {}
            for estado in _ordenar(grupo):
                assinatura = tuple(grupo_de[transicao[(estado, s)]] for s in alfabeto)
                por_assinatura.setdefault(assinatura, set()).add(estado)
                grupos_destino = agrupar_por_destino(dict(zip(alfabeto, assinatura)))
                destinos = " ".join(f"{rotulo_simbolos(sims)}→G{g}" for sims, g in grupos_destino)
                linhas.append(f"G{i} {estado}: {destinos}")
            partes = list(por_assinatura.values())
            if len(partes) > 1:
                divididos.append(f"G{i} = {_texto(grupo)} se dividiu em " + " e ".join(_texto(p) for p in partes))
            novos_grupos.extend(partes)

        if divididos:
            linhas += divididos
        else:
            linhas.append("nenhum grupo se dividiu: a partição está estável")
        passos.append(Passo(f"Rodada {rodada}", linhas))

        if not divididos:
            break
        grupos = novos_grupos

    # 5. nomeio os grupos M0, M1, ... em ordem de busca a partir do inicial
    grupo_de = {}
    for i, grupo in enumerate(grupos):
        for estado in grupo:
            grupo_de[estado] = i
    grupo_inicial = grupo_de[automato.estado_inicial]
    grupo_morto = grupo_de.get(morto)

    if grupo_morto == grupo_inicial:
        # o inicial é equivalente ao estado morto: a linguagem é vazia
        legenda = {"M0": frozenset(grupos[grupo_inicial] - {morto})}
        minimo = Automato(alfabeto, ["M0"], "M0", [])
        passos.append(Passo("Resultado", [
            "o estado inicial não alcança nenhum final: a linguagem é vazia",
            "AFD mínimo com 1 estado (M0), sem finais e sem transições",
        ]))
        return minimo, passos, legenda

    nomes = {grupo_inicial: "M0"}
    fila = deque([grupo_inicial])
    while len(fila) > 0:
        g = fila.popleft()
        representante = _ordenar(grupos[g])[0]
        for simbolo in alfabeto:
            destino = grupo_de[transicao[(representante, simbolo)]]
            if destino != grupo_morto and destino not in nomes:
                nomes[destino] = f"M{len(nomes)}"
                fila.append(destino)

    minimo = Automato(
        alfabeto,
        list(nomes.values()),
        "M0",
        [nomes[g] for g in nomes if grupos[g] & automato.estados_finais],
    )
    for g, nome in nomes.items():
        representante = _ordenar(grupos[g])[0]
        for simbolo in alfabeto:
            destino = grupo_de[transicao[(representante, simbolo)]]
            if destino in nomes:
                minimo.adicionar_transicao(nome, simbolo, nomes[destino])

    legenda = {nome: frozenset(grupos[g] - {morto}) for g, nome in nomes.items()}

    # 6. o grupo do estado morto não leva a nenhum final, então sai do resultado
    if grupo_morto is not None:
        passos.append(Passo("Removendo o estado morto", [
            f"o grupo {_texto(grupos[grupo_morto])} não alcança nenhum estado final; "
            "removi ele e as transições que iam para lá",
        ]))

    passos.append(Passo("Resultado", [
        f"AFD mínimo com {len(minimo.estados)} estados (antes: {len(automato.estados)})",
        "Legenda:",
    ] + ["  " + linha for linha in formatar_legenda(legenda)]))
    return minimo, passos, legenda
