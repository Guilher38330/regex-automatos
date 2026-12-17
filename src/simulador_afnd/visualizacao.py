# Visualização do grafo, árvore de execução e simulação no terminal

import os
import shutil

try:
    import graphviz
except ImportError:
    graphviz = None

from .nucleo import EPSILON, Simulador, formatar_caminho



# agrupa caracteres consecutivos em intervalos (ex: ['0'..'9'] -> ['0-9'])
def _agrupar_sequencia(chars):
    if not chars:
        return []

    ordenados = sorted(set(chars))
    grupos = []
    inicio = ordenados[0]
    anterior = ordenados[0]
    tamanho = 1

    for c in ordenados[1:]:
        if ord(c) == ord(anterior) + 1:
            anterior = c
            tamanho += 1
        else:
            if tamanho >= 3:
                grupos.append(f"{inicio}-{anterior}")
            elif tamanho == 2:
                grupos.append(inicio)
                grupos.append(anterior)
            else:
                grupos.append(inicio)
            inicio = c
            anterior = c
            tamanho = 1

    if tamanho >= 3:
        grupos.append(f"{inicio}-{anterior}")
    elif tamanho == 2:
        grupos.append(inicio)
        grupos.append(anterior)
    else:
        grupos.append(inicio)

    return grupos


# reduz listas grandes de símbolos para não poluir as arestas do grafo
def compactar_rotulos(simbolos):
    digitos = []
    maiusculas = []
    minusculas = []
    outros = []
    tem_epsilon = False

    for s in set(simbolos):
        if s == EPSILON:
            tem_epsilon = True
        elif len(s) == 1 and "0" <= s <= "9":
            digitos.append(s)
        elif len(s) == 1 and "A" <= s <= "Z":
            maiusculas.append(s)
        elif len(s) == 1 and "a" <= s <= "z":
            minusculas.append(s)
        else:
            outros.append(s)

    partes = []
    partes.extend(_agrupar_sequencia(digitos))
    partes.extend(_agrupar_sequencia(maiusculas))
    partes.extend(_agrupar_sequencia(minusculas))
    partes.extend(sorted(outros))
    if tem_epsilon:
        partes.append(EPSILON)

    return ", ".join(partes)


# gera o grafo do autômato em Graphviz destacando os estados ativos
def desenhar_automato(automato, estados_ativos=None):
    if graphviz is None:
        raise ImportError("Biblioteca 'graphviz' não encontrada. Instale com: pip install graphviz")

    ativos = set(estados_ativos) if estados_ativos is not None else set()

    dot = graphviz.Digraph(name="automato")
    dot.attr(rankdir="LR", margin="0.2", bgcolor="transparent")
    dot.attr("node", fontname="Arial", fontsize="12")
    dot.attr("edge", fontname="Arial", fontsize="11")

    dot.node("__inicio__", label="", shape="none", width="0", height="0")
    if automato.estado_inicial:
        dot.edge("__inicio__", automato.estado_inicial, color="#37474F")

    for estado in sorted(automato.estados):
        eh_final = estado in automato.estados_finais
        eh_ativo = estado in ativos
        forma = "doublecircle" if eh_final else "circle"

        if eh_ativo and eh_final:
            fillcolor = "#C8E6C9"
            color = "#2E7D32"
            penwidth = "2.2"
        elif eh_ativo:
            fillcolor = "#BBDEFB"
            color = "#1565C0"
            penwidth = "2.2"
        else:
            fillcolor = "#FFFFFF"
            color = "#37474F"
            penwidth = "1.2"

        dot.node(
            estado,
            label=estado,
            shape=forma,
            style="filled",
            fillcolor=fillcolor,
            color=color,
            penwidth=penwidth,
        )

    arestas_normais = {}
    arestas_epsilon = set()

    for (origem, simbolo), destinos in automato.transicoes.items():
        for destino in destinos:
            par = (origem, destino)
            if simbolo == EPSILON:
                arestas_epsilon.add(par)
            else:
                arestas_normais.setdefault(par, []).append(simbolo)

    for (origem, destino) in sorted(arestas_normais.keys()):
        rotulo = compactar_rotulos(arestas_normais[(origem, destino)])
        dot.edge(origem, destino, label=rotulo, color="#37474F")

    for (origem, destino) in sorted(arestas_epsilon):
        dot.edge(
            origem,
            destino,
            label=EPSILON,
            style="dashed",
            color="#6A1B9A",
            fontcolor="#6A1B9A",
        )

    return dot


