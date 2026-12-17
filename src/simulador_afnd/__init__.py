"""Simulador de AFND e AFND-ε."""

from .nucleo import EPSILON, Automato, Simulador, formatar_caminho
from .persistencia import (
    automato_para_dict,
    carregar_json,
    dict_para_automato,
    especificar_automato_terminal,
    expandir_simbolos,
    imprimir_tabela_transicoes,
    listar_arquivos_json,
    normalizar_simbolo,
    pasta_exemplos_padrao,
    salvar_json,
    validar_automato,
    validar_entrada,
)
from .visualizacao import (
    compactar_rotulos,
    desenhar_arvore_execucao,
    desenhar_automato,
    exibir_arvore,
    exibir_grafo,
    imprimir_estado_simulacao,
    simular_terminal,
)
from .exemplos import (
    EXEMPLOS,
    criar_binarios_101_ou_00,
    criar_numeros_reais,
    criar_palavras_chave_python,
    criar_placas_veiculos,
    gerar_arquivos_json,
    testar_exemplos,
)
