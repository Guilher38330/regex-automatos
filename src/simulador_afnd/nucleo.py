EPSILON = "ε"  # usei esse símbolo para a transição vazia

# acima disso o simulador junta ramos que terminam no mesmo estado
# (os autômatos gerados por regex têm muitas transições ε e os ramos explodem)
LIMITE_RAMOS = 200


# aviso interno de que a expansão passou do limite de ramos
class _RamosDemais(Exception):
    pass


class Automato:

    def __init__(self, alfabeto, estados, estado_inicial, estados_finais):
        self.alfabeto = set(alfabeto)
        self.estados = set(estados)
        self.estado_inicial = estado_inicial
        self.estados_finais = set(estados_finais)

        # as transições ficam em um dicionário, a chave é (estado, símbolo)
        # e o valor é um conjunto, porque no AFND pode ir para mais de um estado
        # exemplo: {("q0", "a"): {"q0", "q1"}}
        self.transicoes = {}

    def adicionar_transicao(self, origem, simbolo, destino):
        chave = (origem, simbolo)
        if chave not in self.transicoes:
            self.transicoes[chave] = set()
        self.transicoes[chave].add(destino)

    # devolve para onde o estado vai lendo o símbolo
    def destinos(self, estado, simbolo):
        chave = (estado, simbolo)
        if chave in self.transicoes:
            return self.transicoes[chave]
        return set()  # não tem transição

    # fecho-ε: todos os estados que consigo chegar só com transição vazia
    # (os próprios estados também entram)
    def fecho_epsilon(self, estados):
        fecho = set(estados)
        pendentes = list(estados)

        while len(pendentes) > 0:
            atual = pendentes.pop()
            for destino in self.destinos(atual, EPSILON):
                # sem esse if o programa travava quando tinha ciclo de ε
                if destino not in fecho:
                    fecho.add(destino)
                    pendentes.append(destino)

        return fecho


class Simulador:

    def __init__(self, automato, entrada):
        self.automato = automato
        self.entrada = entrada
        self.reiniciar()

    def reiniciar(self):
        self.posicao = 0  # quantos símbolos já li

        # cada ramo é um caminho possível, guardado como lista de (símbolo, estado)
        # no começo o símbolo fica "" porque ainda não li nada
        caminho_inicial = [("", self.automato.estado_inicial)]
        self.ramos_ativos = self.expandir_todos([caminho_inicial])

        # os ramos que morrem eu guardo também, para aparecer na árvore
        self.ramos_mortos = []

        self.historico = [self.estados_atuais()]

    # pega um caminho e devolve ele junto com os caminhos que continuam por ε
    # vistos_globais: estados já alcançados por outro ramo neste passo (modo econômico)
    # limite: se passar disso, desisto e aviso com _RamosDemais
    def expandir_epsilon(self, caminho, vistos_globais=None, limite=None):
        resultado = [caminho]

        # guardo os estados já visitados para não ficar andando em círculo
        ultimo_estado = caminho[-1][1]
        fila = [(caminho, {ultimo_estado})]

        while len(fila) > 0:
            caminho_atual, visitados = fila.pop(0)
            estado = caminho_atual[-1][1]

            for destino in sorted(self.automato.destinos(estado, EPSILON)):
                if destino not in visitados:
                    if vistos_globais is not None:
                        if destino in vistos_globais:
                            continue
                        vistos_globais.add(destino)
                    novo_caminho = caminho_atual + [(EPSILON, destino)]
                    novos_visitados = visitados | {destino}
                    resultado.append(novo_caminho)
                    fila.append((novo_caminho, novos_visitados))
                    if limite is not None and len(resultado) > limite:
                        raise _RamosDemais()

        return resultado

    # expande por ε todos os caminhos de um passo.
    # Normalmente guardo todos os caminhos (para a árvore de execução). Se passar
    # de LIMITE_RAMOS, refaço guardando só o primeiro caminho que chega em cada
    # estado: os outros chegam no mesmo lugar, então o resultado não muda.
    # (sem isso, regexes como (a?|b?){16} geram milhões de caminhos)
    def expandir_todos(self, caminhos):
        resultado = []
        try:
            for caminho in caminhos:
                resultado.extend(self.expandir_epsilon(caminho, limite=LIMITE_RAMOS - len(resultado)))
            return resultado
        except _RamosDemais:
            pass

        vistos = set()
        resultado = []
        for caminho in caminhos:
            estado = caminho[-1][1]
            if estado in vistos:
                continue
            vistos.add(estado)
            resultado.extend(self.expandir_epsilon(caminho, vistos_globais=vistos))
        return resultado

    # estados em que o autômato pode estar agora (o último de cada ramo)
    def estados_atuais(self):
        estados = set()
        for ramo in self.ramos_ativos:
            estados.add(ramo[-1][1])
        return estados

    def entrada_lida(self):
        return self.entrada[:self.posicao]

    def entrada_restante(self):
        return self.entrada[self.posicao:]

    # termina quando acaba a entrada ou quando não sobra nenhum ramo
    def terminou(self):
        if self.posicao >= len(self.entrada):
            return True
        if len(self.ramos_ativos) == 0:
            return True
        return False

    # lê um símbolo e anda com todos os ramos de uma vez
    def passo(self):
        if self.terminou():
            return False

        simbolo = self.entrada[self.posicao]
        lidos = []  # caminhos que conseguiram ler o símbolo (antes do ε)

        for ramo in self.ramos_ativos:
            estado = ramo[-1][1]
            destinos = self.automato.destinos(estado, simbolo)

            if len(destinos) == 0:
                # não tem para onde ir, o ramo morre
                self.ramos_mortos.append(ramo)
            else:
                # aqui é o não determinismo: um ramo novo para cada destino
                for destino in sorted(destinos):
                    lidos.append(ramo + [(simbolo, destino)])

        self.ramos_ativos = self.expandir_todos(lidos)
        self.posicao = self.posicao + 1
        self.historico.append(self.estados_atuais())
        return True

    def executar_tudo(self):
        while not self.terminou():
            self.passo()
        return self.aceitou()

    # aceita se leu a entrada inteira e algum ramo parou em estado final
    def aceitou(self):
        if self.posicao < len(self.entrada):
            return False
        for estado in self.estados_atuais():
            if estado in self.automato.estados_finais:
                return True
        return False

    def resultado(self):
        if self.aceitou():
            return "ACEITA"
        return "REJEITADA"


# diz se o autômato aceita a cadeia, andando com o conjunto de estados
# (não guarda os caminhos, então é rápido mesmo com muitas transições ε)
def aceita(automato, cadeia):
    atuais = automato.fecho_epsilon({automato.estado_inicial})
    for simbolo in cadeia:
        proximos = set()
        for estado in atuais:
            proximos |= automato.destinos(estado, simbolo)
        atuais = automato.fecho_epsilon(proximos)
        if len(atuais) == 0:
            return False
    return len(atuais & automato.estados_finais) > 0


# deixa o caminho em texto para imprimir, fica assim: q0 --a--> q1 --ε--> q2
def formatar_caminho(caminho):
    texto = caminho[0][1]
    for simbolo, estado in caminho[1:]:
        texto = texto + " --" + simbolo + "--> " + estado
    return texto

