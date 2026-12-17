import json
import os

from .nucleo import EPSILON, Automato, Simulador
from .persistencia import pasta_exemplos_padrao

DIGITOS = [str(d) for d in range(10)]
LETRAS_MINUSCULAS = [chr(c) for c in range(ord("a"), ord("z") + 1)]
LETRAS_MAIUSCULAS = [chr(c) for c in range(ord("A"), ord("Z") + 1)]


# helper simples para adicionar a mesma transição para vários símbolos
def _adicionar_varios(automato, origem, simbolos, destino):
    for s in simbolos:
        automato.adicionar_transicao(origem, s, destino)


# Exemplo 1: Números reais com sinal opcional e notação científica opcional
# Formato aceito: [+-]? \d+ (\.\d+)? ([eE] [+-]? \d+)?
def criar_numeros_reais():
    alfabeto = DIGITOS + ["+", "-", ".", "e", "E"]
    estados = ["q0", "q1", "q2", "q3", "q4", "q5", "q6", "q7", "q8", "qf"]

    automato = Automato(
        alfabeto=alfabeto,
        estados=estados,
        estado_inicial="q0",
        estados_finais=["qf"],
    )

    # sinal opcional (+ ou - ou ε)
    _adicionar_varios(automato, "q0", ["+", "-", EPSILON], "q1")

    # parte inteira (pelo menos 1 dígito)
    _adicionar_varios(automato, "q1", DIGITOS, "q2")
    _adicionar_varios(automato, "q2", DIGITOS, "q2")

    # parte decimal opcional
    automato.adicionar_transicao("q2", ".", "q3")
    automato.adicionar_transicao("q2", EPSILON, "q5")
    _adicionar_varios(automato, "q3", DIGITOS, "q4")
    _adicionar_varios(automato, "q4", DIGITOS, "q4")
    automato.adicionar_transicao("q4", EPSILON, "q5")

    # expoente opcional (e/E com sinal opcional)
    _adicionar_varios(automato, "q5", ["e", "E"], "q6")
    automato.adicionar_transicao("q5", EPSILON, "qf")
    _adicionar_varios(automato, "q6", ["+", "-", EPSILON], "q7")
    _adicionar_varios(automato, "q7", DIGITOS, "q8")
    _adicionar_varios(automato, "q8", DIGITOS, "q8")
    automato.adicionar_transicao("q8", EPSILON, "qf")

    return automato


# Exemplo 2: Palavras-chave de Python usando AFND-ε
# Bifurca do estado inicial por ε para cada palavra: if, else, for, while, def, return
def criar_palavras_chave_python():
    palavras = ["if", "else", "for", "while", "def", "return"]
    estados = ["q0"]
    finais = []

    # cria os nomes dos estados de cada ramo
    for palavra in palavras:
        for i in range(len(palavra) + 1):
            estados.append(f"{palavra}_{i}")
        finais.append(f"{palavra}_{len(palavra)}")

    automato = Automato(
        alfabeto=LETRAS_MINUSCULAS,
        estados=estados,
        estado_inicial="q0",
        estados_finais=finais,
    )

    # liga q0 por ε no começo de cada palavra e encadeia as letras
    for palavra in palavras:
        automato.adicionar_transicao("q0", EPSILON, f"{palavra}_0")
        for i, letra in enumerate(palavra):
            automato.adicionar_transicao(f"{palavra}_{i}", letra, f"{palavra}_{i + 1}")

    return automato


# Exemplo 3: Binários que contêm "101" OU terminam em "00" (AFND clássico)
def criar_binarios_101_ou_00():
    automato = Automato(
        alfabeto=["0", "1"],
        estados=["q0", "q1", "q2", "q3", "q4", "q5"],
        estado_inicial="q0",
        estados_finais=["q3", "q5"],
    )

    # loop inicial em q0 + bifurcações não determinísticas
    automato.adicionar_transicao("q0", "0", "q0")
    automato.adicionar_transicao("q0", "1", "q0")

    # ramo para encontrar a subcadeia "101"
    automato.adicionar_transicao("q0", "1", "q1")
    automato.adicionar_transicao("q1", "0", "q2")
    automato.adicionar_transicao("q2", "1", "q3")
    automato.adicionar_transicao("q3", "0", "q3")
    automato.adicionar_transicao("q3", "1", "q3")

    # ramo para terminar em "00"
    automato.adicionar_transicao("q0", "0", "q4")
    automato.adicionar_transicao("q4", "0", "q5")

    return automato


