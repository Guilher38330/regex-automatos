# Simulador de AFND e AFND-ε

Simulador interativo de **Autômatos Finitos Não Determinísticos (AFND)** e **Autômatos Finitos Não Determinísticos com transições vazias (AFND-ε)**, desenvolvido como trabalho final da disciplina de Computabilidade na **Universidade de Santa Cruz do Sul (UNISC)** — Departamento de Engenharias, Arquitetura e Computação.

> **Autor:** **Guilherme José Weis** — Desenvolvimento integral do projeto (núcleo do simulador, especificação via terminal, validação, persistência em JSON, visualização com Graphviz, exemplos prontos e testes automatizados).

---

## Sumário

- [Visão Geral](#-visão-geral)
- [Como Funciona](#-como-funciona)
  - [1. Núcleo do Simulador (`nucleo.py`)](#1-núcleo-do-simulador-nucleopy)
  - [2. Especificação, Validação e JSON (`persistencia.py`)](#2-especificação-validação-e-json-persistenciapy)
  - [3. Visualização e Simulação no Terminal (`visualizacao.py`)](#3-visualização-e-simulação-no-terminal-visualizacaopy)
  - [4. Exemplos Prontos e Testes (`exemplos.py`)](#4-exemplos-prontos-e-testes-exemplospy)
- [Estrutura do Repositório](#-estrutura-do-repositório)
- [Como Executar](#-como-executar)
  - [No Terminal (Local)](#no-terminal-local)
  - [No Google Colab](#no-google-colab)
- [Formato JSON dos Autômatos](#-formato-json-dos-autômatos)
- [Licença](#-licença)

---

## Visão Geral

Diferente de um autômato determinístico (AFD), um **AFND** pode seguir múltiplos caminhos simultaneamente a partir de um mesmo par `(estado, símbolo)`, e um **AFND-ε** permite ainda transições espontâneas sem consumir símbolos da entrada (`ε`).

Este simulador permite:
- Especificar novos autômatos diretamente pelo terminal (com suporte a intervalos como `0-9`, `a-z`, `A-Z` e transições `ε`).
- Carregar e salvar autômatos em arquivos **JSON**.
- Visualizar a tabela de transições no terminal e o grafo/árvore de execução via **Graphviz**.
- Simular entradas **passo a passo** (acompanhando todos os ramos ativos e mortos) ou **executar tudo** de uma vez.
- Testar 4 autômatos clássicos já prontos e validados por uma suíte com 56 casos de teste.

---

## Como Funciona

### 1. Núcleo do Simulador (`nucleo.py`)

- **`Automato`**: armazena o alfabeto, o conjunto de estados, o estado inicial, os estados finais e o dicionário `transicoes`, onde cada chave `(origem, simbolo)` aponta para um `set` de estados de destino.
  - **`fecho_epsilon(estados)`**: calcula o fecho-ε utilizando busca em largura/pilha com conjunto de visitados (`fecho`), garantindo que ciclos de transições `ε` não causem loops infinitos.
- **`Simulador`**: executa uma cadeia de entrada sobre um `Automato` mantendo o controle de:
  - `ramos_ativos`: cada ramo é uma lista de pares `(símbolo, estado)` representando o histórico completo do caminho desde o estado inicial.
  - `ramos_mortos`: ramos que não possuem transição válida para o próximo símbolo (preservados para exibição na árvore de execução).
  - **`expandir_epsilon(caminho)`**: expande um caminho seguindo transições `ε` sem revisitar estados já presentes no mesmo ciclo.
  - **`passo()`** / **`executar_tudo()`**: avança um símbolo por vez ou até o término da entrada/dos ramos, verificando ao final se algum ramo ativo terminou em um estado de aceitação (`estados_finais`).

### 2. Especificação, Validação e JSON (`persistencia.py`)

- **`normalizar_simbolo(texto)`**: converte entradas vazias, `"eps"`, `"epsilon"` ou `"ε"` para a constante `EPSILON = "ε"`.
- **`expandir_simbolos(texto)`**: interpreta listas separadas por vírgula e expande intervalos contínuos de mesmo tipo (`0-9`, `a-z`, `A-Z`), evitando duplicatas.
- **`validar_automato(automato)`** e **`validar_entrada(automato, entrada)`**: garantem integridade estrutural (estado inicial válido, estados finais contidos no conjunto de estados, transições usando estados e símbolos declarados) antes da simulação.
- **`salvar_json` / `carregar_json`**: serializam e desserializam autômatos no diretório `exemplos/`.
- **`imprimir_tabela_transicoes`**: exibe no terminal o resumo do autômato marcando `→` para o estado inicial e `*` para estados finais, agrupando intervalos grandes de símbolos.
- **`especificar_automato_terminal`**: assistente interativo no terminal para criação de novos autômatos.

### 3. Visualização e Simulação no Terminal (`visualizacao.py`)

- **`compactar_rotulos(simbolos)`**: agrupa sequências contíguas de caracteres (ex.: `0, 1, ..., 9` → `0-9`) para manter as arestas do grafo legíveis.
- **`desenhar_automato(automato, estados_ativos)`**: gera um grafo direcionado (`graphviz.Digraph`) destacando estados finais com círculo duplo e colorindo estados ativos (azul para ativos não finais, verde para ativos finais) e transições `ε` em roxo tracejado.
- **`desenhar_arvore_execucao(simulador, max_ramos=60)`**: constrói a árvore de fluxos compartilhando prefixos comuns entre ramos ativos (azul/verde) e ramos mortos (vermelho com `✗`).
- **`simular_terminal`**: controla o loop interativo de simulação passo a passo (`Enter` para avançar, `'t'` para executar tudo, `'q'` para cancelar) ou execução direta.

### 4. Exemplos Prontos e Testes (`exemplos.py`)

O projeto inclui 4 autômatos pré-configurados (também disponíveis em `exemplos/`):

1. **Números Reais (`01_numeros_reais.json`)**: reconhece números no padrão `[+-]? \d+ (\.\d+)? ([eE] [+-]? \d+)?`.
2. **Palavras-chave de Python (`02_palavras_chave_python.json`)**: reconhece palavras reservadas como `if`, `else`, `elif`, `for`, `while`, `def`, `return`, `import`, `class`, `True`, `False`, `None`, entre outras.
3. **Binários com `'101'` ou terminados em `'00'` (`03_binarios_101_ou_00.json`)**: AFND clássico sobre `{0, 1}` que aceita cadeias contendo a subpalavra `101` ou terminando em `00`.
4. **Placas de Veículos (`04_placas_veiculos.json`)**: AFND-ε que reconhece placas brasileiras no padrão Mercosul (`LLLNLNN`) e no padrão antigo (`LLLNNNN` e `LLL-NNNN`).

A função `testar_exemplos()` valida **56 casos de teste** (entradas aceitas e rejeitadas) cobrindo os 4 autômatos.

---

## Estrutura do Repositório

```text
simulador-afnd/
├── README.md
├── LICENSE
├── requirements.txt
├── .gitignore
├── main.py                              # Ponto de entrada CLI (menu interativo e testes)
├── Trabalho_final_computabilidade.ipynb # Notebook original para Google Colab
├── exemplos/                            # Autômatos pré-gerados em JSON
│   ├── 01_numeros_reais.json
│   ├── 02_palavras_chave_python.json
│   ├── 03_binarios_101_ou_00.json
│   └── 04_placas_veiculos.json
└── src/
    └── simulador_afnd/
        ├── __init__.py
        ├── nucleo.py                    # Classe Automato, Simulador e fecho-ε
        ├── persistencia.py              # Validação, entrada no terminal e JSON
        ├── visualizacao.py              # Grafos Graphviz, árvore e simulação
        └── exemplos.py                  # 4 exemplos prontos e suíte de testes
```

---

## Como Executar

### No Terminal (Local)

1. **Clone o repositório:**
   ```bash
   git clone <URL_DO_REPOSITORIO>
   cd simulador-afnd
   ```

2. **(Opcional) Instale as dependências para geração de grafos:**
   ```bash
   pip install -r requirements.txt
   ```
   > **Nota:** O simulador de terminal funciona normalmente mesmo sem o pacote `graphviz` instalado (apenas os gráficos visuais do Graphviz dependem dele).

3. **Execute a suíte de testes automatizados:**
   ```bash
   python3 main.py --test
   ```

4. **Inicie o simulador interativo no terminal:**
   ```bash
   python3 main.py
   ```

5. **(Opcional) Regere os arquivos JSON de exemplo:**
   ```bash
   python3 main.py --gerar-exemplos
   ```

### No Google Colab

1. Abra o arquivo `Trabalho_final_computabilidade.ipynb` no Google Colab.
2. No menu superior, clique em **Ambiente de execução → Executar tudo**.
3. Utilize o menu interativo na **Seção 5** para testar exemplos, criar autômatos, visualizar os grafos e simular passo a passo.

---

## Formato JSON dos Autômatos

```json
{
  "nome": "Exemplo",
  "descricao": "Descrição do autômato",
  "alfabeto": ["0", "1"],
  "estados": ["q0", "q1"],
  "estado_inicial": "q0",
  "estados_finais": ["q1"],
  "transicoes": [
    {
      "origem": "q0",
      "simbolo": "1",
      "destinos": ["q0", "q1"]
    }
  ]
}
```

---

## Licença

Este projeto está licenciado sob a licença **MIT** — veja o arquivo [LICENSE](LICENSE) para mais detalhes.  
Desenvolvido exclusivamente por **Guilherme José Weis** (2026).
