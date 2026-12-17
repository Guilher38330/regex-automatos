# Especificação, validação e persistência em JSON

import json
import os
import re

from .nucleo import EPSILON, Automato



def normalizar_simbolo(texto):
    # um caractere sozinho é sempre ele mesmo (senão o espaço viraria ε)
    if isinstance(texto, str) and len(texto) == 1:
        return texto
    s = str(texto).strip()
    if s == "" or s.lower() in ("eps", "epsilon") or s == EPSILON:
        return EPSILON
    return s


# aceita símbolos separados por vírgula e intervalos como 0-9, a-z, A-Z
def expandir_simbolos(texto):
    if not texto or not str(texto).strip():
        return []

    resultado = []
    vistos = set()

    for parte in str(texto).split(","):
        item = parte.strip()
        if not item:
            continue

        if item.lower() in ("eps", "epsilon") or item == EPSILON:
            simbolos = [EPSILON]
        elif len(item) == 3 and item[1] == "-":
            inicio, fim = item[0], item[2]
            mesmo_tipo = (
                (inicio.isdigit() and fim.isdigit())
                or (inicio.islower() and fim.islower())
                or (inicio.isupper() and fim.isupper())
            )
            if mesmo_tipo and ord(inicio) <= ord(fim):
                simbolos = [chr(c) for c in range(ord(inicio), ord(fim) + 1)]
            else:
                simbolos = [item]
        else:
            simbolos = [item]

        for s in simbolos:
            if s not in vistos:
                vistos.add(s)
                resultado.append(s)

    return resultado


def _separar_itens(texto):
    if not texto:
        return []
    resultado = []
    vistos = set()
    for parte in str(texto).split(","):
        item = parte.strip()
        if item and item not in vistos:
            vistos.add(item)
            resultado.append(item)
    return resultado


def validar_automato(automato):
    erros = []

    if not automato.alfabeto:
        erros.append("O alfabeto não pode ser vazio.")
    elif EPSILON in automato.alfabeto:
        erros.append(f"O símbolo '{EPSILON}' não deve fazer parte do alfabeto.")

    if not automato.estados:
        erros.append("O conjunto de estados não pode ser vazio.")

    if not automato.estado_inicial:
        erros.append("O estado inicial deve ser informado.")
    elif automato.estado_inicial not in automato.estados:
        erros.append(f"Estado inicial '{automato.estado_inicial}' não pertence aos estados.")

    for estado in sorted(automato.estados_finais):
        if estado not in automato.estados:
            erros.append(f"Estado final '{estado}' não pertence aos estados.")

    for (origem, simbolo), destinos in sorted(automato.transicoes.items()):
        if origem not in automato.estados:
            erros.append(f"Estado de origem '{origem}' na transição ({origem}, {simbolo}) não pertence aos estados.")

        if simbolo != EPSILON and simbolo not in automato.alfabeto:
            erros.append(f"Símbolo '{simbolo}' na transição ({origem}, {simbolo}) não pertence ao alfabeto.")

        for destino in sorted(destinos):
            if destino not in automato.estados:
                erros.append(f"Estado de destino '{destino}' na transição ({origem}, {simbolo}) não pertence aos estados.")

    return len(erros) == 0, erros


def validar_entrada(automato, entrada):
    erros = []
    if not isinstance(entrada, str):
        return False, ["A entrada deve ser um texto."]

    invalidos = []
    for ch in entrada:
        if ch not in automato.alfabeto and ch not in invalidos:
            invalidos.append(ch)

    for ch in invalidos:
        erros.append(f"Símbolo '{ch}' não pertence ao alfabeto.")

    return len(erros) == 0, erros


def automato_para_dict(automato, nome="", descricao=""):
    transicoes = []
    for (origem, simbolo), destinos in sorted(automato.transicoes.items()):
        if destinos:
            transicoes.append({
                "origem": origem,
                "simbolo": simbolo,
                "destinos": sorted(destinos),
            })

    return {
        "nome": nome,
        "descricao": descricao,
        "alfabeto": sorted(automato.alfabeto),
        "estados": sorted(automato.estados),
        "estado_inicial": automato.estado_inicial,
        "estados_finais": sorted(automato.estados_finais),
        "transicoes": transicoes,
    }


