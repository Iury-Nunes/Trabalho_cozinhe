"""Catálogo local para duas pessoas. Cada base combina apenas com seu grupo."""

from collections import defaultdict
from csv import DictReader
from pathlib import Path
import re
from typing import NamedTuple

from despensa import BASE, chave, dias, normalizar
from receitas import RECEITAS


class Prato(NamedTuple):
    titulo: str
    minutos: int
    ingredientes: tuple
    preparo: str
    categorias: tuple
    busca: str


def prato(titulo, minutos, ingredientes, modo, *tags):
    categorias = list(tags)
    if minutos <= 20:
        categorias.append("Até 20 minutos")
    termos = [titulo]
    for n, _, _ in ingredientes:
        termos.extend([n, normalizar(n)])
    busca = chave(" ".join(termos))
    return Prato(titulo, minutos, tuple(ingredientes), modo, tuple(categorias), busca)


def g(nome, q):
    return nome, q, "g"


def ml(nome, q):
    return nome, q, "ml"


def un(nome, q):
    return nome, q, "un"


def combinar(bases, principais, extras):
    # Os preparos dos componentes acompanham cada variação. As quantidades já
    # consideram duas porções, inclusive nos recheios e acompanhamentos.
    for nome, tempo, tags, fixos, metodo in bases:
        for principal, ingredientes, passo in principais:
            for extra, complemento, final in extras:
                yield prato(
                    f"{nome} com {principal} e {extra}",
                    tempo,
                    [*fixos, *ingredientes, *complemento],
                    f"1. {passo}\n2. {final}\n3. {metodo}",
                    *tags,
                )


MANHA = "Café da manhã"
DOCE = "Sobremesas"
REF = "Almoço e jantar"
ECON = "Econômicas"
SOBRA = "Aproveitamento de sobras"
AIR = "Air fryer"
LANCHE = "Lanches"
FIT = "Fitness"
REG = "Regionais brasileiras"

recheios = [
    (
        "frango desfiado",
        [g("Frango cozido", 100)],
        "Desfie o frango já cozido e aqueça com uma colher de água até ficar bem quente.",
    ),
    (
        "atum",
        [g("Atum em conserva", 100)],
        "Escorra o atum e separe as lascas com um garfo.",
    ),
    (
        "ricota temperada",
        [g("Ricota", 100)],
        "Amasse a ricota e tempere com uma pitada de sal e pimenta.",
    ),
    (
        "carne moída",
        [g("Carne moída cozida", 110)],
        "Aqueça a carne já cozida, mexendo até soltar os grumos e ficar bem quente.",
    ),
    (
        "grão-de-bico",
        [g("Grão-de-bico cozido", 110)],
        "Escorra o grão-de-bico e amasse com uma colher de água e uma pitada de sal.",
    ),
    (
        "cogumelos",
        [g("Cogumelo", 140)],
        "Fatie os cogumelos e cozinhe em frigideira quente até dourarem e a água secar.",
    ),
]
extras = [
    ("milho", [g("Milho cozido", 50)], "Escorra o milho e misture ao recheio."),
    (
        "cenoura",
        [un("Cenoura", 1)],
        "Rale a cenoura fina, esprema o excesso de líquido e incorpore ao recheio.",
    ),
    (
        "azeitona",
        [g("Azeitona", 25)],
        "Pique as azeitonas sem caroço e junte ao recheio antes de acertar o sal.",
    ),
    (
        "espinafre",
        [g("Espinafre", 70)],
        "Murche o espinafre em panela tampada, escorra, pique e incorpore ao recheio.",
    ),
    (
        "tomate",
        [un("Tomate", 1)],
        "Retire as sementes do tomate, corte em cubos e junte ao recheio.",
    ),
]
bases_recheadas = [
    (
        "Tapioca",
        15,
        [MANHA, LANCHE],
        [g("Goma de tapioca hidratada", 140)],
        "Peneire metade da goma em uma frigideira quente. Quando o disco unir, recheie, dobre e aqueça por mais um minuto. Repita.",
    ),
    (
        "Crepioca",
        18,
        [MANHA, FIT],
        [un("Ovo", 2), g("Goma de tapioca hidratada", 60)],
        "Bata os ovos com a goma. Faça dois discos em frigideira antiaderente, virando para cozinhar os dois lados. Recheie e dobre.",
    ),
    (
        "Pão sírio tostado",
        15,
        [LANCHE],
        [un("Pão sírio", 2), g("Muçarela", 50)],
        "Abra os pães, coloque o recheio e o queijo ralado. Toste dos dois lados em frigideira tampada até derreter.",
    ),
    (
        "Pastel na air fryer",
        24,
        [AIR, LANCHE],
        [un("Disco de massa de pastel", 4), ml("Azeite", 5)],
        "Deixe o recheio sem líquido. Divida pelos discos, umedeça as bordas, feche com garfo e pincele azeite. Asse na air fryer a 180 °C por 10 a 14 minutos, virando na metade, até a massa dourar e cozinhar.",
    ),
    (
        "Batata recheada",
        40,
        [REF],
        [un("Batata", 2), g("Requeijão", 40)],
        "Cozinhe duas batatas grandes até ficarem macias. Abra uma cavidade, misture a polpa ao recheio e ao requeijão, preencha e gratine a 220 °C por 8 minutos.",
    ),
    (
        "Omelete dobrada",
        18,
        [MANHA, REF],
        [un("Ovo", 4), ml("Azeite", 5)],
        "Bata os ovos com sal e divida em duas porções. Cozinhe cada uma no azeite em fogo baixo até firmar totalmente. Espalhe o recheio e dobre ao meio.",
    ),
    (
        "Cuscuz de frigideira",
        25,
        [MANHA, ECON],
        [g("Flocão de milho", 120), g("Manteiga", 10)],
        "Hidrate o flocão com 80 ml de água e sal por 10 minutos. Pressione metade na frigideira untada, distribua o recheio e cubra com o restante. Tampe e cozinhe em fogo baixo por 5 minutos de cada lado.",
    ),
]

