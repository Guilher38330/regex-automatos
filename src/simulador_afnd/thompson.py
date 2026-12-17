# Construção de Thompson: árvore da regex -> AFND-ε
#
# Cada nó da árvore vira um "fragmento" com um estado de início e um de fim.
# Percorro a árvore em pós-ordem (filhos antes do pai), então cada passo
# junta fragmentos que já existem.

from .nucleo import EPSILON, Automato
from .passos import Passo
from .regex import (
    Concat,
    Conjunto,
    Estrela,
    Mais,
    Opcional,
    Simbolo,
    Uniao,
    Vazio,
    _compactar,
)


class _Construtor:

    def __init__(self):
        self.contador = 0
        self.estados = []
        self.transicoes = []  # (origem, símbolo, destino) na ordem de criação
        self.passos = []

    def novo_estado(self):
        nome = f"q{self.contador}"
        self.contador += 1
        self.estados.append(nome)
        return nome

    def ligar(self, origem, simbolo, destino, linhas):
        self.transicoes.append((origem, simbolo, destino))
        linhas.append(f"{origem} --{simbolo}--> {destino}")

    def registrar(self, titulo, inicio, fim, linhas):
        self.passos.append(Passo(titulo, [f"fragmento: {inicio} → {fim}"] + linhas))
        return inicio, fim

    def construir(self, no):
        linhas = []

        if isinstance(no, Simbolo):
            i, f = self.novo_estado(), self.novo_estado()
            self.ligar(i, no.c, f, linhas)
            return self.registrar(f"'{no.c}'", i, f, linhas)

        if isinstance(no, Conjunto):
            i, f = self.novo_estado(), self.novo_estado()
            for c in sorted(no.simbolos):
                self.transicoes.append((i, c, f))
            rotulo = "[" + _compactar(no.simbolos) + "]"
            linhas.append(f"{i} --{rotulo}--> {f}  ({len(no.simbolos)} símbolos)")
            return self.registrar(rotulo, i, f, linhas)

        if isinstance(no, Vazio):
            i, f = self.novo_estado(), self.novo_estado()
            self.ligar(i, EPSILON, f, linhas)
            return self.registrar(EPSILON, i, f, linhas)

        if isinstance(no, Concat):
            # concatenação não cria estados: liga o fim da esquerda no início da direita
            ei, ef = self.construir(no.esq)
            di, df = self.construir(no.dir)
            self.ligar(ef, EPSILON, di, linhas)
            return self.registrar("· (concatenação)", ei, df, linhas)

        if isinstance(no, Uniao):
            ei, ef = self.construir(no.esq)
            di, df = self.construir(no.dir)
            i, f = self.novo_estado(), self.novo_estado()
            self.ligar(i, EPSILON, ei, linhas)
            self.ligar(i, EPSILON, di, linhas)
            self.ligar(ef, EPSILON, f, linhas)
            self.ligar(df, EPSILON, f, linhas)
            return self.registrar("| (união)", i, f, linhas)

        # Estrela, Mais e Opcional têm um filho só
        fi, ff = self.construir(no.filho)
        i, f = self.novo_estado(), self.novo_estado()
        self.ligar(i, EPSILON, fi, linhas)
        self.ligar(ff, EPSILON, f, linhas)
        if isinstance(no, (Estrela, Mais)):
            self.ligar(ff, EPSILON, fi, linhas)  # volta para repetir
        if isinstance(no, (Estrela, Opcional)):
            self.ligar(i, EPSILON, f, linhas)  # pula (zero vezes)
        titulo = {Estrela: "* (fecho de Kleene)", Mais: "+ (uma ou mais)", Opcional: "? (opcional)"}[type(no)]
        return self.registrar(titulo, i, f, linhas)


# devolve (AFND-ε, passos)
def regex_para_afnd(arvore, alfabeto):
    construtor = _Construtor()
    inicio, fim = construtor.construir(arvore)

    automato = Automato(alfabeto, construtor.estados, inicio, [fim])
    for origem, simbolo, destino in construtor.transicoes:
        automato.adicionar_transicao(origem, simbolo, destino)

    total = sum(len(d) for d in automato.transicoes.values())
    construtor.passos.append(Passo("Resultado", [
        f"AFND-ε com {len(automato.estados)} estados e {total} transições",
        f"inicial: {inicio}   final: {fim}",
    ]))
    return automato, construtor.passos
