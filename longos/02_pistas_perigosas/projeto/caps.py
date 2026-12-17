#!/usr/bin/env python3
"""Gera os JSON dos capítulos do vídeo longo 02 (pistas perigosas)."""
import json
import os

D = os.path.dirname(os.path.abspath(__file__))
ZEM = "Mapa: Jiří Žemlička · domínio público"

C = {
    "nord_brunnchen.jpg": "Foto: BedaNo1 · CC BY-SA 3.0",
    "nord_porsche.jpg": "Foto: Agtlaw · CC BY-SA 3.0",
    "nord_breidscheid.jpg": "Foto: Martin Jakobsen · CC BY 2.0",
    "nord_fuchs.jpg": "Foto: BUICK REGAL · CC BY 2.0",
    "nord_vln.jpg": "Foto: Theo Stikkelman · CC BY 2.0",
    "f312t_goodwood.jpg": "Foto: Nic Redhead · CC BY-SA 2.0",
    "f312t_nobg.jpg": "Foto: Tony Hisgett · CC BY-SA 4.0",
    "brm_p153.jpg": "Foto: Ben Sutherland · CC BY 2.0",
    "monza_sopra_barni.jpg": "Foto: Luca Barni · CC BY-SA 3.0",
    "monza_anello22.jpg": "Foto: Marco Rocchi · CC BY-SA 4.0",
    "monza_anello12.jpg": "Foto: Marco Rocchi · CC BY-SA 4.0",
    "monza_anello1.jpg": "Foto: Marco Rocchi · CC BY-SA 4.0",
    "monza_anello4.jpg": "Foto: Marco Rocchi · CC BY-SA 4.0",
    "monza_anello7.jpg": "Foto: Marco Rocchi · CC BY-SA 4.0",
    "monza_anello13.jpg": "Foto: Marco Rocchi · CC BY-SA 4.0",
    "monza_colombo.jpg": "Foto: Matteo Colombo · CC BY-SA 4.0",
    "avus_nordkurve.jpg": "Foto: Willy Pragher / Landesarchiv BW · CC BY 4.0",
    "avus_nordkurve2.jpg": "Foto: Willy Pragher / Landesarchiv BW · CC BY 4.0",
    "avus_raenge.jpg": "Foto: Wolfram Jacob · CC BY 2.0",
    "pescara_acerbo1.jpg": "Foto: Freegiampi · CC BY-SA 2.5",
    "pescara_acerbo2.jpg": "Foto: Freegiampi · CC BY-SA 2.5",
    "pescara_osm.png": "Mapa: © colaboradores do OpenStreetMap · CC BY-SA 2.0",
    "vanwall_vw5.jpg": "Foto: John Chapman (Pyrope) · CC BY-SA 3.0",
    "vanwall_1958.jpg": "Foto: Brian Snelson · CC BY 2.0",
    "spa_eau1997.jpg": "Foto: Matthead · CC BY-SA 2.5",
    "spa_neve.jpg": "Foto: David Edgar · CC BY-SA 3.0",
    "spa_eau1999.jpg": "Foto: NSX-Racer · CC BY 2.5",
    "spa_circuito2022.jpg": "Foto: United Autosports · CC BY-SA 2.0",
    "il_2023.jpg": "Foto: Boaventuravinicius · CC BY-SA 4.0",
    "il_sat.jpg": "Imagem: Planet Labs · CC BY-SA 4.0",
    "map_interlagos_1940_1989.png": "Mapa: MotorOilStains · CC BY-SA 3.0",
    "halo_expo.jpg": "Foto: Hullian111 · CC BY-SA 4.0",
    "monaco_sat.jpg": "Imagem: Planet Labs · CC BY-SA 4.0",
    "baku_sat.jpg": "Imagem: Planet Labs · CC BY-SA 4.0",
    "lemans_b.jpg": "Foto: Mike Roberts · CC BY-SA 2.0",
}
MAPC = {
    "nord.npy": "Mapa: Pitlane02 · CC BY-SA 3.0 (redesenhado)",
    "spa1950.npy": ZEM + " (redesenhado)",
    "spa1996.npy": ZEM + " (redesenhado)",
    "monza10.npy": "Mapa: Byggxx · CC BY-SA 3.0 (redesenhado)",
    "il1979.npy": ZEM + " (redesenhado)",
    "il2014r.npy": "Mapa: Sas1998 · CC BY-SA 4.0 (redesenhado)",
    "jeddah.npy": "Mapa: ごひょううべこ · CC BY-SA 4.0 (redesenhado)",
}