def dict_para_automato(dados):
    nome = dados.get("nome", "")
    descricao = dados.get("descricao", "")
    alfabeto = dados.get("alfabeto", [])
    estados = dados.get("estados", [])
    estado_inicial = dados.get("estado_inicial", "")
    estados_finais = dados.get("estados_finais", [])

    automato = Automato(alfabeto, estados, estado_inicial, estados_finais)

    for t in dados.get("transicoes", []):
        origem = str(t["origem"]).strip()
        simbolo = normalizar_simbolo(t["simbolo"])
        destinos = t.get("destinos", [])
        if isinstance(destinos, str):
            destinos = [destinos]
        for destino in destinos:
            automato.adicionar_transicao(origem, simbolo, str(destino).strip())

    return automato, nome, descricao


def salvar_json(automato, caminho, nome="", descricao=""):
    pasta = os.path.dirname(caminho)
    if pasta:
        os.makedirs(pasta, exist_ok=True)

    dados = automato_para_dict(automato, nome=nome, descricao=descricao)
    with open(caminho, "w", encoding="utf-8") as arquivo:
        json.dump(dados, arquivo, indent=2, ensure_ascii=False)
    return caminho


def carregar_json(caminho):
    with open(caminho, "r", encoding="utf-8") as arquivo:
        dados = json.load(arquivo)
    return dict_para_automato(dados)


def pasta_exemplos_padrao():
    return "exemplos"


def listar_arquivos_json(pasta=None):
    pasta_dir = pasta or pasta_exemplos_padrao()
    if not os.path.isdir(pasta_dir):
        return []
    return sorted(f for f in os.listdir(pasta_dir) if f.endswith(".json"))


def _nome_arquivo_seguro(nome):
    base = re.sub(r"[^a-zA-Z0-9_-]+", "_", (nome or "").strip().lower()).strip("_")
    if not base:
        base = "automato"
    if not base.endswith(".json"):
        base += ".json"
    return base


def imprimir_tabela_transicoes(automato, nome="", descricao=""):
    if nome:
        print(f"Autômato: {nome}")
    if descricao:
        print(f"Descrição: {descricao}")
    print("Estados:", ", ".join(sorted(automato.estados)))
    print("Estado inicial:", automato.estado_inicial)
    print("Estados finais:", ", ".join(sorted(automato.estados_finais)))
    print("Alfabeto:", ", ".join(sorted(automato.alfabeto)))
    print("\nTransições (→ inicial, * final):")

    # agrupa símbolos por (origem, destino) para ficar legível no terminal
    for estado in sorted(automato.estados):
        marca = ""
        if estado == automato.estado_inicial:
            marca += "→"
        if estado in automato.estados_finais:
            marca += "*"
        por_destino = {}
        for (origem, simbolo), destinos in automato.transicoes.items():
            if origem == estado:
                for d in destinos:
                    por_destino.setdefault(d, []).append(simbolo)

        if not por_destino:
            print(f"  {marca}{estado}: (sem transições)")
        else:
            partes = []
            for d in sorted(por_destino.keys()):
                sims = sorted(por_destino[d])
                rotulo = ", ".join(sims) if len(sims) <= 6 else f"{sims[0]}..{sims[-1]} ({len(sims)})"
                partes.append(f"--[{rotulo}]--> {d}")
            print(f"  {marca}{estado}: " + " | ".join(partes))


def especificar_automato_terminal():
    print("\n--- Novo Autômato ---")
    nome = input("Nome do autômato: ").strip() or "Sem nome"
    descricao = input("Descrição (opcional): ").strip()
    alfabeto = expandir_simbolos(input("Alfabeto (ex: a, b ou 0-9, +, -): "))
    estados = _separar_itens(input("Estados separados por vírgula (ex: q0, q1, q2): "))
    inicial = input("Estado inicial: ").strip()
    finais = _separar_itens(input("Estados finais separados por vírgula: "))

    automato = Automato(alfabeto, estados, inicial, finais)

    print("\nInforme as transições (deixe a origem vazia para encerrar).")
    print("Dica: para transição vazia digite 'eps' ou deixe o símbolo vazio; intervalos como 0-9 e A-Z funcionam.")
    while True:
        origem = input("  Origem (Enter para finalizar): ").strip()
        if not origem:
            break
        simbolo_txt = input("  Símbolo (ou eps/vazio para ε): ").strip()
        destinos = _separar_itens(input("  Destinos separados por vírgula: "))
        simbolos = [EPSILON] if simbolo_txt == "" else expandir_simbolos(simbolo_txt)
        for s in simbolos:
            for d in destinos:
                automato.adicionar_transicao(origem, normalizar_simbolo(s), d)

    valido, erros = validar_automato(automato)
    if not valido:
        print("\nErros na especificação:")
        for e in erros:
            print("  -", e)
        return None, "", ""

    print("\nAutômato validado com sucesso!")
    return automato, nome, descricao