legumes = [
    (
        "abobrinha",
        [un("Abobrinha", 1)],
        "Corte a abobrinha em meias-luas e doure em frigideira antiaderente bem quente por 5 minutos.",
    ),
    (
        "brócolis",
        [g("Brócolis", 160)],
        "Separe os floretes de brócolis, cozinhe no vapor por 5 minutos e pique grosseiramente.",
    ),
    (
        "abóbora",
        [g("Abóbora", 180)],
        "Descasque e corte a abóbora em cubos pequenos. Cozinhe no vapor por 10 minutos ou até amaciar.",
    ),
    (
        "berinjela",
        [un("Berinjela", 1)],
        "Corte a berinjela em cubos, tempere com sal e cozinhe com um pouco de água até ficar macia. Deixe secar.",
    ),
    (
        "vagem",
        [g("Vagem", 140)],
        "Retire as pontas da vagem, corte em pedaços e cozinhe em água por 6 minutos ou até ficar macia. Escorra.",
    ),
    (
        "couve-flor",
        [g("Couve-flor", 160)],
        "Separe a couve-flor em floretes pequenos e cozinhe no vapor por 7 minutos ou até ficar macia.",
    ),
]
molhos = [
    (
        "alho dourado",
        [g("Alho", 8), ml("Azeite", 15)],
        "Doure o alho laminado no azeite em fogo baixo. Envolva os legumes nesse tempero.",
    ),
    (
        "pesto de manjericão",
        [g("Manjericão", 15), ml("Azeite", 25), g("Castanha-de-caju", 20)],
        "Triture as folhas de manjericão com azeite, castanhas e uma pitada de sal. Misture aos legumes.",
    ),
    (
        "molho de tomate",
        [ml("Molho de tomate", 130)],
        "Aqueça o molho de tomate com os legumes por 3 minutos e ajuste o sal.",
    ),
    (
        "creme de queijo",
        [g("Requeijão", 60), ml("Leite", 40)],
        "Dissolva o requeijão no leite morno em fogo baixo. Junte os legumes e mexa até encorpar.",
    ),
    (
        "coco e curry",
        [ml("Leite de coco", 100), g("Curry", 3)],
        "Misture o curry ao leite de coco. Cozinhe com os legumes em fogo baixo por 4 minutos.",
    ),
]
bases_quentes = [
    (
        "Penne",
        28,
        [REF],
        [g("Penne", 180)],
        "Cozinhe o penne em água salgada pelo tempo da embalagem. Escorra, misture aos legumes com duas colheres da água do cozimento e sirva.",
    ),
    (
        "Polenta cremosa",
        35,
        [REF, ECON],
        [g("Fubá", 100)],
        "Dissolva o fubá em 500 ml de água fria. Cozinhe com sal, mexendo até engrossar e cozinhar por completo. Distribua os legumes por cima.",
    ),
    (
        "Arroz de forno",
        32,
        [REF, SOBRA],
        [g("Arroz cozido", 300), g("Muçarela", 70)],
        "Solte o arroz já cozido, misture aos legumes e coloque em uma travessa. Cubra com queijo e leve a 200 °C por 15 a 20 minutos, até aquecer por completo e gratinar.",
    ),
    (
        "Nhoque",
        22,
        [REF],
        [g("Nhoque", 350)],
        "Cozinhe o nhoque em água fervente conforme a embalagem, retire com escumadeira e envolva delicadamente nos legumes temperados.",
    ),
    (
        "Quinoa morna",
        32,
        [REF, FIT],
        [g("Quinoa", 130)],
        "Enxágue a quinoa e cozinhe com 300 ml de água e sal por cerca de 15 minutos. Descanse 5 minutos, solte com garfo e junte os legumes.",
    ),
    (
        "Escondidinho de mandioca",
        35,
        [REF, SOBRA],
        [g("Mandioca cozida", 360), g("Manteiga", 15)],
        "Aqueça e amasse a mandioca sem o fio central, com manteiga e um pouco de água quente. Coloque os legumes numa travessa, cubra com o purê e asse a 210 °C até dourar e aquecer o centro.",
    ),
    (
        "Cuscuz marroquino",
        20,
        [REF],
        [g("Cuscuz marroquino", 140)],
        "Hidrate o cuscuz com 160 ml de água fervente e sal por 5 minutos, tampado. Solte com um garfo e misture aos legumes ainda quentes.",
    ),
]