def F(txt, img, trans="fade", **kw):
    b = dict(txt=txt, tipo="foto", img=img, trans=trans, cred=C.get(img, ""))
    b.update(kw)
    return b


def FC(txt, img, trans="fade", **kw):
    b = F(txt, img, trans, **kw)
    b["tipo"] = "foto_contida"
    return b


def CARD(txt, titulo, tag, sub, img=None, trans="wipe"):
    return dict(txt=txt, tipo="card", titulo=titulo, tag=tag, sub=sub, img=img, trans=trans, cred=C.get(img, "") if img else "")


def T(txt, titulo, sub=None, img=None, trans="punch", **kw):
    b = dict(txt=txt, tipo="texto", titulo=titulo, sub=sub, img=img, trans=trans, cred=C.get(img, "") if img else "")
    b.update(kw)
    return b


def N(txt, trans="punch", **kw):
    b = dict(txt=txt, tipo="numero", trans=trans)
    b.update(kw)
    b["cred"] = C.get(kw.get("img"), "") if kw.get("img") else ""
    return b


def M(txt, npy, trans="punch", **kw):
    b = dict(txt=txt, tipo="mapa", npy=npy, trans=trans, cred=MAPC[npy])
    b.update(kw)
    return b


def LADO(txt, a, b_, msg, trans="faixas"):
    cred = " · ".join(sorted({MAPC[a["npy"]], MAPC[b_["npy"]]}))
    return dict(txt=txt, tipo="lado", a=a, b=b_, msg=msg, trans=trans, cred=cred)


caps = {}

caps["cap0"] = dict(audio="audio/cap0.mp3", pre=0.3, fade_in=0.6, beats=[
    M("Imagina uma pista com quase vinte e três quilômetros de volta. Mais de cento e cinquenta curvas.", "nord.npy",
      km=22.8, rotulo="POR VOLTA", rotulo2="mais de 150 curvas", trans="fade", t_desenho=4.5),
    F("Floresta dos dois lados, lombadas que faziam o carro decolar e quase nenhuma área de escape.", "nord_breidscheid.jpg", "whip", s0=1.05, s1=1.18),
    F("Agora imagina a Fórmula 1 correndo nela. Isso aconteceu. E não foi só uma vez.", "f312t_goodwood.jpg", "flash", fx0=0.4, fx1=0.6, s0=1.2, s1=1.3),
    F("Durante décadas, a F1 correu em pistas que hoje seriam simplesmente proibidas. Estradas comuns, curvas inclinadas feito parede, traçados tão longos que o resgate demorava minutos pra chegar.",
      "monza_anello1.jpg", "whip", s0=1.25, s1=1.05),
    F("Neste vídeo, a gente vai visitar as pistas mais perigosas da história da Fórmula 1,", "spa_eau1997.jpg", "punch",
      titulo="AS PISTAS MAIS *PERIGOSAS* DA F1", maior=124, y=720, s0=1.45, s1=1.55, fx0=0.25, fx1=0.2, fy0=0.75, fy1=0.8),
    F("entender por que elas saíram do calendário e ver o que sobrou de cada uma.", "monza_anello12.jpg", "whip",
      titulo="E O QUE *SOBROU* DELAS", maior=124, y=740, fx0=0.4, fx1=0.6, s0=1.2, s1=1.25),
    T("E no final, eu quero saber de você: qual delas deveria voltar? Bora.", "QUAL DELAS DEVERIA *VOLTAR?*", sub="Responde nos comentários", trans="glitch"),
])

