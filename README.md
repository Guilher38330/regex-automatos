# regex-automatos

**Do regex ao AFD mínimo, passo a passo.**

Gera autômatos finitos a partir de expressões regulares (Thompson), converte AFND-ε em AFD (construção de subconjuntos) e minimiza o resultado (Moore), mostrando cada passo no terminal. Inclui um simulador interativo de **Autômatos Finitos Não Determinísticos (AFND)** e **com transições vazias (AFND-ε)**. Feito em Python, sem usar o módulo `re` para reconhecer as cadeias.

![AFD mínimo da regex de placas de veículos](docs/img/placas_minimo.png)

> **Origem:** o simulador nasceu como trabalho final da disciplina de Computabilidade na **Universidade de Santa Cruz do Sul (UNISC)** — Departamento de Engenharias, Arquitetura e Computação. A parte de regex, conversão para AFD e minimização foi adicionada depois, como extensão do projeto.

> **Autor:** **Guilherme José Weis** — simulador original (núcleo, especificação via terminal, validação, persistência em JSON, visualização com Graphviz, exemplos prontos e seus testes). A extensão de regex, conversão para AFD e minimização foi desenvolvida com apoio de IA (Claude Code).

---

## Sumário

- [Visão Geral](#visão-geral)
- [Como Funciona](#como-funciona)
  - [1. Núcleo do Simulador (`nucleo.py`)](#1-núcleo-do-simulador-nucleopy)
  - [2. Especificação, Validação e JSON (`persistencia.py`)](#2-especificação-validação-e-json-persistenciapy)
  - [3. Visualização e Simulação no Terminal (`visualizacao.py`)](#3-visualização-e-simulação-no-terminal-visualizacaopy)
  - [4. Exemplos Prontos e Testes (`exemplos.py`)](#4-exemplos-prontos-e-testes-exemplospy)
- [Regex → AFND-ε → AFD → AFD mínimo](#regex--afnd-ε--afd--afd-mínimo)
- [Estrutura do Repositório](#estrutura-do-repositório)
- [Como Executar](#como-executar)
- [Formato JSON dos Autômatos](#formato-json-dos-autômatos)
- [Licença](#licença)

---

## Visão Geral

Diferente de um autômato determinístico (AFD), um **AFND** pode seguir múltiplos caminhos simultaneamente a partir de um mesmo par `(estado, símbolo)`, e um **AFND-ε** permite ainda transições espontâneas sem consumir símbolos da entrada (`ε`).

Este projeto permite:
- Especificar novos autômatos diretamente pelo terminal (com suporte a intervalos como `0-9`, `a-z`, `A-Z` e transições `ε`).
- Carregar e salvar autômatos em arquivos **JSON**.
- Visualizar a tabela de transições no terminal e o grafo/árvore de execução via **Graphviz**.
- Simular entradas **passo a passo** (acompanhando todos os ramos ativos e mortos) ou **executar tudo** de uma vez.
- Testar 4 autômatos clássicos já prontos e validados por uma suíte com 56 casos de teste.
- **Gerar autômatos a partir de expressões regulares** (construção de Thompson), **converter qualquer AFND/AFND-ε em AFD** (construção de subconjuntos) e **minimizar o AFD** (refinamento de partições), mostrando cada passo dos algoritmos. Tudo implementado do zero, sem o módulo `re`.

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

## Regex → AFND-ε → AFD → AFD mínimo

Extensão do simulador que percorre o caminho clássico da teoria de linguagens formais:

```text
regex ──Thompson──▶ AFND-ε ──subconjuntos──▶ AFD ──Moore──▶ AFD mínimo
```

Cada etapa **mostra os passos** no terminal (com `Enter` avança, `t` mostra tudo, `q` pula), desenha o grafo com Graphviz e vira o **autômato atual** do menu, podendo ser simulado passo a passo, salvo em JSON ou levado para a etapa seguinte.

### Exemplo: `a(b|c)*`

| AFND-ε (Thompson) | AFD (subconjuntos) | AFD mínimo |
|:---:|:---:|:---:|
| ![AFND-ε](docs/img/abc_afnd.png) | ![AFD](docs/img/abc_afd.png) | ![AFD mínimo](docs/img/abc_minimo.png) |

Trecho da minimização mostrada no terminal:

```text
Passo 3/7: Partição inicial (finais × não finais)
    G0 = {D1, D2, D3}
    G1 = {D0, ∅}
Passo 4/7: Rodada 1
    G0 D1: a→G1 [bc]→G0
    G0 D2: a→G1 [bc]→G0
    G0 D3: a→G1 [bc]→G0
    G1 D0: a→G0 [bc]→G1
    G1 ∅: [a-c]→G1
    G1 = {D0, ∅} se dividiu em {D0} e {∅}
```

### Sintaxe suportada

| Construção | Exemplo | Observação |
|---|---|---|
| Literal | `a` | qualquer caractere que não seja metacaractere |
| Concatenação | `ab` | implícita |
| União | `a\|b` | menor precedência |
| Kleene / mais / opcional | `a*`, `a+`, `a?` | pós-fixos |
| Agrupamento | `(ab)` | `()` vazio representa ε |
| Classe | `[a-z0-9_]` | faixas e literais; `-` é literal no início/fim |
| Classe negada | `[^0-9]` | complemento em relação ao alfabeto |
| Ponto | `.` | qualquer símbolo do alfabeto |
| Escape | `\*`, `\.`, `\\`, `\[` | torna o metacaractere literal |
| Repetição | `a{3}`, `a{2,}`, `a{2,4}` | reescrita antes do Thompson: `a{2,4}` → `aa(a(a)?)?` (máximo 100) |

- A cadeia **inteira** precisa casar com a regex (como `re.fullmatch`).
- O alfabeto do autômato é o conjunto de símbolos que aparecem na regex. Quando a regex usa `.` ou `[^...]`, o alfabeto é perguntado (Enter usa `a-z, A-Z, 0-9`).
- Erros de sintaxe mostram a posição: `a(b` → `^ '(' não foi fechado`.
- Símbolos que levam ao mesmo destino aparecem juntos nos passos (ex.: `D0 --[A-Z]--> ...`), para a saída continuar legível com classes grandes.
- **Não suportado** (dá erro com explicação, em vez de mudar o significado em silêncio): âncoras `^`/`$` (a cadeia inteira já precisa casar; use `\^` e `\$` para os caracteres), atalhos como `\d`, `\w`, `\s` (use `[0-9]`, `[a-zA-Z0-9_]`, espaço), quantificadores preguiçosos `+?`, `*?`, `??`, e `{,m}` (use `{0,m}`).

### Os algoritmos

- **`regex.py`** — parser recursivo descendente (uma função por nível de precedência: `|` → concatenação → `* + ? {}` → átomo) que monta a árvore da expressão. A árvore e a notação pós-fixa são exibidas antes da construção.
- **`thompson.py`** — construção de Thompson: cada nó da árvore vira um fragmento com um estado de início e um de fim, ligados por transições `ε`.
- **`conversao.py`** — construção de subconjuntos: cada estado `Di` do AFD representa um conjunto de estados do AFND (com fecho-ε). Só os conjuntos alcançáveis são criados, e a legenda `D1 = {q1, q2, ...}` acompanha o resultado.
- **`minimizacao.py`** — algoritmo de Moore: remove os inalcançáveis, completa o AFD com um estado morto `∅`, separa finais × não finais e refina os grupos a cada rodada pela "assinatura" de cada estado (em que grupo cai com cada símbolo). O grupo do estado morto é removido do resultado.

### Vitrine: a regex das placas

A regex `[A-Z]{3}(-?[0-9]{4}|[0-9][A-Z][0-9]{2})` gera um autômato que aceita e rejeita exatamente os mesmos casos do autômato de placas feito à mão (teste `test_vitrine_placas_igual_ao_automato_feito_a_mao`).

| AFD mínimo das placas |
|:---:|
| ![Placas](docs/img/placas_minimo.png) |

### Testes

A suíte em `tests/` (com `pytest`) compara os autômatos gerados com o `re.fullmatch` do Python em todas as cadeias curtas (alfabetos pequenos) ou em cadeias aleatórias, e confere que AFD e AFD mínimo aceitam o mesmo que o autômato original, inclusive para os 4 exemplos prontos.

---

## Estrutura do Repositório

```text
regex-automatos/
├── README.md
├── LICENSE
├── requirements.txt
├── requirements-dev.txt                 # pytest (desenvolvimento)
├── .gitignore
├── main.py                              # Ponto de entrada CLI (menu interativo e testes)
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
        ├── visualizacao.py              # Grafos Graphviz, árvore, simulação e passos
        ├── exemplos.py                  # 4 exemplos prontos e suíte de testes
        ├── regex.py                     # Parser de regex (árvore, pós-fixa, alfabeto)
        ├── thompson.py                  # Regex → AFND-ε
        ├── conversao.py                 # AFND-ε → AFD (subconjuntos)
        ├── minimizacao.py               # AFD → AFD mínimo (Moore)
        ├── passos.py                    # Estrutura dos passos exibidos
        └── pipeline.py                  # Encadeia regex → AFD mínimo
tests/                                   # Testes com pytest
docs/img/                                # Imagens usadas neste README
```

---

## Como Executar

1. **Clone o repositório:**
   ```bash
   git clone https://github.com/Guilher38330/regex-automatos.git
   cd regex-automatos
   ```

2. **(Opcional) Instale o suporte a geração de imagens com Graphviz:**
   ```bash
   pip install -r requirements.txt
   ```
   > **Nota:** O simulador funciona integralmente no terminal mesmo sem `graphviz` instalado. Caso tenha o pacote Python `graphviz` e o binário `dot` instalados no sistema, os grafos e árvores de execução serão salvos automaticamente em PNG na pasta `saidas/`.

3. **Execute a suíte de testes automatizados:**
   ```bash
   python3 main.py --test
   ```

4. **Inicie o simulador interativo no terminal:**
   ```bash
   python3 main.py
   ```

5. **Gere os autômatos de uma regex direto pela linha de comando:**
   ```bash
   python3 main.py --regex "a(b|c)*"
   python3 main.py --regex "a.c" --alfabeto "a-z"           # alfabeto para '.' e '[^...]'
   python3 main.py --regex "a(b|c)*" --saida docs/img/abc   # nome dos PNGs gerados
   ```
   No menu interativo, as opções **8** (criar autômato a partir de regex), **9** (converter o autômato atual para AFD) e **10** (minimizar o AFD atual) fazem o mesmo passo a passo.

6. **Rode a suíte de testes com pytest:**
   ```bash
   pip install -r requirements-dev.txt
   python3 -m pytest
   ```

7. **(Opcional) Regere os arquivos JSON de exemplo:**
   ```bash
   python3 main.py --gerar-exemplos
   ```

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
Autor: **Guilherme José Weis** (2026).