graos = [
    (
        "lentilha",
        [g("Lentilha cozida", 140)],
        "Escorra a lentilha já cozida e firme, sem amassar.",
    ),
    (
        "feijão-fradinho",
        [g("Feijão-fradinho cozido", 140)],
        "Escorra o feijão-fradinho cozido e solte os grãos com garfo.",
    ),
    (
        "grão-de-bico",
        [g("Grão-de-bico cozido", 140)],
        "Escorra o grão-de-bico e amasse levemente metade dos grãos.",
    ),
    (
        "feijão-branco",
        [g("Feijão-branco cozido", 140)],
        "Passe o feijão-branco já cozido por uma peneira e deixe escorrer.",
    ),
    (
        "ervilha",
        [g("Ervilha cozida", 130)],
        "Escorra a ervilha cozida e amasse uma pequena parte para dar liga.",
    ),
    (
        "soja",
        [g("Soja cozida", 140)],
        "Escorra os grãos de soja já cozidos e macios e reserve.",
    ),
]
vinagretes = [
    (
        "pepino e limão",
        [un("Pepino", 1), un("Limão", 1)],
        "Pique o pepino sem sementes. Tempere com o suco do limão e incorpore aos grãos.",
    ),
    (
        "manga e hortelã",
        [un("Manga", 1), g("Hortelã", 5)],
        "Corte a polpa de uma manga pequena em cubos. Misture aos grãos com a hortelã picada.",
    ),
    (
        "tomate e cebola roxa",
        [un("Tomate", 1), g("Cebola roxa", 35)],
        "Pique tomate e cebola roxa bem miúdos e junte aos grãos com sal.",
    ),
    (
        "beterraba e salsa",
        [g("Beterraba cozida", 90), g("Salsa", 8)],
        "Corte a beterraba cozida em cubos e envolva nos grãos com a salsa picada.",
    ),
    (
        "pimentão e azeitona",
        [g("Pimentão", 70), g("Azeitona", 25)],
        "Corte o pimentão em tiras finas e as azeitonas sem caroço em rodelas. Misture aos grãos.",
    ),
]
bases_frias = [
    (
        "Salada de folhas",
        12,
        [FIT],
        [g("Alface", 90), ml("Azeite", 12)],
        "Rasgue as folhas higienizadas e secas. Cubra com os grãos temperados e regue com azeite na hora de servir.",
    ),
    (
        "Wrap integral",
        12,
        [LANCHE, FIT],
        [un("Tortilha integral", 2), g("Iogurte natural", 50)],
        "Aqueça brevemente as tortilhas, espalhe o iogurte, distribua os grãos escorridos no centro e enrole fechando as pontas.",
    ),
    (
        "Tabule de trigo",
        35,
        [REF],
        [g("Trigo para quibe", 90), ml("Azeite", 15)],
        "Cubra o trigo com água quente e hidrate conforme a embalagem. Escorra e esprema bem. Solte com azeite e misture aos grãos.",
    ),
    (
        "Salada de macarrão",
        25,
        [REF],
        [g("Macarrão", 150), ml("Azeite", 10)],
        "Cozinhe a massa em água com sal até ficar al dente. Escorra, resfrie e envolva com azeite e os grãos temperados.",
    ),
    (
        "Torradas",
        15,
        [SOBRA, LANCHE],
        [un("Pão", 2), g("Cream cheese", 50)],
        "Corte os pães ao meio, toste na frigideira, espalhe o cream cheese e cubra com a mistura bem escorrida.",
    ),
    (
        "Bowl de arroz integral",
        15,
        [SOBRA, FIT],
        [g("Arroz integral cozido", 240), g("Rúcula", 40)],
        "Reaqueça o arroz até ficar bem quente. Divida entre duas tigelas e disponha os grãos e a rúcula higienizada ao lado.",
    ),
]