caps["cap1"] = dict(audio="audio/cap1.mp3", pre=0.4, beats=[
    CARD("Alemanha, montanhas Eifel. Aqui fica o Nürburgring,", "*NORDSCHLEIFE*", "CAPÍTULO 1", "Alemanha · 1951 a 1976", "nord_brunnchen.jpg"),
    F("e a parte antiga dele, a Nordschleife, ganhou um apelido do Jackie Stewart: o Inferno Verde.", "nord_brunnchen.jpg", "whip",
      titulo="O *INFERNO VERDE*", maior=150, y=760, s0=1.05, s1=1.2),
    M("Na versão que a F1 usava nos anos setenta, a volta tinha vinte e dois vírgula oito quilômetros. Pra comparar, é mais de cinco vezes o tamanho de Interlagos.",
      "nord.npy", km=22.8, rotulo="POR VOLTA (1967–1976)", rotulo2="Interlagos hoje: 4,3 km"),
    N("E entre o ponto mais alto e o mais baixo da pista, eram cerca de trezentos metros de diferença. Subida, descida, curva cega, salto.",
      valor=300, suf=" M", rotulo="DE DESNÍVEL", img="nord_fuchs.jpg"),
    FC("A Fórmula 1 correu lá pela primeira vez em mil novecentos e cinquenta e um, com vitória do Alberto Ascari. E por vinte e cinco anos, a Nordschleife foi o teste máximo de um piloto.",
       "nord_fuchs.jpg", "wipe", chip="F1 NA NORDSCHLEIFE · 1951 A 1976"),
    F("Um cara dominou essa pista como ninguém: Niki Lauda.", "f312t_goodwood.jpg", "flash", chip="FERRARI 312T", s0=1.1, s1=1.25, fx0=0.35, fx1=0.55),
    N("Em mil novecentos e setenta e cinco, ele virou em seis minutos e cinquenta e oito segundos. Foi o único piloto a dar a volta completa abaixo dos sete minutos.",
      valor=0, texto="6:58,6", rotulo="A VOLTA DO LAUDA EM 1975", sub="O único abaixo de 7 minutos", img="nord_brunnchen.jpg", fx=0.7),
    F("Só que o Lauda conhecia a pista bem demais pra gostar dela. Com vinte e dois quilômetros, era impossível ter fiscais, bombeiros e médicos em todos os pontos.",
      "nord_breidscheid.jpg", "whip", chip="22 KM PARA PROTEGER", s0=1.05, s1=1.2),
    F("Em mil novecentos e setenta e seis, ele chegou a propor um boicote aos outros pilotos. A proposta não passou. E a própria organização já tinha decidido que aquela seria a última corrida da F1 na Nordschleife.",
      "f312t_nobg.jpg", "fade", chip="1976 · O ÚLTIMO GP", s0=1.1, s1=1.25, fx0=0.45, fx1=0.55),
    T("No dia primeiro de agosto, na segunda volta, a Ferrari do Lauda bateu e pegou fogo. Ele foi tirado do carro por outros pilotos, sobreviveu, e voltou a correr apenas seis semanas depois.",
      "1º DE AGOSTO DE *1976*", sub="Lauda sobreviveu e voltou 6 semanas depois", trans="glitch"),
    T("A corrida foi vencida pelo James Hunt. E aquele dia marcou o fim: foi a última corrida da Fórmula 1 em uma pista com mais de dez quilômetros.",
      "A ÚLTIMA DA F1 EM PISTA COM MAIS DE *10 KM*", img="nord_brunnchen.jpg", trans="faixas", maior=110),
    F("Hoje, a Nordschleife continua viva. Tem as vinte e quatro horas de Nürburgring, corridas de GT e até gente comum pagando pra dar uma volta. Mas a Fórmula 1 nunca mais voltou pra ela.",
      "nord_porsche.jpg", "whip", chip="HOJE: GT, 24 HORAS E TURISTAS", s0=1.2, s1=1.05),
], pos=1.0)

