"""A estufa das visitas: cada issue "plantar" vira um vaso com o nome de quem plantou.

A planta cresce sozinha: copinho, vaso de barro com 2 dias, legume acordado com 7 e fantasiado com 30.
"""
from datetime import date

from PIL import Image, ImageDraw

from .pincel import CONTORNO, Folha, acaso, arte, balao, escrever, largura, tem_arte

VAGA = 46           # largura de cada lugar na prateleira
ANDAR = 66          # altura de uma prateleira com o que vai em cima
TOPO = 12
FUNDO = 640
CORES = dict(berinjela="#785cc3", chuchu="#b9e06b", jilo="#f0902e", abobrinha="#7cc25a", beterraba="#d8406f")
CARAS = ["feliz", "neutra", "brava", "contente"]
FANTASIAS = "torcedora junina cangaceira carnaval general astronauta ninja maga hacker praia noel cinturao cachecol imperatriz".split()

TEMAS = {
    "dia": dict(vidro=("#a9dcf5", "#c3e9f8", "#dcf4f6"), mato="#8fd09a", mato2="#6fb58a", ferro="#4f9a8c", luz="#eefaff", tabua=("#dca772", "#b57a52", "#7a4b3a"), piso="#5f3a30", vaga="#8a5742"),
    "noite": dict(vidro=("#1b0f36", "#2a1650", "#3f2068"), mato="#2e1656", mato2="#241244", ferro="#6a4a90", luz="#8a55c0", tabua=("#8a62b0", "#5f3f86", "#3c2558"), piso="#1c1030", vaga="#a583d6"),
}


def fase(planta, hoje):
    dias = (hoje - date.fromisoformat(planta["desde"][:10])).days
    return sum(dias >= x for x in (2, 7, 30))


def boneco(planta, fantasia, parado):
    """O legume inteiro, em camadas, na tela de 47 x 47 do jogo."""
    im = Image.new("RGBA", (47, 47))
    fim = "_parado" if parado else ""

    def por(nome):
        if tem_arte(nome + fim):
            im.alpha_composite(arte(nome + fim))
        elif tem_arte(nome):
            im.alpha_composite(arte(nome))

    if fantasia:
        por(f"skin_{fantasia}_tras")
    im.alpha_composite(arte(f"corpo_{planta['planta']}_{'parado' if parado else 'alegre'}"))
    im.alpha_composite(arte("rosto_" + CARAS[int(acaso("cara", planta["quem"]) * len(CARAS))]))
    if fantasia:
        por(f"skin_{fantasia}_frente")
    return im