proteinas = [
    (
        "frango",
        [g("Frango cozido", 150)],
        "Desfie o frango já cozido, aqueça bem com um pouco de água e deixe secar.",
    ),
    (
        "carne de panela",
        [g("Carne de panela cozida", 150)],
        "Retire o excesso de caldo da carne cozida, aqueça até ficar bem quente e desfie.",
    ),
    (
        "lentilha",
        [g("Lentilha cozida", 150)],
        "Escorra a lentilha, aqueça e amasse metade para dar textura.",
    ),
    (
        "tofu",
        [g("Tofu", 160)],
        "Seque o tofu, esmigalhe e doure em frigideira antiaderente por 6 minutos.",
    ),
    (
        "sardinha",
        [g("Sardinha em conserva", 120)],
        "Escorra a sardinha em conserva e separe em lascas pequenas.",
    ),
    (
        "pernil",
        [g("Pernil assado", 150)],
        "Retire a gordura aparente, desfie o pernil assado e reaqueça por completo.",
    ),
]
refogados = [
    (
        "couve",
        [g("Couve", 70), g("Alho", 5)],
        "Fatie a couve bem fina e refogue com alho picado e um fio de água. Junte ao ingrediente anterior.",
    ),
    (
        "alho-poró",
        [g("Alho-poró", 90)],
        "Lave o alho-poró entre as camadas, fatie e cozinhe até amaciar. Misture ao ingrediente anterior.",
    ),
    (
        "cebola dourada",
        [un("Cebola", 1)],
        "Fatie a cebola e doure em frigideira, pingando água até amaciar. Junte ao ingrediente anterior.",
    ),
    (
        "ervilha",
        [g("Ervilha cozida", 80)],
        "Escorra as ervilhas e aqueça com o ingrediente anterior. Amasse de leve para misturar.",
    ),
    (
        "pimentão vermelho",
        [g("Pimentão vermelho", 80)],
        "Pique o pimentão sem sementes e salteie até amaciar. Acrescente o ingrediente anterior e ajuste o sal.",
    ),
]
bases_sobras = [
    (
        "Bolinho de arroz na air fryer",
        35,
        [AIR, SOBRA],
        [g("Arroz cozido", 200), un("Ovo", 1), g("Farinha de trigo", 40)],
        "Amasse o arroz e misture com o ovo, a farinha e o refogado picado. Modele oito bolinhos achatados. Asse na air fryer a 190 °C por 15 a 20 minutos, virando na metade, até dourar e cozinhar o centro.",
    ),
    (
        "Gratinado de batata na air fryer",
        30,
        [AIR, SOBRA],
        [g("Batata cozida", 300), g("Muçarela", 60)],
        "Em refratário adequado à air fryer, alterne batatas cozidas em rodelas e refogado. Cubra com queijo. Aqueça a 180 °C por 12 a 15 minutos até gratinar e aquecer por completo.",
    ),
    (
        "Farofa de mandioca",
        20,
        [ECON, SOBRA],
        [g("Farinha de mandioca", 110), g("Manteiga", 20)],
        "Derreta a manteiga, junte o refogado e polvilhe a farinha aos poucos. Mexa por 4 minutos em fogo baixo até ficar solta e tostada.",
    ),
    (
        "Caldo de feijão",
        25,
        [REF, SOBRA],
        [g("Feijão cozido", 300)],
        "Bata o feijão com 350 ml de água. Leve ao fogo, incorpore o refogado e mantenha em fervura branda por 8 minutos, mexendo até engrossar.",
    ),
    (
        "Torta de pão",
        35,
        [SOBRA, LANCHE],
        [un("Pão", 2), un("Ovo", 2), ml("Leite", 100)],
        "Corte o pão em cubos e distribua com o refogado em forma antiaderente. Cubra com os ovos batidos com leite e sal. Asse a 190 °C por cerca de 25 minutos até o centro ficar firme e totalmente cozido.",
    ),
    (
        "Mexido de arroz",
        20,
        [REF, SOBRA, ECON],
        [g("Arroz cozido", 260), un("Ovo", 2)],
        "Afaste o refogado para a borda de uma frigideira antiaderente. Cozinhe os ovos batidos no centro até firmarem. Misture o arroz e mexa até aquecer bem por inteiro.",
    ),
]
frutas = [
    (
        "banana",
        [un("Banana", 2)],
        "Descasque as bananas maduras e corte em rodelas finas.",
    ),
    (
        "morango",
        [g("Morango", 180)],
        "Higienize e seque os morangos, retire as folhas e corte em quartos.",
    ),
    (
        "manga",
        [un("Manga", 1)],
        "Descasque uma manga madura e corte a polpa em cubinhos.",
    ),
    (
        "maçã",
        [un("Maçã", 1)],
        "Retire o miolo da maçã, rale grosso e escorra o excesso de suco.",
    ),
    (
        "pera",
        [un("Pera", 1)],
        "Retire as sementes da pera madura e corte em fatias pequenas.",
    ),
    (
        "uva",
        [g("Uva sem semente", 150)],
        "Higienize as uvas e corte cada uma em quatro partes.",
    ),
]
coberturas = [
    (
        "coco",
        [g("Coco ralado", 20)],
        "Toste o coco em frigideira seca por 1 a 2 minutos, mexendo até ficar levemente dourado.",
    ),
    (
        "chocolate",
        [g("Chocolate meio amargo", 30)],
        "Pique o chocolate em lascas finas e reserve longe do calor.",
    ),
    (
        "castanha-de-caju",
        [g("Castanha-de-caju", 25)],
        "Pique as castanhas torradas em pedaços pequenos para dar crocância.",
    ),
    (
        "granola",
        [g("Granola", 35)],
        "Quebre os aglomerados maiores da granola e deixe para acrescentar ao servir.",
    ),
    (
        "pasta de amendoim",
        [g("Pasta de amendoim", 25)],
        "Misture a pasta com uma colher de água morna até ficar fluida para regar.",
    ),
]
bases_doces = [
    (
        "Taça de iogurte",
        10,
        [MANHA, FIT],
        [g("Iogurte natural", 300)],
        "Alterne camadas de iogurte e fruta em duas taças. Finalize com a cobertura.",
    ),
    (
        "Pudim de chia",
        250,
        [MANHA, DOCE],
        [g("Chia", 35), ml("Leite de coco", 250)],
        "Misture a chia com o leite de coco, aguarde 10 minutos e mexa novamente. Refrigere por 4 horas, mantendo a fruta refrigerada à parte. Sirva em dois potes com fruta e cobertura.",
    ),
    (
        "Aveia cremosa",
        15,
        [MANHA, ECON],
        [g("Aveia", 70), ml("Leite", 350)],
        "Cozinhe a aveia no leite em fogo baixo por 6 minutos, mexendo sempre. Distribua em duas tigelas, acrescente a fruta e termine com a cobertura.",
    ),
    (
        "Panqueca de aveia",
        20,
        [MANHA],
        [g("Aveia", 70), un("Ovo", 2), ml("Leite", 90)],
        "Bata a aveia com os ovos e o leite. Faça quatro panquecas pequenas em frigideira antiaderente, cozinhando bem dos dois lados. Sirva com a fruta e a cobertura.",
    ),
    (
        "Creme de baunilha",
        55,
        [DOCE],
        [
            ml("Leite", 300),
            g("Amido de milho", 20),
            g("Açúcar", 25),
            ml("Essência de baunilha", 3),
        ],
        "Dissolva o amido no leite frio, adicione o açúcar e cozinhe mexendo até ferver e engrossar. Junte a baunilha, divida em taças e gele por 40 minutos. Acrescente a fruta e a cobertura ao servir.",
    ),
    (
        "Tapioca doce",
        15,
        [MANHA, LANCHE],
        [g("Goma de tapioca hidratada", 130)],
        "Peneire metade da goma em frigideira quente. Quando unir, recheie com metade da fruta e da cobertura, dobre e repita com o restante.",
    ),
    (
        "Arroz-doce",
        30,
        [DOCE, SOBRA],
        [g("Arroz cozido", 180), ml("Leite", 300), g("Açúcar", 30)],
        "Use arroz cozido sem temperos. Aqueça com o leite e o açúcar em fogo baixo, mexendo por 15 minutos até ficar cremoso. Finalize com a fruta e a cobertura.",
    ),
]