caps["cap2"] = dict(audio="audio/cap2.mp3", pre=0.4, beats=[
    CARD("Bélgica. Spa-Francorchamps. Hoje é a pista favorita de muito piloto.", "SPA *ANTIGA*", "CAPÍTULO 2", "Bélgica · 1950 a 1970", "spa_circuito2022.jpg"),
    M("Mas a Spa original era outra coisa. Eram catorze quilômetros de estradas públicas, ligando vilarejos no meio das Ardenas.", "spa1950.npy",
      km=14.1, rotulo="DE ESTRADAS PÚBLICAS", fechar=True),
    F("Casas, postes, muros de pedra, tudo colado na pista. E era rápida. Rápida demais.", "spa_eau1997.jpg", "whip", chip="EAU ROUGE", s0=1.45, s1=1.6, fx0=0.25, fx1=0.2, fy0=0.75, fy1=0.8),
    N("Em mil novecentos e setenta, o Chris Amon deu uma volta com média de duzentos e quarenta e quatro quilômetros por hora. Numa estrada comum.",
      valor=244.7, casas=1, rotulo="KM/H DE MÉDIA NUMA VOLTA", sub="Chris Amon · 1970", img="spa_eau1999.jpg"),
    T("Foi lá, em mil novecentos e sessenta e seis, que o Jackie Stewart sofreu o acidente que mudou a história da segurança. Ele saiu da pista na chuva, ficou preso no carro, encharcado de combustível, e quem tirou ele de lá foram outros pilotos, o Graham Hill e o Bob Bondurant.",
      "*1966*", sub="O acidente que mudou a segurança na F1", img="spa_neve.jpg", maior=220, trans="glitch"),
    F("A partir dali, o Stewart virou o grande chato da segurança. E em mil novecentos e sessenta e nove, os pilotos boicotaram o Grande Prêmio da Bélgica porque as melhorias pedidas não tinham sido feitas.",
      "spa_eau1999.jpg", "wipe", chip="1969 · OS PILOTOS BOICOTAM", s0=1.25, s1=1.08, fx0=0.3, fx1=0.6),
    F("A F1 ainda voltou uma última vez em mil novecentos e setenta, com vitória do Pedro Rodríguez. Depois disso, a Spa antiga nunca mais recebeu a categoria.",
      "brm_p153.jpg", "flash", chip="BRM P153 · VENCEDORA EM 1970", s0=1.05, s1=1.2),
    LADO("Em mil novecentos e setenta e nove, o circuito foi refeito com cerca de sete quilômetros, metade do tamanho, e a Fórmula 1 voltou em mil novecentos e oitenta e três.",
         dict(npy="spa1950.npy", km=14.1, ano="ATÉ 1978"), dict(npy="spa1996.npy", km=7.0, ano="DESDE 1979", suav=21), "METADE DO TAMANHO"),
    F("Eau Rouge, Raidillon, Blanchimont: os nomes famosos sobreviveram. Mas a pista de catorze quilômetros virou estrada de novo.",
      "spa_neve.jpg", "fade", s0=1.15, s1=1.03),
], pos=1.0)

caps["cap3"] = dict(audio="audio/cap3.mp3", pre=0.4, beats=[
    CARD("Agora imagina uma curva tão inclinada que parece uma parede. Isso existiu na Fórmula 1.", "CURVAS DE *PAREDE*", "CAPÍTULO 3", "Monza 1955–1961 · AVUS 1959", "monza_anello1.jpg"),
    F("Em Monza, na Itália, inauguraram em mil novecentos e cinquenta e cinco um oval com curvas altíssimas.", "monza_anello7.jpg", "whip", chip="MONZA · O OVAL DE 1955", s0=1.05, s1=1.2),
    dict(txt="E o Grande Prêmio da Itália juntou esse oval com a pista normal, formando um circuito de dez quilômetros. A F1 usou esse traçado quatro vezes: em cinquenta e cinco, cinquenta e seis, sessenta e sessenta e um.",
         tipo="mapa_img", png="map_monza_10km.png", km=10.0, rotulo="PISTA + OVAL", rotulo2="1955 · 1956 · 1960 · 1961", caixa=(800, 300, 1020, 520), trans="punch",
         cred="Mapa: Byggxx · CC BY-SA 3.0"),
    F("Os carros passavam chacoalhando nas emendas de concreto, e as suspensões sofriam demais. Em mil novecentos e sessenta, as equipes britânicas boicotaram a corrida por causa da inclinação.",
      "monza_anello12.jpg", "wipe", chip="1960 · BOICOTE DAS BRITÂNICAS", s0=1.2, s1=1.05),
    T("E em mil novecentos e sessenta e um, um acidente grave, perto da curva Parabólica, matou o piloto Wolfgang von Trips e vários espectadores. A F1 nunca mais usou o oval de Monza.",
      "*1961*", sub="O fim do oval na F1", img="monza_colombo.jpg", maior=220, trans="glitch"),
    FC("Na Alemanha, a história foi parecida. A AVUS, em Berlim, era basicamente duas retas de autoestrada, com uma curva inclinada de tijolo numa das pontas.",
       "avus_nordkurve2.jpg", "whip", chip="AVUS · A CURVA INCLINADA"),
    N("A Fórmula 1 correu lá uma única vez, em mil novecentos e cinquenta e nove. E a corrida foi tão estranha que acabou dividida em duas baterias de trinta voltas, porque ninguém sabia se os pneus aguentariam.",
      valor=0, texto="2 × 30", rotulo="VOLTAS, EM DUAS BATERIAS", sub="GP da Alemanha · AVUS · 1959", img="avus_raenge.jpg"),
    dict(txt="Depois de sessenta e um, a Fórmula 1 abandonou as curvas inclinadas, e só voltou a ter uma em dois mil, em Indianápolis.",
         tipo="linha", itens=[["1955", "Monza ganha\no oval"], ["1959", "AVUS:\nGP único"], ["1961", "Fim das curvas\ninclinadas"], ["2000", "Volta em\nIndianápolis"]], trans="faixas"),
    F("O mais curioso: a inclinação de Monza ainda está lá. Abandonada, rachada, tomada pelo mato, do lado da pista onde a F1 corre até hoje.",
      "monza_anello13.jpg", "fade", chip="MONZA HOJE", s0=1.05, s1=1.22),
], pos=1.0)

