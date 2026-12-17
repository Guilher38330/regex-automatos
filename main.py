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
from simulador_afnd.visualizacao import exibir_grafo, simular_terminal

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
    args = parser.parse_args()

    if args.gerar_exemplos:
        arquivos = gerar_arquivos_json(pasta_exemplos_padrao())
        print(f"Gerados {len(arquivos)} arquivos em {pasta_exemplos_padrao()}/")
    elif args.test:
        testar_exemplos()
    else:
        menu_principal()