# desenha a árvore de execução compartilhando os prefixos comuns dos ramos
def desenhar_arvore_execucao(simulador, max_ramos=60):
    if graphviz is None:
        raise ImportError("Biblioteca 'graphviz' não encontrada. Instale com: pip install graphviz")

    dot = graphviz.Digraph(name="arvore_execucao")
    dot.attr(rankdir="TB", margin="0.2", bgcolor="transparent")
    dot.attr("node", fontname="Arial", fontsize="10", shape="box", style="rounded,filled")
    dot.attr("edge", fontname="Arial", fontsize="10")

    ativos = list(simulador.ramos_ativos)
    mortos = list(simulador.ramos_mortos)
    total_ramos = len(ativos) + len(mortos)

    if total_ramos > max_ramos:
        ativos_vis = ativos[:max_ramos]
        restante = max_ramos - len(ativos_vis)
        mortos_vis = mortos[:restante] if restante > 0 else []
        mostrados = len(ativos_vis) + len(mortos_vis)
        dot.attr(
            label=f"Mostrando {mostrados} de {total_ramos} ramos",
            labelloc="b",
            fontsize="10",
            fontcolor="#546E7A",
        )
    else:
        ativos_vis = ativos
        mortos_vis = mortos

    finais_ativos = {tuple(r) for r in ativos_vis}
    finais_mortos = {tuple(r) for r in mortos_vis}

    ids_nos = {}
    arestas = {}
    nos_com_filhos = set()

    def registrar_ramo(ramo):
        for i in range(len(ramo)):
            prefixo = tuple(ramo[: i + 1])
            if prefixo not in ids_nos:
                ids_nos[prefixo] = f"n{len(ids_nos)}"
            if i > 0:
                pai = tuple(ramo[:i])
                nos_com_filhos.add(pai)
                arestas[(pai, prefixo)] = ramo[i][0]

    for ramo in ativos_vis:
        registrar_ramo(ramo)
    for ramo in mortos_vis:
        registrar_ramo(ramo)

    terminou_entrada = simulador.terminou() and simulador.posicao >= len(simulador.entrada)

    for prefixo, node_id in ids_nos.items():
        estado = prefixo[-1][1]
        eh_final = estado in simulador.automato.estados_finais

        if prefixo in finais_ativos:
            if terminou_entrada and eh_final:
                fillcolor = "#C8E6C9"
                color = "#2E7D32"
                penwidth = "2"
                rotulo = f"{estado} ✓"
            else:
                fillcolor = "#BBDEFB"
                color = "#1565C0"
                penwidth = "2"
                rotulo = estado
        elif prefixo in finais_mortos and prefixo not in nos_com_filhos:
            fillcolor = "#FFCDD2"
            color = "#C62828"
            penwidth = "1.5"
            rotulo = f"{estado} ✗"
        else:
            fillcolor = "#F5F5F5"
            color = "#90A4AE"
            penwidth = "1"
            rotulo = estado

        dot.node(
            node_id,
            label=rotulo,
            fillcolor=fillcolor,
            color=color,
            penwidth=penwidth,
        )

    for (pai, filho), simbolo in arestas.items():
        if simbolo == EPSILON:
            dot.edge(
                ids_nos[pai],
                ids_nos[filho],
                label=EPSILON,
                style="dashed",
                color="#6A1B9A",
                fontcolor="#6A1B9A",
            )
        else:
            dot.edge(
                ids_nos[pai],
                ids_nos[filho],
                label=simbolo,
                color="#455A64",
            )

    return dot


def _renderizar_para_arquivo(dot, nome_base, pasta="saidas"):
    if shutil.which("dot") is None:
        return None
    os.makedirs(pasta, exist_ok=True)
    caminho_base = os.path.join(pasta, nome_base)
    return dot.render(caminho_base, format="png", cleanup=True)


# nome_arquivo pode ter pasta (ex.: docs/img/abc_afd); sem pasta, vai para saidas/
def exibir_grafo(automato, estados_ativos=None, nome_arquivo="grafo"):
    if graphviz is None or shutil.which("dot") is None:
        return None
    pasta = os.path.dirname(nome_arquivo) or "saidas"
    caminho = _renderizar_para_arquivo(
        desenhar_automato(automato, estados_ativos), os.path.basename(nome_arquivo), pasta
    )
    if caminho:
        print(f"Grafo salvo em: {caminho}")
    return caminho