regionais = [
    (
        "Arroz carreteiro",
        35,
        [
            g("Arroz", 150),
            g("Carne seca dessalgada e cozida", 150),
            un("Cebola", 1),
            ml("Óleo", 10),
        ],
        "Doure a cebola picada e a carne desfiada no óleo. Refogue o arroz, adicione 350 ml de água quente e cozinhe em fogo baixo até amaciar. Prove antes de salgar.",
    ),
    (
        "Sopa paraguaia",
        50,
        [
            g("Fubá", 120),
            g("Queijo meia cura", 100),
            un("Ovo", 2),
            ml("Leite", 200),
            un("Cebola", 1),
            g("Manteiga", 20),
        ],
        "Refogue a cebola fatiada na manteiga até amaciar. Deixe amornar e misture com ovos batidos, leite, fubá, sal e queijo em cubos. Asse em forma pequena untada a 180 °C por 30 a 40 minutos até dourar e firmar o centro. Corte em quadrados.",
    ),
    (
        "Baião de dois",
        25,
        [
            g("Feijão-verde cozido", 160),
            g("Arroz cozido", 220),
            g("Queijo coalho", 80),
            g("Manteiga de garrafa", 15),
            g("Coentro", 8),
        ],
        "Doure os cubos de queijo na manteiga e reserve. Aqueça o feijão com um pouco de caldo, junte o arroz e mexa até aquecer por inteiro. Volte o queijo e finalize com coentro.",
    ),
    (
        "Feijão tropeiro",
        25,
        [
            g("Feijão cozido", 220),
            un("Ovo", 2),
            g("Couve", 60),
            g("Farinha de mandioca", 70),
            g("Bacon", 60),
        ],
        "Frite o bacon em cubos até ficar cozido e crocante. Junte os ovos e mexa até firmar. Adicione a couve fatiada, o feijão escorrido e a farinha aos poucos, mexendo até aquecer e ficar solto.",
    ),
    (
        "Cuscuz nordestino com queijo coalho",
        30,
        [g("Flocão de milho", 150), g("Queijo coalho", 90), g("Manteiga", 15)],
        "Umedeça o flocão com 100 ml de água e sal e descanse por 10 minutos. Cozinhe na cuscuzeira por 12 minutos após surgir vapor. Doure o queijo em fatias e sirva com o cuscuz quente e a manteiga.",
    ),
    (
        "Chipa",
        35,
        [
            g("Polvilho doce", 150),
            g("Queijo meia cura", 120),
            un("Ovo", 1),
            g("Manteiga", 25),
            ml("Leite", 30),
        ],
        "Misture o polvilho com o queijo ralado, o ovo e a manteiga. Acrescente leite aos poucos até modelar. Forme pequenas ferraduras e asse a 200 °C por cerca de 20 minutos até dourar e cozinhar no centro.",
    ),
    (
        "Paçoca de carne seca",
        20,
        [
            g("Carne seca dessalgada e cozida", 160),
            g("Farinha de mandioca", 90),
            un("Cebola", 1),
            g("Manteiga", 20),
        ],
        "Refogue a cebola e a carne desfiada na manteiga até secar. Junte a farinha, toste por 3 minutos e soque aos poucos em pilão até obter uma farofa fina.",
    ),
    (
        "Virado de feijão",
        20,
        [
            g("Feijão cozido", 260),
            g("Farinha de milho", 60),
            g("Alho", 6),
            ml("Óleo", 10),
        ],
        "Doure o alho no óleo e acrescente o feijão com 120 ml de água. Amasse parte dos grãos e junte a farinha aos poucos, mexendo até ficar cremoso.",
    ),
    (
        "Pão de queijo mineiro",
        45,
        [
            g("Polvilho azedo", 150),
            ml("Leite", 90),
            ml("Óleo", 35),
            un("Ovo", 1),
            g("Queijo meia cura", 100),
        ],
        "Ferva o leite com óleo e sal, despeje no polvilho e mexa. Deixe amornar, incorpore o ovo e o queijo ralado. Modele bolinhas e asse a 200 °C por 25 minutos ou até crescerem e dourarem.",
    ),
    (
        "Cartola pernambucana",
        15,
        [
            un("Banana", 2),
            g("Queijo manteiga", 100),
            g("Manteiga", 10),
            g("Açúcar", 15),
            g("Canela", 2),
        ],
        "Corte as bananas no comprimento e doure na manteiga. Grelhe o queijo em fatias grossas, coloque sobre as bananas e polvilhe açúcar com canela.",
    ),
    (
        "Curau de milho",
        35,
        [g("Milho verde", 280), ml("Leite", 350), g("Açúcar", 45), g("Canela", 2)],
        "Bata o milho fresco com leite e coe pressionando a polpa. Cozinhe o líquido com açúcar em fogo baixo, mexendo até engrossar e perder o sabor de milho cru. Sirva em duas tigelas com canela.",
    ),
    (
        "Caldinho de sururu",
        30,
        [
            g("Sururu cozido", 180),
            ml("Leite de coco", 150),
            un("Tomate", 1),
            un("Cebola", 1),
            ml("Azeite", 10),
        ],
        "Refogue a cebola e o tomate picados no azeite. Junte 250 ml de água e cozinhe por 10 minutos. Acrescente o sururu já cozido e o leite de coco e mantenha em fervura branda por 8 minutos. Sirva quente.",
    ),
]


