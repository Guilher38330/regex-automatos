# Leitura de expressões regulares (parser recursivo descendente)
#
# A regex vira uma árvore (AST). Depois o Thompson percorre essa árvore
# para montar o AFND-ε. Não uso o módulo re em nenhum momento.

from dataclasses import dataclass

from .nucleo import EPSILON
from .passos import compactar
from .persistencia import expandir_simbolos

# alfabeto usado quando a regex tem '.' ou '[^...]' e ninguém informou outro
ALFABETO_PADRAO = "a-z, A-Z, 0-9"

# maior número aceito em {n,m}, para o autômato não explodir
LIMITE_REPETICAO = 100


class ErroRegex(Exception):

    def __init__(self, mensagem, posicao):
        super().__init__(f"{mensagem} (posição {posicao})")
        self.mensagem = mensagem
        self.posicao = posicao

    # mostra a regex com um ^ embaixo de onde está o erro
    def apontar(self, regex):
        return regex + "\n" + " " * self.posicao + "^ " + self.mensagem


# alfabeto informado para '.' / '[^...]' com itens que não são um caractere só
class ErroAlfabeto(ValueError):
    pass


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


# nó temporário para '.' e '[^...]': só vira Conjunto quando o alfabeto final
# é conhecido, por isso nunca sai de analisar()
@dataclass(frozen=True)
class _Qualquer:
    excluidos: frozenset
    posicao: int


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

    # posfixo := atomo ('*' | '+' | '?' | '{n,m}')*
    def posfixo(self):
        arvore = self.atomo()
        while self.atual() is not None and self.atual() in POSFIXOS + "{":
            if self.atual() == "{":
                n, m = self.repeticao()
                arvore = _repetir(arvore, n, m)
                self.recusar_preguicoso()
                continue
            operador = self.atual()
            self.pos += 1
            self.recusar_preguicoso()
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

        if c in POSFIXOS + "{":
            raise ErroRegex(f"'{c}' sem nada antes para repetir", inicio)

        if c == "(":
            self.pos += 1
            dentro = self.uniao()
            if self.atual() != ")":
                raise ErroRegex("'(' não foi fechado", inicio)
            self.pos += 1
            return dentro

        if c == "[":
            return self.classe()

        if c == ".":
            self.pos += 1
            return _Qualquer(frozenset(), inicio)

        if c in "^$":
            raise ErroRegex(
                f"'{c}' (âncora) não é suportado: a cadeia inteira já precisa casar; use \\{c} para o caractere",
                inicio,
            )

        return Simbolo(self.literal())

    # no Python, '?' depois de um quantificador o deixa "preguiçoso"; aqui isso não existe
    def recusar_preguicoso(self):
        if self.atual() == "?":
            raise ErroRegex("quantificador preguiçoso ('+?', '*?', '??') não é suportado", self.pos)

    # lê {n}, {n,} ou {n,m}; devolve (n, m) com m = None quando não tem limite
    def repeticao(self):
        inicio = self.pos
        fim = self.regex.find("}", inicio)
        if fim == -1:
            raise ErroRegex("'{' não foi fechado", inicio)
        conteudo = self.regex[inicio + 1:fim]
        partes = conteudo.split(",")
        def numero(texto):
            return texto.isascii() and texto.isdigit()

        if len(partes) > 2 or not numero(partes[0]) or (len(partes) == 2 and partes[1] != "" and not numero(partes[1])):
            raise ErroRegex("repetição malformada, use {n}, {n,} ou {n,m}", inicio)
        n = int(partes[0])
        if len(partes) == 1:
            m = n
        elif partes[1] == "":
            m = None
        else:
            m = int(partes[1])
        if n > LIMITE_REPETICAO or (m is not None and m > LIMITE_REPETICAO):
            raise ErroRegex(f"repetição acima do limite de {LIMITE_REPETICAO}", inicio)
        if m is not None and m < n:
            raise ErroRegex(f"repetição com máximo menor que o mínimo ({{{n},{m}}})", inicio)
        self.pos = fim + 1
        return n, m

    # lê um caractere literal (tratando o escape \x) e avança
    def literal(self):
        c = self.atual()
        inicio = self.pos
        if c == "\\":
            if self.pos + 1 >= len(self.regex):
                raise ErroRegex("'\\' no fim da regex, sem nada para escapar", inicio)
            c = self.regex[self.pos + 1]
            if c.isascii() and c.isalnum():
                dica = {"d": " (use [0-9])", "w": " (use [a-zA-Z0-9_])", "s": " (use um espaço)"}.get(c, "")
                raise ErroRegex(f"'\\{c}' não é suportado{dica}", inicio)
            self.pos += 2
        else:
            self.pos += 1
        if c == EPSILON:
            raise ErroRegex(f"o símbolo '{EPSILON}' é reservado para a transição vazia", inicio)
        return c

    # classe := '[' '^'? itens ']'   (']' logo no começo é literal, '-' nas pontas também)
    def classe(self):
        inicio = self.pos
        self.pos += 1
        negada = False
        if self.atual() == "^":
            negada = True
            self.pos += 1

        simbolos = set()
        primeiro = True
        while True:
            c = self.atual()
            if c is None:
                raise ErroRegex("'[' não foi fechado", inicio)
            if c == "]" and not primeiro:
                self.pos += 1
                break
            primeiro = False

            pos_c = self.pos
            a = self.literal()
            # faixa a-b (o '-' antes do ']' é literal)
            if (self.atual() == "-" and self.pos + 1 < len(self.regex)
                    and self.regex[self.pos + 1] != "]"):
                self.pos += 1
                b = self.literal()
                if ord(a) > ord(b):
                    raise ErroRegex(f"faixa invertida '{a}-{b}'", pos_c)
                for codigo in range(ord(a), ord(b) + 1):
                    simbolos.add(chr(codigo))
            else:
                simbolos.add(a)

        if negada:
            return _Qualquer(frozenset(simbolos), inicio)
        return Conjunto(frozenset(simbolos))