def exibir_arvore(simulador):
    if graphviz is None or shutil.which("dot") is None:
        return None
    caminho = _renderizar_para_arquivo(desenhar_arvore_execucao(simulador), "arvore_execucao")
    if caminho:
        print(f"Árvore de execução salva em: {caminho}")
    return caminho


def imprimir_estado_simulacao(simulador):
    entrada = simulador.entrada
    pos = simulador.posicao
    lida = simulador.entrada_lida()
    restante = simulador.entrada_restante()

    print("=" * 55)
    print(f"Passo {pos}/{len(entrada)}")
    if entrada == "":
        print("Entrada: ε (vazia)")
    else:
        proximo = f"[{restante[0]}]" if restante else ""
        depois = restante[1:] if len(restante) > 1 else ""
        print(f"Entrada: lida='{lida}' | atual={proximo or '(fim)'} | restante='{depois}'")

    estados = sorted(simulador.estados_atuais())
    if estados:
        lista = [
            f"{e}*" if e in simulador.automato.estados_finais else e
            for e in estados
        ]
        print("Estados possíveis:", ", ".join(lista))
    else:
        print("Estados possíveis: ∅ (nenhum ramo ativo)")

    print(f"Ramos ativos ({len(simulador.ramos_ativos)}):")
    for ramo in simulador.ramos_ativos[:20]:
        print("  ", formatar_caminho(ramo))
    if len(simulador.ramos_ativos) > 20:
        print(f"   ... e mais {len(simulador.ramos_ativos) - 20} ramo(s)")

    if simulador.ramos_mortos:
        print(f"Ramos mortos ({len(simulador.ramos_mortos)}):")
        for ramo in simulador.ramos_mortos[:20]:
            print("  ", formatar_caminho(ramo), "✗")
        if len(simulador.ramos_mortos) > 20:
            print(f"   ... e mais {len(simulador.ramos_mortos) - 20} ramo(s)")

    if simulador.terminou():
        print("-" * 55)
        print("RESULTADO FINAL:", simulador.resultado())
    print("=" * 55)


def simular_terminal(automato, entrada, passo_a_passo=True, mostrar_graficos=True):
    invalidos = sorted({c for c in entrada if c not in automato.alfabeto})
    if invalidos:
        print(f"Entrada inválida! Símbolo(s) fora do alfabeto: {', '.join(repr(c) for c in invalidos)}")
        print(f"Alfabeto aceito: {compactar_rotulos(automato.alfabeto)}")
        return None

    simulador = Simulador(automato, entrada)

    if not passo_a_passo:
        simulador.executar_tudo()
        imprimir_estado_simulacao(simulador)
        if mostrar_graficos:
            print("Grafo do autômato (estados finais do processo destacados):")
            exibir_grafo(automato, simulador.estados_atuais())
            print("Árvore de fluxos de execução:")
            exibir_arvore(simulador)
        return simulador

    while True:
        imprimir_estado_simulacao(simulador)
        if mostrar_graficos:
            exibir_grafo(automato, simulador.estados_atuais())
            exibir_arvore(simulador)

        if simulador.terminou():
            break

        cmd = input("Enter = próximo passo | 't' = executar tudo | 'q' = cancelar: ").strip().lower()
        if cmd == "q":
            print("Simulação cancelada.")
            break
        elif cmd == "t":
            simulador.executar_tudo()
        else:
            simulador.passo()

    return simulador



# mostra os passos de uma conversão; no passo a passo funciona igual à simulação
# ('q' só para de mostrar, o resultado já foi calculado)
def exibir_passos(passos, passo_a_passo=True):
    for i, passo in enumerate(passos, 1):
        print("-" * 55)
        print(f"Passo {i}/{len(passos)}: {passo.titulo}")
        for linha in passo.linhas:
            print("   ", linha)

        if passo_a_passo and i < len(passos):
            cmd = input("Enter = próximo passo | 't' = mostrar tudo | 'q' = pular: ").strip().lower()
            if cmd == "q":
                print("Exibição dos passos interrompida (o resultado continua valendo).")
                break
            if cmd == "t":
                passo_a_passo = False
    print("-" * 55)