# Exemplo 4: Placas de veículos brasileiras (Mercosul LLLNLNN ou Antiga LLL-?NNNN)
def criar_placas_veiculos():
    alfabeto = LETRAS_MAIUSCULAS + DIGITOS + ["-"]
    estados = [
        "q0", "q1", "q2", "q3",
        "m0", "m1", "m2", "m3", "m4",
        "a0", "a1", "a2", "a3", "a4", "a5",
    ]

    automato = Automato(
        alfabeto=alfabeto,
        estados=estados,
        estado_inicial="q0",
        estados_finais=["m4", "a5"],
    )

    # 3 letras iniciais comuns aos dois formatos
    _adicionar_varios(automato, "q0", LETRAS_MAIUSCULAS, "q1")
    _adicionar_varios(automato, "q1", LETRAS_MAIUSCULAS, "q2")
    _adicionar_varios(automato, "q2", LETRAS_MAIUSCULAS, "q3")

    # bifurcação por ε para Mercosul ou padrão antigo
    automato.adicionar_transicao("q3", EPSILON, "m0")
    automato.adicionar_transicao("q3", EPSILON, "a0")

    # formato Mercosul: NLNN
    _adicionar_varios(automato, "m0", DIGITOS, "m1")
    _adicionar_varios(automato, "m1", LETRAS_MAIUSCULAS, "m2")
    _adicionar_varios(automato, "m2", DIGITOS, "m3")
    _adicionar_varios(automato, "m3", DIGITOS, "m4")

    # formato antigo: hífen opcional + NNNN
    automato.adicionar_transicao("a0", "-", "a1")
    automato.adicionar_transicao("a0", EPSILON, "a1")
    _adicionar_varios(automato, "a1", DIGITOS, "a2")
    _adicionar_varios(automato, "a2", DIGITOS, "a3")
    _adicionar_varios(automato, "a3", DIGITOS, "a4")
    _adicionar_varios(automato, "a4", DIGITOS, "a5")

    return automato


EXEMPLOS = [
    {
        "id": "numeros_reais",
        "nome": "Números Reais (com notação científica)",
        "descricao": "AFND-ε que reconhece números reais com sinal opcional, parte decimal e expoente (e/E).",
        "construtor": criar_numeros_reais,
        "arquivo": "01_numeros_reais.json",
        "aceitas": ["0", "42", "-3.14", "+0.5", "1e10", "2.5E-3", "-1.0e+2"],
        "rejeitadas": ["", "+", ".", "1.", ".5", "1.2.3", "1e", "1e+", "--2"],
    },
    {
        "id": "palavras_chave_python",
        "nome": "Palavras-chave de Python",
        "descricao": "AFND-ε que reconhece as palavras reservadas if, else, for, while, def e return.",
        "construtor": criar_palavras_chave_python,
        "arquivo": "02_palavras_chave_python.json",
        "aceitas": ["if", "else", "for", "while", "def", "return"],
        "rejeitadas": ["", "i", "iff", "elif", "fora", "ret", "print", "class"],
    },
    {
        "id": "binarios_101_ou_00",
        "nome": "Binários com '101' ou terminados em '00'",
        "descricao": "AFND clássico sobre {0, 1} que aceita cadeias que contenham '101' ou terminem em '00'.",
        "construtor": criar_binarios_101_ou_00,
        "arquivo": "03_binarios_101_ou_00.json",
        "aceitas": ["101", "00", "01010", "1100", "10100", "00101"],
        "rejeitadas": ["", "0", "1", "001", "1001", "0110", "111"],
    },
    {
        "id": "placas_veiculos",
        "nome": "Placas de Veículos (Mercosul e Antiga)",
        "descricao": "AFND-ε que reconhece placas brasileiras no padrão Mercosul (LLLNLNN) ou antigo (LLLNNNN / LLL-NNNN).",
        "construtor": criar_placas_veiculos,
        "arquivo": "04_placas_veiculos.json",
        "aceitas": ["ABC1D23", "BRA2E19", "ABC1234", "ABC-1234", "XYZ-0000"],
        "rejeitadas": ["", "ABC-1D23", "AB1234", "ABCD123", "ABC123", "ABC12345", "ABC--1234", "123ABCD"],
    },
]


# converte o autômato para o formato JSON padrão do projeto
def _serializar_automato(automato, nome, descricao):
    transicoes = []
    for (origem, simbolo), destinos in sorted(automato.transicoes.items()):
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


def gerar_arquivos_json(pasta="exemplos"):
    os.makedirs(pasta, exist_ok=True)
    arquivos_gerados = []

    for item in EXEMPLOS:
        automato = item["construtor"]()
        dados = _serializar_automato(automato, item["nome"], item["descricao"])
        caminho = os.path.join(pasta, item["arquivo"])

        with open(caminho, "w", encoding="utf-8") as f:
            json.dump(dados, f, ensure_ascii=False, indent=2)

        arquivos_gerados.append(caminho)

    return arquivos_gerados


def testar_exemplos():
    total_testes = 0

    for item in EXEMPLOS:
        automato = item["construtor"]()
        nome = item["nome"]

        for entrada in item["aceitas"]:
            sim = Simulador(automato, entrada)
            aceitou = sim.executar_tudo()
            assert aceitou, f"[{nome}] Esperava ACEITA para {entrada!r}, mas deu REJEITADA"
            total_testes += 1

        for entrada in item["rejeitadas"]:
            sim = Simulador(automato, entrada)
            aceitou = sim.executar_tudo()
            assert not aceitou, f"[{nome}] Esperava REJEITADA para {entrada!r}, mas deu ACEITA"
            total_testes += 1

        print(f"OK - {nome}: {len(item['aceitas'])} aceitas e {len(item['rejeitadas'])} rejeitadas")

    print(f"\nTodos os {total_testes} testes passaram com sucesso!")
    return total_testes

if __name__ == "__main__":
    pasta_json = pasta_exemplos_padrao()
    gerar_arquivos_json(pasta_json)
    testar_exemplos()