# reescreve x{n,m} só com concatenação, '*' e '?':
# a{2,4} -> aa(a(a)?)?   a{2,} -> aaa*   a{0} -> ε
def _repetir(no, n, m):
    partes = [no] * n
    if m is None:
        partes.append(Estrela(no))
    else:
        opcional = None
        for _ in range(m - n):
            opcional = Opcional(no if opcional is None else Concat(no, opcional))
        if opcional is not None:
            partes.append(opcional)
    if len(partes) == 0:
        return Vazio()
    arvore = partes[0]
    for parte in partes[1:]:
        arvore = Concat(arvore, parte)
    return arvore


# junta todos os símbolos que aparecem na árvore
def _coletar_simbolos(no, simbolos):
    if isinstance(no, Simbolo):
        simbolos.add(no.c)
    elif isinstance(no, Conjunto):
        simbolos.update(no.simbolos)
    elif isinstance(no, _Qualquer):
        simbolos.update(no.excluidos)
    elif isinstance(no, (Concat, Uniao)):
        _coletar_simbolos(no.esq, simbolos)
        _coletar_simbolos(no.dir, simbolos)
    elif isinstance(no, (Estrela, Mais, Opcional)):
        _coletar_simbolos(no.filho, simbolos)
    return simbolos


# troca os nós '.' e '[^...]' por Conjunto, agora que o alfabeto é conhecido
def _resolver(no, alfabeto):
    if isinstance(no, _Qualquer):
        simbolos = frozenset(alfabeto) - no.excluidos
        if len(simbolos) == 0:
            raise ErroRegex("a classe negada não deixa nenhum símbolo do alfabeto", no.posicao)
        return Conjunto(simbolos)
    if isinstance(no, Concat):
        return Concat(_resolver(no.esq, alfabeto), _resolver(no.dir, alfabeto))
    if isinstance(no, Uniao):
        return Uniao(_resolver(no.esq, alfabeto), _resolver(no.dir, alfabeto))
    if isinstance(no, (Estrela, Mais, Opcional)):
        return type(no)(_resolver(no.filho, alfabeto))
    return no


# True se a regex tem '.' (fora de classe, sem escape) ou '[^'
def precisa_alfabeto(regex):
    i = 0
    while i < len(regex):
        c = regex[i]
        if c == "\\":
            i += 2
            continue
        if c == ".":
            return True
        if c == "[":
            if regex[i + 1:i + 2] == "^":
                return True
            # pulo o conteúdo da classe (']' logo no começo é literal)
            i += 1
            primeiro = True
            while i < len(regex) and (regex[i] != "]" or primeiro):
                if regex[i] == "\\":
                    i += 1
                primeiro = False
                i += 1
        i += 1
    return False


# devolve (árvore, alfabeto em ordem)
# o alfabeto informado só é usado quando a regex tem '.' ou '[^...]'
def analisar(regex, alfabeto=None):
    try:
        arvore = _Parser(regex).analisar()
        simbolos = _coletar_simbolos(arvore, set())
        if precisa_alfabeto(regex):
            if alfabeto is None:
                alfabeto = expandir_simbolos(ALFABETO_PADRAO)
            validar_alfabeto(alfabeto)
            simbolos = simbolos | set(alfabeto)
            arvore = _resolver(arvore, simbolos)
    except RecursionError:
        raise ErroRegex("a regex é grande demais para ser analisada", 0) from None
    return arvore, sorted(simbolos)


# cada item do alfabeto precisa ser um caractere só, e nunca ε
def validar_alfabeto(alfabeto):
    for item in alfabeto:
        if item == EPSILON:
            raise ErroAlfabeto(f"o alfabeto não pode conter '{EPSILON}'")
        if len(item) != 1:
            raise ErroAlfabeto(
                f"item '{item}' do alfabeto tem mais de um caractere; "
                "separe os símbolos por vírgula (ex.: 0, 1) ou use faixas (ex.: 0-9)"
            )


# ---------------------------------------------------------------------------
# Exibição
# ---------------------------------------------------------------------------

_compactar = compactar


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
