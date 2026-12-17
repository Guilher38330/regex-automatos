# Leitura de expressões regulares (parser recursivo descendente)
#
# A regex vira uma árvore (AST). Depois o Thompson percorre essa árvore
# para montar o AFND-ε. Não uso o módulo re em nenhum momento.

from dataclasses import dataclass

from .nucleo import EPSILON


class ErroRegex(Exception):

    def __init__(self, mensagem, posicao):
        super().__init__(f"{mensagem} (posição {posicao})")
        self.mensagem = mensagem
        self.posicao = posicao

    # mostra a regex com um ^ embaixo de onde está o erro
    def apontar(self, regex):
        return regex + "\n" + " " * self.posicao + "^ " + self.mensagem


# ---------------------------------------------------------------------------
# Nós da árvore
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Simbolo:
    c: str


@dataclass(frozen=True)
class Conjunto:
    simbolos: frozenset


@dataclass(frozen=True)
class Vazio:
    pass


@dataclass(frozen=True)
class Concat:
    esq: object
    dir: object


@dataclass(frozen=True)
class Uniao:
    esq: object
    dir: object


@dataclass(frozen=True)
class Estrela:
    filho: object


@dataclass(frozen=True)
class Mais:
    filho: object


@dataclass(frozen=True)
class Opcional:
    filho: object


# ---------------------------------------------------------------------------
# Parser
# ---------------------------------------------------------------------------

POSFIXOS = "*+?"


class _Parser:

    def __init__(self, regex):
        self.regex = regex
        self.pos = 0

    def atual(self):
        if self.pos < len(self.regex):
            return self.regex[self.pos]
        return None

    def analisar(self):
        arvore = self.uniao()
        if self.atual() is not None:
            # só sobra algo aqui se for um ')' sem '(' correspondente
            raise ErroRegex("')' sem '(' correspondente", self.pos)
        return arvore

    # uniao := concatenacao ('|' concatenacao)*
    def uniao(self):
        arvore = self.concatenacao()
        while self.atual() == "|":
            self.pos += 1
            arvore = Uniao(arvore, self.concatenacao())
        return arvore

    # concatenacao := posfixo*   (vazia vira ε)
    def concatenacao(self):
        partes = []
        while self.atual() is not None and self.atual() not in "|)":
            partes.append(self.posfixo())
        if len(partes) == 0:
            return Vazio()
        arvore = partes[0]
        for parte in partes[1:]:
            arvore = Concat(arvore, parte)
        return arvore

    # posfixo := atomo ('*' | '+' | '?')*
    def posfixo(self):
        arvore = self.atomo()
        while self.atual() is not None and self.atual() in POSFIXOS:
            operador = self.atual()
            self.pos += 1
            if operador == "*":
                arvore = Estrela(arvore)
            elif operador == "+":
                arvore = Mais(arvore)
            else:
                arvore = Opcional(arvore)
        return arvore

    def atomo(self):
        c = self.atual()
        inicio = self.pos

        if c in POSFIXOS:
            raise ErroRegex(f"'{c}' sem nada antes para repetir", inicio)

        if c == "(":
            self.pos += 1
            dentro = self.uniao()
            if self.atual() != ")":
                raise ErroRegex("'(' não foi fechado", inicio)
            self.pos += 1
            return dentro

        if c == EPSILON:
            raise ErroRegex(f"o símbolo '{EPSILON}' é reservado para a transição vazia", inicio)

        self.pos += 1
        return Simbolo(c)


# junta todos os símbolos que aparecem na árvore
def _coletar_simbolos(no, simbolos):
    if isinstance(no, Simbolo):
        simbolos.add(no.c)
    elif isinstance(no, Conjunto):
        simbolos.update(no.simbolos)
    elif isinstance(no, (Concat, Uniao)):
        _coletar_simbolos(no.esq, simbolos)
        _coletar_simbolos(no.dir, simbolos)
    elif isinstance(no, (Estrela, Mais, Opcional)):
        _coletar_simbolos(no.filho, simbolos)
    return simbolos


# devolve (árvore, alfabeto em ordem)
def analisar(regex, alfabeto=None):
    arvore = _Parser(regex).analisar()
    return arvore, sorted(_coletar_simbolos(arvore, set()))


# ---------------------------------------------------------------------------
# Exibição
# ---------------------------------------------------------------------------

# agrupa símbolos consecutivos em faixas: a, b, c, d -> a-d
def _compactar(simbolos):
    ordenados = sorted(simbolos)
    grupos = []
    i = 0
    while i < len(ordenados):
        j = i
        while j + 1 < len(ordenados) and ord(ordenados[j + 1]) == ord(ordenados[j]) + 1:
            j += 1
        if j - i >= 2:
            grupos.append(f"{ordenados[i]}-{ordenados[j]}")
        else:
            grupos.extend(ordenados[i:j + 1])
        i = j + 1
    return "".join(grupos)


def _rotulo(no):
    if isinstance(no, Simbolo):
        return repr(no.c)
    if isinstance(no, Conjunto):
        return "[" + _compactar(no.simbolos) + "]"
    if isinstance(no, Vazio):
        return EPSILON
    return type(no).__name__


# árvore em texto, um nó por linha, indentado por nível
def arvore_para_texto(no, nivel=0):
    nome = type(no).__name__
    if isinstance(no, (Simbolo, Conjunto)):
        linha = "  " * nivel + nome + " " + _rotulo(no)
    else:
        linha = "  " * nivel + nome
    linhas = [linha]
    if isinstance(no, (Concat, Uniao)):
        linhas.append(arvore_para_texto(no.esq, nivel + 1))
        linhas.append(arvore_para_texto(no.dir, nivel + 1))
    elif isinstance(no, (Estrela, Mais, Opcional)):
        linhas.append(arvore_para_texto(no.filho, nivel + 1))
    return "\n".join(linhas)


# notação pós-fixa: a(b|c)* -> "a b c | * ·"
def _tokens_posfixa(no, tokens):
    if isinstance(no, Simbolo):
        tokens.append(no.c)
    elif isinstance(no, Conjunto):
        tokens.append(_rotulo(no))
    elif isinstance(no, Vazio):
        tokens.append(EPSILON)
    elif isinstance(no, (Concat, Uniao)):
        _tokens_posfixa(no.esq, tokens)
        _tokens_posfixa(no.dir, tokens)
        tokens.append("·" if isinstance(no, Concat) else "|")
    else:
        _tokens_posfixa(no.filho, tokens)
        tokens.append({Estrela: "*", Mais: "+", Opcional: "?"}[type(no)])
    return tokens


def arvore_para_posfixa(no):
    return " ".join(_tokens_posfixa(no, []))