caps["cap4"] = dict(audio="audio/cap4.mp3", pre=0.4, beats=[
    CARD("E se você achou a Nordschleife grande, olha essa. Pescara, Itália, mil novecentos e cinquenta e sete.", "*PESCARA*", "CAPÍTULO 4", "Itália · 1957", "pescara_acerbo1.jpg"),
    N("Quase vinte e seis quilômetros de volta. Até hoje, é a pista mais longa que já recebeu uma corrida do Mundial de Fórmula 1.",
      valor=25.8, casas=1, suf=" KM", rotulo="A PISTA MAIS LONGA DA HISTÓRIA DA F1", trans="punch"),
    FC("Eram estradas comuns: subia pelas montanhas, passava por vilarejos e depois descia até o mar, com duas retas enormes de mais de cinco quilômetros cada, uma delas na beira da costa.",
       "pescara_osm.png", "wipe", chip="O CIRCUITO DE PESCARA"),
    F("A corrida só aconteceu porque outras provas daquele ano foram canceladas. E foi uma vez só.", "pescara_acerbo2.jpg", "whip", chip="UMA CORRIDA SÓ", s0=1.05, s1=1.2),
    F("O Stirling Moss venceu com uma Vanwall, e as voltas mais rápidas daquele fim de semana passaram de nove minutos e quarenta segundos.",
      "vanwall_vw5.jpg", "flash", chip="VANWALL · VENCEDORA EM 1957", s0=1.05, s1=1.18),
    N("Pra você ter ideia, hoje uma corrida costuma ter mais de cinquenta voltas. Em Pescara, foram só dezoito.",
      valor=18, rotulo="VOLTAS NA CORRIDA", sub="Hoje: mais de 50", img="vanwall_1958.jpg"),
    F("Alguns anos depois, as provas na região acabaram por questões de segurança. E as estradas voltaram a ser só estradas.",
      "pescara_acerbo1.jpg", "fade", s0=1.2, s1=1.05),
], pos=1.0)