def cozinha():
    # Cada linha tem uma receita completa. O leitor mantém as mesmas unidades da despensa.
    with (
        Path(__file__)
        .with_name("cozinha.csv")
        .open(encoding="utf-8", newline="") as arquivo
    ):
        for r in DictReader(arquivo, delimiter="|"):
            ingredientes = []
            for item in r["ingredientes"].split(";"):
                qtd, unidade, nome = item.split(" ", 2)
                ingredientes.append((nome, int(qtd), unidade))
            yield prato(
                r["titulo"],
                int(r["minutos"]),
                ingredientes,
                r["preparo"],
                "Cozinha do dia a dia",
                *r["categorias"].split(";"),
            )


bases_recheadas.extend(
    [
        (
            "Panqueca gratinada",
            40,
            ["Massas", REF],
            [
                g("Farinha de trigo", 80),
                ml("Leite", 150),
                un("Ovo", 1),
                ml("Molho de tomate", 130),
                g("Muçarela", 40),
            ],
            "Bata a farinha com o ovo, o leite e sal. Faça quatro discos finos em frigideira antiaderente, cozinhando dos dois lados. Recheie, enrole e coloque em travessa. Cubra com molho e queijo e gratine a 210 °C por 10 minutos.",
        ),
        (
            "Abobrinha recheada",
            35,
            [REF, FIT],
            [un("Abobrinha", 2), g("Parmesão", 30)],
            "Corte as abobrinhas ao meio no comprimento e retire parte do miolo. Asse as metades a 200 °C por 12 minutos. Pique e refogue a polpa, misture ao recheio e preencha as cavidades. Polvilhe o queijo e asse até amaciar e dourar.",
        ),
        (
            "Empada de liquidificador",
            40,
            [LANCHE],
            [
                un("Ovo", 1),
                ml("Leite", 100),
                ml("Óleo", 25),
                g("Farinha de trigo", 100),
                g("Fermento químico", 5),
            ],
            "Bata o ovo, o leite, o óleo, sal e a farinha. Incorpore o fermento. Em seis formas pequenas de silicone, alterne massa, recheio escorrido e massa, deixando espaço para crescer. Asse a 180 °C por 25 minutos ou até o centro assar.",
        ),
    ]
)
bases_quentes.extend(
    [
        (
            "Espaguete",
            28,
            ["Massas", REF],
            [g("Espaguete", 180), g("Parmesão", 25)],
            "Cozinhe o espaguete em água salgada até ficar al dente. Misture aos legumes com duas colheres da água do cozimento. Enrole os fios com um garfo para servir e finalize com parmesão ralado.",
        ),
        (
            "Risoto",
            40,
            [REF],
            [g("Arroz arbóreo", 150), g("Cebola", 50), g("Manteiga", 20)],
            "Refogue a cebola na metade da manteiga e toste o arroz por um minuto. Adicione cerca de 600 ml de água quente salgada aos poucos, mexendo até os grãos ficarem al dente. Junte os legumes e finalize fora do fogo com a manteiga restante.",
        ),
        (
            "Fritada de forno",
            40,
            [REF],
            [un("Ovo", 4), g("Muçarela", 50)],
            "Bata os ovos com sal. Espalhe os legumes em forma antiaderente pequena, despeje os ovos e distribua o queijo. Asse a 190 °C por cerca de 25 minutos, até o centro ficar completamente firme.",
        ),
    ]
)
bases_frias.extend(
    [
        (
            "Salada de batata",
            30,
            ["Saladas", "Acompanhamentos"],
            [un("Batata", 2), ml("Azeite", 15)],
            "Cozinhe as batatas em cubos até ficarem macias sem desmanchar. Escorra, deixe amornar e regue com azeite. Envolva delicadamente os grãos temperados e ajuste o sal.",
        ),
        (
            "Barquinhas de alface",
            15,
            ["Saladas", LANCHE],
            [g("Alface", 100), g("Abacate", 100)],
            "Separe folhas grandes de alface, higienize e seque. Amasse a polpa de abacate com sal. Divida entre as folhas e disponha os grãos bem escorridos por cima. Sirva na hora.",
        ),
    ]
)
bases_sobras.extend(
    [
        (
            "Sopa de mandioca",
            25,
            ["Sopas e caldos", SOBRA],
            [g("Mandioca cozida", 280), g("Salsa", 8)],
            "Retire os fios da mandioca e amasse com 500 ml de água morna. Junte ao refogado e cozinhe em fervura branda por dez minutos, mexendo para não grudar. Tempere e finalize com salsa.",
        ),
        (
            "Purê de abóbora gratinado",
            40,
            [REF, SOBRA],
            [g("Abóbora", 420), g("Manteiga", 10), g("Parmesão", 35)],
            "Cozinhe a abóbora em cubos até amaciar. Escorra bem e amasse com a manteiga e sal. Em uma travessa, cubra o refogado com o purê e o parmesão. Gratine a 220 °C até aquecer o centro e dourar.",
        ),
        (
            "Cuscuz paulista de forma",
            35,
            [SOBRA],
            [
                g("Farinha de milho flocada", 120),
                ml("Molho de tomate", 150),
                ml("Azeite", 10),
            ],
            "Acrescente molho e 220 ml de água ao refogado. Ao ferver, junte a farinha aos poucos, mexendo por cerca de cinco minutos até soltar do fundo. Pressione em forma pequena untada com azeite, espere amornar e desenforme.",
        ),
    ]
)
bases_doces.extend(
    [
        (
            "Crepe doce",
            20,
            [DOCE, LANCHE],
            [
                un("Ovo", 1),
                g("Farinha de trigo", 70),
                ml("Leite", 150),
                g("Manteiga", 8),
            ],
            "Bata ovo, farinha e leite até ficar liso. Passe manteiga na frigideira e cozinhe quatro discos finos dos dois lados. Recheie com a fruta, dobre em triângulos e finalize com a cobertura.",
        ),
        (
            "Pavê de copo",
            75,
            [DOCE],
            [
                g("Biscoito maisena", 60),
                g("Creme de leite", 90),
                g("Leite condensado", 70),
            ],
            "Misture creme de leite e leite condensado. Alterne o creme, os biscoitos quebrados e a fruta em dois copos. Leve à geladeira por uma hora para amaciar os biscoitos. Complete com a cobertura na hora de servir.",
        ),
        (
            "Torrada doce",
            12,
            [MANHA, LANCHE],
            [un("Pão de forma", 4), g("Cream cheese", 60)],
            "Toste as fatias dos dois lados, deixe esfriar um pouco e passe uma camada de cream cheese. Arrume as frutas sobre as torradas e finalize com a cobertura.",
        ),
    ]
)


