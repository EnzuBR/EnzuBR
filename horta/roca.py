"""A roça do topo do perfil: o calendário de contribuições do GitHub, um pé por dia.

O desenho é ancorado na direita, onde fica a semana de agora. Quando a tela aperta, some a ponta
esquerda, que é a parte mais velha.
"""
from collections import Counter

from PIL import Image, ImageDraw

from .pincel import CONTORNO, Folha, acaso, arte, escrever, linha, tabua, tem_arte

TERRA = 86                          # onde acaba a grama
LINHAS = [8, 8, 9, 9, 9, 10, 10]    # altura de cada dia da semana, de domingo a sábado
LETREIRO = 158                      # onde começa a faixa das notícias
ALTURA = 172
COL = 8                             # largura de uma semana
FUNDO = 640                         # largura do desenho inteiro
VOLTA = FUNDO + 60                  # quanto anda quem atravessa a tela
MESES = "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split()

TEMAS = {
    "dia": dict(celeiro="celeiro_1", beri="beri", nuvem="", sulco="#5f3a30", mes="#c08a63", faixa=CONTORNO, borda="#3f3359", letra="#ffe14d", sombra="#4a2c26"),
    "noite": dict(celeiro="celeiro_3", beri="beri_noite", nuvem="_noite", sulco="#3c2558", mes="#a583d6", faixa="#0f0820", borda="#4a2478", letra="#e3b0ff", sombra="#33204c"),
}


def pes(dia):
    """Onde pisa quem está plantado na linha do dia (0 = domingo)."""
    return TERRA + sum(LINHAS[:dia + 1]) - 2


def plantacao(semanas, tema):
    """A lavoura em pares de quadros, parada e no vento, de três em três semanas."""
    t = TEMAS[tema]
    dias = [d for s in semanas for d in s]
    recordes = {d["date"] for d in sorted(dias, key=lambda d: (-d["n"], d["date"]))[:3] if d["n"]}
    vazia = [not any(d["n"] for d in s) for s in semanas]
    grupos = []
    for g in range(0, len(semanas), 3):
        quadros = []
        for vento in ("", "_vento"):
            im = Image.new("RGBA", (3 * COL + 2, 82))
            px = ImageDraw.Draw(im)
            for c in range(g, min(g + 3, len(semanas))):
                x = (c - g) * COL
                for d in semanas[c]:
                    y = pes(d["dia"]) - TERRA + 14
                    if d["n"]:
                        nome = "p5" if d["date"] in recordes else f"p{d['nivel']}"
                        px.line((x + 1, y, x + 6, y), fill=t["sombra"])
                    elif vazia[c] and acaso("mato", d["date"]) < 0.3:
                        nome = ["mato1", "mato3", "mato1", "mato2", "mato3", "pedra"][int(acaso("qual", d["date"]) * 6)]
                    else:
                        px.line((x + 3, y - 1, x + 4, y - 1), fill=t["sulco"])
                        continue
                    p = arte(nome + vento if tem_arte(nome + vento) else nome)
                    im.alpha_composite(p, (x, y - p.height + (0 if d["n"] else 1)))
            quadros.append(im)
        grupos.append(((g - len(semanas)) * COL, quadros))
    return grupos, recordes, vazia


def maior_folga(vazia):
    """O meio da maior sequência de semanas sem nada, que é onde faz falta um espantalho."""
    melhor = (0, 0)
    ini = None
    for i, v in enumerate([*vazia, False]):
        if v and ini is None:
            ini = i
        elif not v and ini is not None:
            melhor = max(melhor, (i - ini, ini))
            ini = None
    tam, ini = melhor
    return ini + tam / 2 if tam >= 6 else None