caps["cap5"] = dict(audio="audio/cap5.mp3", pre=0.4, beats=[
    CARD("E a gente não podia deixar o Brasil de fora.", "INTERLAGOS *ANTIGA*", "CAPÍTULO 5", "Brasil · 1973 a 1980", "il_2023.jpg"),
    F("Hoje, Interlagos tem pouco mais de quatro quilômetros.", "il_sat.jpg", "whip", chip="INTERLAGOS HOJE · 4,3 KM", s0=1.0, s1=1.12),
    M("Mas o traçado original era quase o dobro: cerca de oito quilômetros, com curvas de alta, curvas de baixa, subidas, descidas e um anel externo muito rápido.",
      "il1979.npy", km=7.9, rotulo="O TRAÇADO ORIGINAL"),
    T("Foi nessa pista que a Fórmula 1 correu no Brasil nos anos setenta, com vitórias do Emerson Fittipaldi e do José Carlos Pace.",
      "EMERSON E *PACE*", sub="Vitórias brasileiras no traçado antigo", img="il_2023.jpg", trans="faixas"),
    F("O problema era a segurança. O asfalto era ondulado, as barreiras eram fracas, tinha valas e barrancos perto da pista.",
      "il_sat.jpg", "wipe", chip="ASFALTO ONDULADO, VALAS E BARRANCOS", s0=1.6, s1=1.9, fx0=0.62, fy0=0.3, fx1=0.66, fy1=0.45),
    T("Em mil novecentos e oitenta, a última corrida no traçado antigo quase foi cancelada. O René Arnoux venceu, e depois disso a F1 foi embora de São Paulo, pro Rio de Janeiro, em Jacarepaguá.",
      "*1980*", sub="A última corrida no traçado antigo", maior=220, trans="glitch"),
    LADO("Interlagos só voltou em mil novecentos e noventa, depois de uma reforma enorme que cortou a pista quase pela metade.",
         dict(npy="il1979.npy", km=7.9, ano="ATÉ 1980"), dict(npy="il2014r.npy", km=4.3, ano="DESDE 1990"), "QUASE METADE"),
    F("E tem um detalhe bonito nessa história: o Ayrton Senna participou da discussão do novo traçado, e a ideia dele de uma sequência de curvas em S, em alta velocidade, logo depois da reta dos boxes, virou o famoso S do Senna.",
      "il_sat.jpg", "flash", chip="O S DO SENNA", s0=1.1, s1=2.2, fx0=0.5, fy0=0.5, fx1=0.38, fy1=0.8),
    F("E muito piloto brasileiro que aprendeu a correr no traçado antigo jura até hoje que ele era o melhor de todos.",
      "il_2023.jpg", "fade", s0=1.2, s1=1.05),
], pos=1.2)

caps["cap6"] = dict(audio="audio/cap6.mp3", pre=0.4, beats=[
    CARD("Então o que fez a Fórmula 1 sair dessas pistas? Foi uma mudança de mentalidade.", "O QUE *MUDOU*", "CAPÍTULO 6", "Da coragem à segurança", "halo_expo.jpg"),
    T("Até os anos sessenta, morrer fazia parte do esporte, e muita gente achava isso normal.", "MORRER FAZIA PARTE DO *ESPORTE*", sub="Assim se pensava até os anos 60", img="lemans_b.jpg", trans="fade", maior=110),
    T("Pilotos como o Jackie Stewart começaram a cobrar o básico: barreira de proteção, médico no autódromo, resgate rápido, cinto de segurança.",
      "COBRAR O *BÁSICO*", sub="Barreira · médico no autódromo · resgate rápido · cinto", img="f312t_goodwood.jpg", trans="whip"),
    T("As pistas longas demais não tinham como oferecer isso. Por isso elas foram encurtadas ou abandonadas.",
      "ENCURTADAS OU *ABANDONADAS*", img="monza_anello13.jpg", trans="faixas", maior=120),
    dict(txt="Depois vieram as áreas de escape asfaltadas, as barreiras que absorvem impacto, os carros com célula de sobrevivência e, em dois mil e dezoito, o Halo,",
         tipo="linha", itens=[["ESCAPE", "Áreas de escape\nasfaltadas"], ["BARREIRAS", "Que absorvem\nimpacto"], ["CÉLULA", "De sobrevivência\nnos carros"], ["2018", "Chega\no Halo"]], trans="wipe"),
    F("aquela barra em cima do cockpit que muita gente achou feia e que já salvou vidas.", "halo_expo.jpg", "flash", chip="HALO · DESDE 2018", s0=1.3, s1=1.45, fx0=0.62, fy0=0.62, fx1=0.68, fy1=0.66),
    T("Hoje, uma pista precisa de licença da FIA pra receber a Fórmula 1. E nenhuma daquelas pistas antigas, do jeito que eram, passaria nessa vistoria.",
      "LICENÇA DA *FIA*", sub="Nenhuma pista antiga passaria na vistoria", img="il_2023.jpg", trans="punch", maior=150),
], pos=1.0)

