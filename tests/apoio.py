# geração de cadeias para comparar autômatos com o re.fullmatch
import itertools
import random

REGEXES_EQUIVALENCIA = [
    "a(b|c)*",
    "(a|b)*abb",
    "a+b?c{2,3}",
    "(ab|a)*",
    "()",
    "a{0}b",
    "[0-9]{2}",
    "(a*)*",
    "x(y|)z",
    r"[+-]?[0-9]+(\.[0-9]+)?([eE][+-]?[0-9]+)?",
    "[A-Z]{3}(-?[0-9]{4}|[0-9][A-Z][0-9]{2})",
]

# casos dos exemplos prontos que correspondem a cada regex
CASOS_EXEMPLOS = {
    r"[+-]?[0-9]+(\.[0-9]+)?([eE][+-]?[0-9]+)?": 0,
    "[A-Z]{3}(-?[0-9]{4}|[0-9][A-Z][0-9]{2})": 3,
}


def cadeias_para_testar(alfabeto, extras=()):
    cadeias = list(extras)
    if len(alfabeto) <= 4:
        for n in range(0, 7):
            for t in itertools.product(alfabeto, repeat=n):
                cadeias.append("".join(t))
    else:
        rnd = random.Random(42)
        for _ in range(300):
            n = rnd.randint(0, 10)
            cadeias.append("".join(rnd.choice(alfabeto) for _ in range(n)))
    return cadeias