def noticias(semanas, plantas, hoje):
    """As manchetes do letreiro. Todo número daqui é de verdade."""
    dias = [d for s in semanas for d in s]
    total = sum(d["n"] for d in dias)
    if not total:
        return ["Terra descansando. A raposa garante que está tudo sob controle."]

    def mil(n):
        return f"{n:,}".replace(",", ".")

    maior = max(dias, key=lambda d: (d["n"], d["date"]))
    ativos = sum(d["n"] > 0 for d in dias)
    mes = Counter()
    for d in dias:
        mes[d["date"][:7]] += d["n"]
    cheio = max(mes, key=lambda m: (mes[m], m))
    zerados = [m for m in mes if not mes[m] and m != hoje.isoformat()[:7]]

    def nome(m):
        return MESES[int(m[5:]) - 1]

    s = [f"Safra dos últimos 12 meses: {mil(total)} contribuições.",
         f"{nome(cheio).capitalize()} puxou {mil(mes[cheio])} e pediu aumento.",
         f"Recorde: {mil(maior['n'])} num dia só, em {maior['date'][8:]}/{maior['date'][5:7]}. A enxada entrou com atestado."]
    if zerados:
        s.append(f"Procurado pela reportagem, {nome(zerados[-1])} não quis explicar o mato.")
    s.append(f"Foram {ativos} dias de colheita e {len(dias) - ativos} de folga. A raposa aprovou a escala.")
    if plantas:
        quantas = f"já são {mil(len(plantas))} plantas" if len(plantas) > 1 else "uma planta"
        s.append(f"Na estufa das visitas, {quantas}. A mais nova é de @{plantas[0]['quem']}.")
    s.append("Barraca nova oferece degustação e arrependimento.")
    return s