caps["cap7"] = dict(audio="audio/cap7.mp3", pre=0.4, beats=[
    CARD("Mas isso quer dizer que a F1 de hoje só tem pista tranquila? Nem de longe.", "AS PERIGOSAS DE *HOJE*", "CAPÍTULO 7", "Mônaco · Baku · Jeddah", "monaco_sat.jpg"),
    F("Mônaco continua sendo uma pista estreita, cheia de muro, onde qualquer erro termina na barreira.", "monaco_sat.jpg", "whip", chip="MÔNACO", s0=1.05, s1=1.45),
    F("Baku tem uma das retas mais longas do calendário e um trecho pelo centro histórico tão apertado que mal passam dois carros lado a lado.", "baku_sat.jpg", "whip", chip="BAKU · AZERBAIJÃO", s0=1.05, s1=1.4),
    dict(txt="E aí tem Jeddah, na Arábia Saudita. É a pista de rua mais rápida da história da Fórmula 1.", tipo="mapa_img", png="map_jeddah_limpo.png",
         rotulo="JEDDAH · ARÁBIA SAUDITA", rotulo2="A pista de rua mais rápida da F1", caixa=(800, 160, 1040, 760), trans="punch",
         cred="Mapa: Wikimedia Commons (2023 F1 CourseLayout Saudi-Arabia) · CC BY-SA 4.0"),
    N("São vinte e sete curvas, e a média de velocidade passa de duzentos e cinquenta quilômetros por hora, só atrás de Monza no calendário.",
      valor=250, suf=" KM/H", rotulo="DE MÉDIA EM JEDDAH", sub="27 curvas · só Monza é mais rápida", trans="punch"),
    T("Tudo isso com muros de concreto colados na pista.", "MUROS DE *CONCRETO*", img="baku_sat.jpg", trans="glitch", maior=150),
    T("A diferença é que, hoje, essas pistas têm tudo que as antigas não tinham: barreiras modernas, resgate em segundos e carros muito mais fortes. O perigo continua existindo. Mas ele é calculado.",
      "O PERIGO É *CALCULADO*", sub="Barreiras modernas · resgate em segundos · carros mais fortes", trans="faixas", maior=130),
], pos=1.0)

caps["cap8"] = dict(audio="audio/cap8.mp3", pre=0.3, fade_out=1.5, beats=[
    M("Nordschleife,", "nord.npy", trans="wipe", rotulo="NORDSCHLEIFE", t_desenho=1.2),
    M("Spa antiga,", "spa1950.npy", trans="whip", rotulo="SPA ANTIGA", t_desenho=1.0),
    dict(txt="as curvas de parede de Monza,", tipo="mapa_img", png="map_monza_10km.png", rotulo="MONZA COM O OVAL", caixa=(800, 300, 1020, 520), trans="whip",
         t_desenho=1.2, cred="Mapa: Byggxx · CC BY-SA 3.0"),
    FC("Pescara,", "pescara_osm.png", "whip"),
    M("Interlagos de oito quilômetros.", "il1979.npy", trans="whip", rotulo="INTERLAGOS ANTIGA", t_desenho=1.4),
    F("Cada uma dessas pistas tem uma história de coragem, e também um preço que foi alto demais.", "nord_brunnchen.jpg", "fade", s0=1.2, s1=1.05),
    F("Algumas viraram estrada de novo, outras viraram museu a céu aberto.", "monza_anello1.jpg", "fade", s0=1.05, s1=1.2),
    T("E agora eu quero saber: se você pudesse trazer uma delas de volta pra Fórmula 1, com toda a segurança de hoje, qual seria? Escreve aí nos comentários.",
      "QUAL PISTA DEVERIA *VOLTAR?*", sub="Escreve aí nos comentários", trans="punch", maior=140),
    T("Se você curtiu, se inscreve no canal Fast Grid e ativa o sininho, que tem muita história do automobilismo vindo por aí. Valeu, e até o próximo vídeo.",
      "INSCREVA-SE NO *FAST GRID*", sub="E ativa o sininho", trans="faixas", maior=100),
], pos=2.0)

if __name__ == "__main__":
    os.makedirs(os.path.join(D, "json"), exist_ok=True)
    for k, v in caps.items():
        json.dump(v, open(os.path.join(D, "json", k + ".json"), "w"), ensure_ascii=False, indent=1)
        print(k, len(v["beats"]), "beats")
