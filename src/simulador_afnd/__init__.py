"""Simulador de AFND e AFND-ε."""

from .nucleo import EPSILON, Automato, Simulador, aceita, formatar_caminho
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
    exibir_passos,
    simular_terminal,
)
from .passos import Passo, formatar_legenda
from .regex import ALFABETO_PADRAO, ErroRegex, analisar, arvore_para_posfixa, arvore_para_texto, precisa_alfabeto
from .thompson import regex_para_afnd
from .conversao import ErroConversao, LIMITE_ESTADOS_AFD, afnd_para_afd, e_deterministico
from .minimizacao import minimizar_afd
from .pipeline import ResultadoPipeline, descricao_com_legenda, executar_pipeline
from .exemplos import (
    EXEMPLOS,
    criar_binarios_101_ou_00,
    criar_numeros_reais,
    criar_palavras_chave_python,
    criar_placas_veiculos,
    gerar_arquivos_json,
    testar_exemplos,
)