def montar():
    tags = [REF, MANHA, MANHA, LANCHE, MANHA, FIT, ECON, REF]
    for receita, tag in zip(RECEITAS, tags, strict=True):
        yield prato(*receita, tag)
    for i, receita in enumerate(regionais):
        yield prato(
            *receita, REG, DOCE if i in (9, 10) else LANCHE if i in (5, 8) else REF
        )
    yield from cozinha()
    yield from combinar(bases_recheadas, recheios, extras)
    yield from combinar(bases_quentes, legumes, molhos)
    yield from combinar(bases_frias, graos, vinagretes)
    yield from combinar(bases_sobras, proteinas, refogados)
    yield from combinar(bases_doces, frutas, coberturas)


CATALOGO = tuple(montar())
CATEGORIAS = sorted({tag for p in CATALOGO for tag in p.categorias})


def pesquisar(
    itens,
    hoje,
    texto="",
    categoria="Todas",
    limite=999,
    apenas=False,
    ordem="Despensa",
    max_faltas=None,
    excluir="",
    poucos=False,
):
    # Indexar uma vez por consulta. Só os pratos visíveis simulam a baixa lote a lote.
    estoque = defaultdict(int)
    urgentes = set()
    for i in itens:
        prazo = dias(i, hoje)
        if prazo < 0:
            continue
        unid, fator = BASE[i["unidade"]]
        k = (normalizar(i["nome"]), unid)
        estoque[k] += round(i["qtd"] * fator * 1000)
        if prazo <= 7:
            urgentes.add(k)
    conectivos = {
        "com",
        "de",
        "da",
        "do",
        "e",
        "ao",
        "a",
        "o",
        "para",
        "receita",
        "receitas",
    }
    palavras = [
        normalizar(x) for x in re.findall(r"\w+", chave(texto)) if x not in conectivos
    ]
    bloqueados = [normalizar(x) for x in excluir.split(",") if x.strip()]
    resultado = []
    repeticoes = defaultdict(int)
    for p in CATALOGO:
        if p.minutos > limite or (
            categoria != "Todas" and categoria not in p.categorias
        ):
            continue
        if not all(x in p.busca for x in palavras):
            continue
        if poucos and len(p.ingredientes) > 4:
            continue
        if bloqueados and any(
            termo in normalizar(n) for termo in bloqueados for n, _, _ in p.ingredientes
        ):
            continue
        completos = perto = 0
        for n, q, u in p.ingredientes:
            k = normalizar(n), u
            completos += estoque.get(k, 0) >= q * 1000
            perto += k in urgentes
        if (apenas and completos < len(p.ingredientes)) or (
            max_faltas is not None and len(p.ingredientes) - completos > max_faltas
        ):
            continue
        # Intercale bases com a mesma cobertura para diversificar a primeira página.
        grupo = (p.titulo.partition(" com ")[0], completos, len(p.ingredientes), perto)
        repeticoes[grupo] += 1
        pontuacao = (
            -completos / len(p.ingredientes),
            -perto,
            repeticoes[grupo],
            len(p.ingredientes) - completos,
            p.minutos,
        )
        if ordem == "Mais rápidas":
            pontuacao = (p.minutos, *pontuacao)
        elif ordem == "A a Z":
            pontuacao = (p.busca,)
        resultado.append((pontuacao, p))
    return [p for _, p in sorted(resultado, key=lambda r: r[0])]