def etiqueta(quem):
    """O nome num papelzinho. Se não couber, quebra em duas linhas, e depois corta."""
    cabe = VAGA - 6
    linhas = [quem]
    if largura(quem) > cabe:
        n = len(quem)
        while largura(quem[:n]) > cabe:
            n -= 1
        resto = quem[n:]
        if largura(resto) > cabe:
            while largura(resto + "...") > cabe:
                resto = resto[:-1]
            resto += "..."
        linhas = [quem[:n], resto]
    letras = [escrever(x, "#3f2a24") for x in linhas]
    w, h = max(x.width for x in letras) + 4, 7 * len(letras) + 2
    im = Image.new("RGBA", (w, h), "#fff6dc")
    ImageDraw.Draw(im).line((0, h - 1, w, h - 1), fill="#d9c39a")
    for i, x in enumerate(letras):
        im.alpha_composite(x.crop((0, 2, x.width, 11)), ((w - x.width) // 2, 7 * i))
    return im


def vidraca(t, andares, tema):
    """O fundo inteiro: céu pelo vidro, morro, ferragem e as prateleiras."""
    alto = TOPO + ANDAR * andares + 4
    im = Image.new("RGB", (FUNDO, alto), t["vidro"][0])
    d = ImageDraw.Draw(im)
    for i, cor in enumerate(t["vidro"]):
        d.rectangle((0, alto * i // 3, FUNDO, alto), fill=cor)
    if tema == "noite":
        for i in range(90):
            x, y = int(acaso("ex", i) * FUNDO), int(acaso("ey", i) * alto * .8)
            d.point((x, y), fill="#e8d4ff" if acaso("ec", i) < .4 else "#7a5aa8")
    for x in range(FUNDO):
        for cor, base, a, p in ((t["mato2"], 30, 5, 71), (t["mato"], 20, 4, 47)):
            v = abs((x % p) - p / 2) / (p / 2)
            d.line((x, alto - base - round(a * (1 - v * v)), x, alto), fill=cor)
    for x in range(FUNDO - VAGA, -VAGA, -VAGA):
        for k in (0, 1, 5):
            d.line((x + 13 + k, TOPO + 26, x + 27 + k, TOPO + 6), fill=t["luz"])
        d.rectangle((x - 1, 0, x, alto), fill=t["ferro"])
    d.rectangle((0, 0, FUNDO, 4), fill=t["ferro"])
    d.line((0, 5, FUNDO, 5), fill=CONTORNO)
    for a in range(andares):
        y = TOPO + ANDAR * (a + 1) - 18
        d.rectangle((0, y, FUNDO, y + 17), fill=CONTORNO)
        d.rectangle((0, y + 1, FUNDO, y + 2), fill=t["tabua"][0])
        d.rectangle((0, y + 3, FUNDO, y + 15), fill=t["tabua"][1])
        d.line((0, y + 15, FUNDO, y + 15), fill=t["tabua"][2])
        for i in range(60):
            x = int(acaso("veio", a, i) * FUNDO)
            d.line((x, y + 5 + i % 10, x + 6, y + 5 + i % 10), fill=t["tabua"][2] if i % 3 == 0 else t["tabua"][1])
    d.rectangle((0, alto - 4, FUNDO, alto), fill=t["piso"])
    return im


def canteiro(tema, plantas, hoje, colunas=8):
    t, f = TEMAS[tema], Folha()
    mostra = plantas[:24]
    andares = max(8 // colunas, -(-len(mostra) // colunas))
    # sempre sobra lugar pra mais um, enquanto couber
    if len(mostra) == andares * colunas and len(mostra) < 24:
        andares += 1
    alto = TOPO + ANDAR * andares + 4
    f.por(f.usar(f.guardar(vidraca(t, andares, tema), "fundo"), -FUNDO))

    # cordão de luzinha
    f.estilo("@keyframes acende{0%,100%{opacity:1}50%{opacity:.35}}.luzinha{animation:acende 3s steps(4) infinite}")
    for i in range(FUNDO // 23):
        x, y, cor = -11 - i * 23, 8 + (i % 2) * 2, ("#ffe066", "#ff9cc4", "#8ff0c0")[i % 3]
        brilho = f'<circle cx="{x + 1}" cy="{y + 2}" r="7" fill="{cor}" opacity=".18"/>' if tema == "noite" else ""
        f.por(f'<g class="luzinha" style="animation-delay:-{i * .7 % 3:.1f}s">{brilho}<path d="M{x} {y}h2v3h-2z" fill="{cor}"/></g>')

    f.estilo("@keyframes para{0%,58%,100%{opacity:1}60%,98%{opacity:0}}@keyframes mexe{0%,58%,100%{opacity:0}60%,98%{opacity:1}}"
             ".pa{animation:para 1.7s steps(1) infinite}.me{opacity:0;animation:mexe 1.7s steps(1) infinite}"
             "@keyframes brilho{0%,100%{opacity:0}10%{opacity:1}20%{opacity:0}30%{opacity:1}45%{opacity:0}}.brilho{opacity:0;animation:brilho 2.6s steps(1) infinite}")
    vazio = arte("c_mudinha_vaso").crop((0, 13, 16, 24))
    ImageDraw.Draw(vazio).line((4, 0, 11, 0), fill="#5f3a30")
    for i in range(andares * colunas):
        andar, col = divmod(i, colunas)
        x, y = -col * VAGA - VAGA // 2, TOPO + ANDAR * (andar + 1) - 17
        if i >= len(mostra):
            f.por(f.usar(f.guardar(vazio, "vazio"), x - 8, y - vazio.height),
                  f.usar(f.guardar(escrever("vago", t["vaga"]), "vago"), x - 8, y + 2))
            continue
        p = mostra[i]
        qual = fase(p, hoje)
        if qual < 2:
            f.por(f'<path d="M{x + 9} {y - 9}h1v9h-1z" fill="{CONTORNO}"/><path d="M{x + 7} {y - 13}h6v5h-6z" fill="{CORES[p["planta"]]}"/>',
                  f.no_chao(("c_mudinha", "c_mudinha_vaso")[qual], x - 1, y))
        else:
            fantasia = FANTASIAS[int(acaso("fantasia", p["quem"]) * len(FANTASIAS))] if qual == 3 else None
            atraso = f' style="animation-delay:-{acaso("atraso", p["quem"]) * 1.7:.2f}s"'
            for parado, classe in ((True, "pa"), (False, "me")):
                chave = f.guardar(boneco(p, fantasia, parado), f"{classe}{i}")
                f.por(f.usar(chave, x - 24, y - 45, f' class="{classe}"{atraso}'))
        nome = etiqueta(p["quem"])
        f.por(f.usar(f.guardar(nome, f"n{i}"), x - nome.width // 2, y + 1 + (14 - nome.height) // 2))
        if i == 0:
            brilho = f.guardar(arte("p_brilho"), "p_brilho")
            for k, (dx, dy) in enumerate(((-15, -22), (12, -27), (-10, -8))):
                f.por(f'<g class="brilho" style="animation-delay:{k * .8:.1f}s">{f.usar(brilho, x + dx, y + dy)}</g>')

    # a dona Neide vem ver se já está no ponto. No celular não cabe
    if colunas > 4:
        x, y = -VAGA * colunas - 27, alto - 3
        f.estilo("@keyframes fala{0%,30%{opacity:0}31%,75%{opacity:1}76%,100%{opacity:0}}.fala{opacity:0;animation:fala 11s steps(1) infinite}")
        fala = balao("Tá no", "ponto?")
        f.por(f.no_chao("visita_neide", x, y), f'<g class="fala">{f.usar(f.guardar(fala, "fala"), x - 9, y - 43 - fala.height)}</g>')

    # e a abelha não paga aluguel
    a, b = f.guardar(arte("abelha_0"), "ab0"), f.guardar(arte("abelha_1"), "ab1")
    f.estilo("@keyframes voa{0%{transform:translate(-460px,8px)}20%{transform:translate(-330px,-6px)}40%{transform:translate(-240px,9px)}60%{transform:translate(-130px,-4px)}80%{transform:translate(-60px,8px)}100%{transform:translate(20px,-6px)}}"
             ".voa{animation:voa 24s linear -9s infinite}@keyframes a0{50%{opacity:0}}@keyframes a1{0%{opacity:0}50%{opacity:1}}.a0{animation:a0 .2s steps(1) infinite}.a1{opacity:0;animation:a1 .2s steps(1) infinite}")
    f.por(f'<g class="voa anda">{f.usar(a, 0, TOPO + 14, " class=\"a0\"")}{f.usar(b, 0, TOPO + 14, " class=\"a1\"")}</g>')
    return f.svg(alto, f"Estufa em pixel art com {len(plantas)} plantas de quem passou por aqui.")