def roca(tema, semanas, plantas, hoje):
    t, f = TEMAS[tema], Folha()
    grupos, recordes, vazia = plantacao(semanas, tema)

    f.por(f.usar(f.guardar(arte(f"fundo_{tema}"), "fundo"), -FUNDO))

    if tema == "noite":
        for i, (x, a, b, dur) in enumerate(((-86, -9, 13, 11), (-232, 12, -10, 14), (-400, -12, 9, 17))):
            f.estilo(f"@keyframes luz{i}{{from{{transform:rotate({a}deg)}}to{{transform:rotate({b}deg)}}}}.luz{i}{{animation:luz{i} {dur}s ease-in-out infinite alternate}}")
            f.por(f'<g transform="translate({x},{TERRA - 8})"><path class="luz{i}" d="M-2 0L-18-120H18L2 0Z" fill="#c080f0" opacity=".17" transform="rotate({a})"/></g>')
        # a lua pisca pra quem ficar olhando
        f.estilo("@keyframes pisca{0%,93%{opacity:0}94%,97%{opacity:1}98%,100%{opacity:0}}.pisca{opacity:0;animation:pisca 9s steps(1) infinite}")
        f.por('<g class="pisca"><path d="M-150 21h2v5h-2z" fill="#c98af0"/><path d="M-151 24h4v1h-4z" fill="#5f2886"/></g>')

    # nuvens: um pixel por vez, como no jogo
    f.estilo(f"@keyframes passa{{from{{transform:translateX(-{VOLTA}px)}}to{{transform:none}}}}")
    for i, (y, dur, atraso) in enumerate(((13, 150, -96), (27, 190, -40), (20, 230, -170))):
        n = f"nuvem_{i}{t['nuvem']}"
        f.estilo(f".nuvem{i}{{animation:passa {dur}s steps({VOLTA}) {atraso}s infinite}}")
        f.por(f'<g class="nuvem{i}">{f.usar(f.guardar(arte(n), n), 20, y)}</g>')
    if tema == "noite":
        f.estilo(f".orbita{{animation:passa 70s steps({VOLTA}) -22s infinite}}")
        f.por(f'<g class="orbita anda">{f.no_chao("c_satelite", 30, 36)}</g>')

    # o que fica parado na beira da cerca
    f.por(f.no_chao("c_estufa", -470, TERRA + 4), f.no_chao("c_boteco", -334, TERRA + 2), f.no_chao("c_barraca", -240, TERRA + 4), f.no_chao(t["celeiro"], -28, TERRA + 2))
    placa = tabua("HORTA", "DO ENZO")
    f.por(f.usar(f.guardar(placa, "placa"), -136 - placa.width // 2, TERRA + 3 - placa.height))

    # a Kombi passa a cada tanto
    f.estilo(f"@keyframes kombi{{0%{{transform:translateX(-{VOLTA}px)}}62%,100%{{transform:none}}}}@keyframes treme{{50%{{transform:translateY(-1px)}}}}"
             f".kombi{{animation:kombi 46s steps({VOLTA}) -9s infinite}}.treme{{animation:treme .5s steps(1) infinite}}")
    f.por(f'<g class="kombi anda"><g class="treme">{f.no_chao("c_kombi", 30, TERRA + 5)}</g></g>')

    # os três da firma
    f.estilo("@keyframes vai{0%,4%{transform:none}46%,54%{transform:translateX(var(--v))}96%,100%{transform:none}}"
             "@keyframes vira{0%,50%{transform:none}50.01%,100%{transform:scaleX(-1)}}@keyframes passo{50%{transform:translateY(-1px)}}"
             ".passo{animation:passo .44s steps(1) infinite}")
    for i, (quem, x, y, vai, dur) in enumerate((("fazendeiro_zeba", -190, 7, 24, 15), ("fazendeiro_kike", -276, 6, -24, 17), ("fazendeiro_sid", -402, 8, 36, 19))):
        lado = "" if vai > 0 else ' transform="scale(-1,1)"'
        f.estilo(f".g{i}{{--v:{vai}px;animation:vai {dur}s linear infinite}}.v{i}{{animation:vira {dur}s steps(1) infinite}}")
        f.por(f'<g transform="translate({x},{TERRA + y})"><g class="g{i}"><path d="M-7 0h14v1h-14z" fill="{t["sombra"]}" opacity=".5"/><g{lado}><g class="v{i}"><g class="passo">{f.no_chao(quem)}</g></g></g></g></g>')

    # a raposa dorme o turno inteiro
    f.estilo("@keyframes zz{0%{transform:none;opacity:0}8%{opacity:1}70%{opacity:1}90%,100%{transform:translate(6px,-15px);opacity:0}}.zz{opacity:0;animation:zz 3.2s steps(12) infinite}.zz+.zz{animation-delay:1.6s}")
    z = f.no_chao("p_z", -50, TERRA - 8)
    f.por(f.no_chao("raposa_dorme", -62, TERRA + 9), f'<g class="zz">{z}</g><g class="zz">{z}</g>')

    # ela
    a, b, c = (f.guardar(arte(f"{t['beri']}_{q}"), f"beri_{q}") for q in "abc")
    f.estilo("@keyframes pula{0%,56%,100%{transform:none}60%,68%{transform:translateY(-3px)}64%{transform:none}72%{transform:none}}"
             "@keyframes qa{0%,54%{opacity:0}55%,76%{opacity:1}77%,100%{opacity:0}}@keyframes qb{0%,54%{opacity:1}55%,76%{opacity:0}77%,100%{opacity:1}}@keyframes qc{0%,20%{opacity:0}21%,23%{opacity:1}24%,100%{opacity:0}}"
             ".pula{animation:pula 4s steps(1) infinite}.qa{animation:qa 4s steps(1) infinite;opacity:0}.qb{animation:qb 4s steps(1) infinite}.qc{animation:qc 4s steps(1) infinite;opacity:0}")
    quadros = "".join(f.usar(q, -24, -45, f' class="{classe}"') for q, classe in ((b, "qb"), (c, "qc"), (a, "qa")))
    f.por(f'<g transform="translate(-98,{TERRA + 9})"><path d="M-14-1h28v2h-28z" fill="{t["sombra"]}" opacity=".5"/><g class="pula">{quadros}</g></g>')

    # a lavoura, com uma rajada de vento que atravessa de ponta a ponta
    f.estilo("@keyframes va{0%,100%{opacity:1}2%,7%,11%,15%{opacity:0}8%,16%{opacity:1}}@keyframes vb{0%,100%{opacity:0}2%,7%,11%,15%{opacity:1}8%,16%{opacity:0}}"
             ".va{animation:va 7s steps(1) infinite}.vb{animation:vb 7s steps(1) infinite;opacity:0}")
    for i, (x, (q0, q1)) in enumerate(grupos):
        atraso = f' style="animation-delay:{i * 0.13:.2f}s"'
        f.por(f.usar(f.guardar(q0), x, TERRA - 14, ' class="va"' + atraso), f.usar(f.guardar(q1), x, TERRA - 14, ' class="vb"' + atraso))
    folga = maior_folga(vazia)
    if folga is not None:
        x = round((folga - len(semanas)) * COL)
        f.por(f'<path d="M{x - 6} {pes(5)}h13v1h-13z" fill="{t["sombra"]}"/>', f.no_chao("c_espantalho", x, pes(5) + 1))

    # quanto deu em cada um dos últimos dias de colheita
    ultimos = [(c, d) for c, s in enumerate(semanas) for d in s if d["n"]][-9:]
    volta = 1.1 * len(ultimos) + 3
    fim = 1.5 / volta * 100
    f.estilo(f"@keyframes sobe{{0%{{transform:none;opacity:1}}{fim * .8:.1f}%{{opacity:1}}{fim:.1f}%,100%{{transform:translateY(-12px);opacity:0}}}}.sobe{{opacity:0;animation:sobe {volta:.1f}s steps(10) infinite}}")
    for i, (c, d) in enumerate(ultimos):
        im = escrever(f"+{d['n']}", "#ffffff", CONTORNO)
        x = min(-im.width - 1, (c - len(semanas)) * COL + 4 - im.width // 2)
        f.por(f'<g class="sobe" style="animation-delay:{i * 1.1:.1f}s">{f.usar(f.guardar(im), x, pes(d["dia"]) - 23)}</g>')
    # e um brilho em quem bateu recorde
    f.estilo("@keyframes brilho{0%,100%{opacity:0}10%{opacity:1}20%{opacity:0}30%{opacity:1}45%{opacity:0}}.brilho{opacity:0;animation:brilho 2.6s steps(1) infinite}")
    f.guardar(arte("p_brilho"), "p_brilho")
    for i, (c, d) in enumerate((c, d) for c, s in enumerate(semanas) for d in s if d["date"] in recordes):
        x, y = (c - len(semanas)) * COL, pes(d["dia"])
        for k, (dx, dy) in enumerate(((-1, -12), (6, -8))):
            f.por(f'<g class="brilho" style="animation-delay:{i * .7 + k * .9:.1f}s">{f.usar("p_brilho", x + dx, y + dy)}</g>')

    # em que mês cada coisa aconteceu
    antes = None
    for c, s in enumerate(semanas):
        m = s[0]["date"][5:7]
        if antes and m != antes and c < len(semanas) - 1:
            f.por(f.usar(f.guardar(escrever(MESES[int(m) - 1][:3], t["mes"]), f"m{m}"), (c - len(semanas)) * COL + 1, LETREIRO - 11))
        antes = m

    # o letreiro começa pela esquerda, pra quem desligou a animação ler a primeira manchete inteira
    im, w, h = linha("     ".join(noticias(semanas, plantas, hoje)) + "     ", t["letra"])
    f.guardar(im, "letra", w, h, liso=True)
    f.estilo(f"@keyframes corre{{to{{transform:translateX(-{w}px)}}}}.corre{{animation:corre {w / 42:.0f}s linear infinite}}")
    copias = "".join(f.usar("letra", i * w) for i in range(-(-1300 // w) + 1))
    faixa = (f'<svg y="{LETREIRO * 2}" width="100%" height="{(ALTURA - LETREIRO) * 2}"><path d="M0 0h2000v28H0z" fill="{t["faixa"]}"/><path d="M0 0h2000v2H0z" fill="{t["borda"]}"/>'
             f'<g transform="translate(12,6)"><g class="corre">{copias}</g></g></svg>\n')
    return f.svg(ALTURA, "Fazenda em pixel art. Cada pé de berinjela é um dia de contribuição no GitHub.", faixa)
