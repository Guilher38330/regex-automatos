# Menu interativo no terminal

import argparse
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

from simulador_afnd.exemplos import EXEMPLOS, gerar_arquivos_json, testar_exemplos
from simulador_afnd.persistencia import (
    _nome_arquivo_seguro,
    carregar_json,
    especificar_automato_terminal,
    imprimir_tabela_transicoes,
    listar_arquivos_json,
    pasta_exemplos_padrao,
    salvar_json,
)
from simulador_afnd.conversao import ErroConversao, afnd_para_afd, e_deterministico
from simulador_afnd.minimizacao import minimizar_afd
from simulador_afnd.persistencia import expandir_simbolos
from simulador_afnd.pipeline import descricao_com_legenda
from simulador_afnd.regex import (
    ALFABETO_PADRAO,
    ErroAlfabeto,
    ErroRegex,
    analisar,
    arvore_para_posfixa,
    arvore_para_texto,
    precisa_alfabeto,
    validar_alfabeto,
)
from simulador_afnd.thompson import regex_para_afnd
from simulador_afnd.visualizacao import exibir_grafo, exibir_passos, simular_terminal


# --- etapas novas: regex, AFD e minimização ---------------------------------
# cada uma devolve (automato, nome, descricao) ou None se deu erro

def etapa_regex(regex, alfabeto=None, passo_a_passo=True, nome_grafo="regex_afnd"):
    try:
        arvore, alfabeto_final = analisar(regex, alfabeto)
    except ErroRegex as erro:
        print("\nErro na regex:")
        print(erro.apontar(regex))
        return None
    except ErroAlfabeto as erro:
        print(f"\nErro no alfabeto: {erro}")
        return None

    print("\nÁrvore da regex:")
    print(arvore_para_texto(arvore))
    print("Pós-fixa:", arvore_para_posfixa(arvore))
    print("\nConstrução de Thompson (regex → AFND-ε):")
    try:
        afnd, passos = regex_para_afnd(arvore, alfabeto_final)
    except RecursionError:
        print("A regex é grande demais para a construção de Thompson.")
        return None
    exibir_passos(passos, passo_a_passo)
    exibir_grafo(afnd, nome_arquivo=nome_grafo)
    return afnd, f"AFND-ε de /{regex}/", f"Gerado a partir da regex {regex}"


def etapa_afd(automato, nome, descricao, passo_a_passo=True, nome_grafo="afd"):
    print("\nConstrução de subconjuntos (AFND-ε → AFD):")
    try:
        afd, passos, legenda = afnd_para_afd(automato)
    except ErroConversao as erro:
        print(erro)
        return None
    exibir_passos(passos, passo_a_passo)
    exibir_grafo(afd, nome_arquivo=nome_grafo)
    return afd, f"AFD de {nome}", descricao_com_legenda(descricao, legenda)


def etapa_minimo(automato, nome, descricao, passo_a_passo=True, nome_grafo="afd_minimo"):
    print("\nMinimização (refinamento de partições):")
    try:
        minimo, passos, legenda = minimizar_afd(automato)
    except ValueError as erro:
        print(erro)
        return None
    exibir_passos(passos, passo_a_passo)
    exibir_grafo(minimo, nome_arquivo=nome_grafo)
    return minimo, f"Mínimo de {nome}", descricao_com_legenda(descricao, legenda)


def pedir_alfabeto(regex):
    if not precisa_alfabeto(regex):
        return None
    print("A regex usa '.' ou '[^...]', então preciso saber o alfabeto.")
    while True:
        texto = input(f"Alfabeto [{ALFABETO_PADRAO}]: ").strip()
        alfabeto = expandir_simbolos(texto or ALFABETO_PADRAO)
        try:
            validar_alfabeto(alfabeto)
            return alfabeto
        except ErroAlfabeto as erro:
            print(f"Alfabeto inválido: {erro}")


# roda tudo sem menu: python main.py --regex "a(b|c)*"
def executar_regex_cli(regex, alfabeto_texto=None, saida=None):
    alfabeto = expandir_simbolos(alfabeto_texto) if alfabeto_texto else None
    prefixo = saida + "_" if saida else ""
    nomes = (prefixo + "afnd", prefixo + "afd", prefixo + "minimo") if saida else (
        "regex_afnd", "afd", "afd_minimo")

    atual = etapa_regex(regex, alfabeto, passo_a_passo=False, nome_grafo=nomes[0])
    if atual is None:
        return 1
    atual = etapa_afd(*atual, passo_a_passo=False, nome_grafo=nomes[1])
    if atual is None:
        return 1
    atual = etapa_minimo(*atual, passo_a_passo=False, nome_grafo=nomes[2])
    if atual is None:
        return 1
    print()
    imprimir_tabela_transicoes(*atual)
    return 0


def menu_principal():
    ex_inicial = EXEMPLOS[0]
    automato_atual = ex_inicial["construtor"]()
    nome_atual = ex_inicial["nome"]
    desc_atual = ex_inicial["descricao"]
    pasta = pasta_exemplos_padrao()

    while True:
        print("\n" + "=" * 55)
        print("SIMULADOR DE AFND E AFND-ε")
        print(f"Autômato atual: {nome_atual}")
        print("=" * 55)
        print("1 - Carregar exemplo pronto (4 opções)")
        print("2 - Especificar novo autômato pelo terminal")
        print("3 - Abrir autômato de arquivo JSON")
        print("4 - Salvar autômato atual em JSON")
        print("5 - Mostrar tabela de transições e grafo")
        print("6 - Simular entrada (passo a passo)")
        print("7 - Simular entrada (executar tudo)")
        print("8 - Criar autômato a partir de regex")
        print("9 - Converter autômato atual para AFD")
        print("10 - Minimizar AFD atual")
        print("0 - Sair")

        op = input("Escolha uma opção: ").strip()

        if op == "1":
            print("\nExemplos disponíveis:")
            for i, ex in enumerate(EXEMPLOS, 1):
                print(f"  {i} - {ex['nome']}")
            esc = input("Número do exemplo: ").strip()
            if esc.isdigit() and 1 <= int(esc) <= len(EXEMPLOS):
                ex = EXEMPLOS[int(esc) - 1]
                automato_atual = ex["construtor"]()
                nome_atual = ex["nome"]
                desc_atual = ex["descricao"]
                print(f"\nCarregado: {nome_atual}")
                print("  Sugestões aceitas:", ", ".join(repr(x) for x in ex["aceitas"][:4]))
                print("  Sugestões rejeitadas:", ", ".join(repr(x) for x in ex["rejeitadas"][:4]))
            else:
                print("Opção inválida.")

        elif op == "2":
            novo, nome, desc = especificar_automato_terminal()
            if novo is not None:
                automato_atual, nome_atual, desc_atual = novo, nome, desc

        elif op == "3":
            arquivos = listar_arquivos_json(pasta)
            if arquivos:
                print(f"\nArquivos em {pasta}:")
                for i, arq in enumerate(arquivos, 1):
                    print(f"  {i} - {arq}")
            escolha = input("Número do arquivo ou caminho completo do JSON: ").strip()
            if escolha.isdigit() and 1 <= int(escolha) <= len(arquivos):
                caminho = os.path.join(pasta, arquivos[int(escolha) - 1])
            else:
                caminho = escolha
            try:
                automato_atual, nome_atual, desc_atual = carregar_json(caminho)
                print(f"Carregado com sucesso: {nome_atual or caminho}")
            except Exception as e:
                print(f"Erro ao abrir JSON: {e}")

        elif op == "4":
            padrao = _nome_arquivo_seguro(nome_atual)
            nome_arq = input(f"Nome do arquivo [{padrao}]: ").strip() or padrao
            if not nome_arq.endswith(".json"):
                nome_arq += ".json"
            caminho = os.path.join(pasta, nome_arq)
            salvar_json(automato_atual, caminho, nome_atual, desc_atual)
            print(f"Salvo em: {caminho}")

        elif op == "5":
            print()
            imprimir_tabela_transicoes(automato_atual, nome_atual, desc_atual)
            exibir_grafo(automato_atual)

        elif op == "6":
            entrada = input("Digite a entrada (vazio para ε): ")
            simular_terminal(automato_atual, entrada, passo_a_passo=True, mostrar_graficos=True)

        elif op == "7":
            entrada = input("Digite a entrada (vazio para ε): ")
            simular_terminal(automato_atual, entrada, passo_a_passo=False, mostrar_graficos=True)

        elif op == "8":
            regex = input("Regex (ex: a(b|c)*): ")
            alfabeto = pedir_alfabeto(regex)
            novo = etapa_regex(regex, alfabeto)
            if novo is not None:
                automato_atual, nome_atual, desc_atual = novo
                seguir = input("Seguir até o AFD mínimo? (s/N): ").strip().lower()
                if seguir == "s":
                    novo = etapa_afd(automato_atual, nome_atual, desc_atual)
                    if novo is not None:
                        automato_atual, nome_atual, desc_atual = novo
                        novo = etapa_minimo(automato_atual, nome_atual, desc_atual)
                        if novo is not None:
                            automato_atual, nome_atual, desc_atual = novo
                print(f"\nAutômato atual: {nome_atual}")

        elif op == "9":
            novo = etapa_afd(automato_atual, nome_atual, desc_atual)
            if novo is not None:
                automato_atual, nome_atual, desc_atual = novo
                print(f"\nAutômato atual: {nome_atual}")

        elif op == "10":
            if not e_deterministico(automato_atual):
                resp = input("O autômato atual não é determinístico. Converter para AFD antes? (S/n): ")
                if resp.strip().lower() == "n":
                    continue
                novo = etapa_afd(automato_atual, nome_atual, desc_atual)
                if novo is None:
                    continue
                automato_atual, nome_atual, desc_atual = novo
            novo = etapa_minimo(automato_atual, nome_atual, desc_atual)
            if novo is not None:
                automato_atual, nome_atual, desc_atual = novo
                print(f"\nAutômato atual: {nome_atual}")

        elif op == "0":
            print("Encerrado.")
            break
        else:
            print("Opção inválida.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Simulador de AFND e AFND-ε")
    parser.add_argument(
        "--test",
        action="store_true",
        help="Executa a suíte de testes dos 4 exemplos prontos e encerra",
    )
    parser.add_argument(
        "--gerar-exemplos",
        action="store_true",
        help="Gera os arquivos JSON dos exemplos na pasta exemplos/ e encerra",
    )
    parser.add_argument(
        "--regex",
        help="Gera AFND-ε, AFD e AFD mínimo da regex, mostrando todos os passos, e encerra",
    )
    parser.add_argument(
        "--alfabeto",
        help=f"Alfabeto para '.' e '[^...]' (padrão: {ALFABETO_PADRAO})",
    )
    parser.add_argument(
        "--saida",
        help="Prefixo dos PNGs gerados com --regex (ex.: docs/img/abc)",
    )
    args = parser.parse_args()

    # no Windows, a saída redirecionada não aceita ε e ∅ sem isso
    if sys.stdout.encoding and sys.stdout.encoding.lower().replace("-", "") != "utf8":
        sys.stdout.reconfigure(encoding="utf-8")

    if args.regex is not None:
        sys.exit(executar_regex_cli(args.regex, args.alfabeto, args.saida))
    elif args.gerar_exemplos:
        arquivos = gerar_arquivos_json(pasta_exemplos_padrao())
        print(f"Gerados {len(arquivos)} arquivos em {pasta_exemplos_padrao()}/")
    elif args.test:
        testar_exemplos()
    else:
        menu_principal()

