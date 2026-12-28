"""Sprites, letra em pixel e o SVG que junta tudo.

As medidas estão em pixels de arte, e cada um ocupa 2 x 2 na tela. Os desenhos vão embutidos no
SVG, porque o GitHub não deixa imagem buscar nada de fora.
"""
import base64
import hashlib
import io
from functools import cache
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

ARTE = Path(__file__).parent / "arte"
CONTORNO = "#231c35"

ESTILO = """image{image-rendering:pixelated}.l{image-rendering:auto}
@media(prefers-reduced-motion:reduce){*{animation:none!important}.anda{display:none}}
"""


@cache
def arte(nome):
    return Image.open(ARTE / f"{nome}.png").convert("RGBA")


def tem_arte(nome):
    return (ARTE / f"{nome}.png").exists()


def png(im):
    """PNG com paleta, que é o que deixa pixel art pequena."""
    im = im.convert("RGBA")
    b = im.tobytes()
    pontos = [tuple(b[i:i + 4]) for i in range(0, len(b), 4)]
    cores = sorted({p for p in pontos if p[3]})
    buf = io.BytesIO()
    if len(cores) < 256:
        qual = {c: i + 1 for i, c in enumerate(cores)}
        p = Image.new("P", im.size)
        p.putdata([qual.get(c, 0) for c in pontos])
        p.putpalette([0, 0, 0] + [v for c in cores for v in c[:3]])
        p.save(buf, "PNG", optimize=True, transparency=bytes([0] + [c[3] for c in cores]))
    else:
        im.save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


class Folha:
    """Junta os pedaços do SVG. Cada desenho entra uma vez só e é repetido com <use>."""

    def __init__(self):
        self.css, self.defs, self.corpo, self.chaves = [ESTILO], [], [], set()

    def guardar(self, im, chave=None, w=None, h=None, liso=False):
        chave = chave or f"x{len(self.chaves)}"
        if chave not in self.chaves:
            self.chaves.add(chave)
            classe = ' class="l"' if liso else ""
            self.defs.append(f'<image id="{chave}" width="{w or im.width}" height="{h or im.height}" href="{png(im)}"{classe}/>')
        return chave

    def usar(self, chave, x=0, y=0, extra=""):
        px, py = (f' x="{x}"' if x else ""), (f' y="{y}"' if y else "")
        return f'<use href="#{chave}"{px}{py}{extra}/>'

    def no_chao(self, nome, x=0, y=0, extra=""):
        """O desenho com o meio da base em (x, y)."""
        im = arte(nome)
        return self.usar(self.guardar(im, nome), x - im.width // 2, y - im.height, extra)

    def estilo(self, css):
        if css not in self.css:
            self.css.append(css)

    def por(self, *pedacos):
        self.corpo += pedacos

    def svg(self, altura, legenda, por_cima=""):
        """O zero fica na beirada direita: quando a tela aperta, some a ponta esquerda."""
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="100%" height="{altura * 2}" role="img" aria-label="{legenda}">\n'
                f'<style>{"".join(self.css)}</style>\n<defs>{"".join(self.defs)}</defs>\n'
                f'<svg x="100%" overflow="visible"><g transform="scale(2)">{"".join(self.corpo)}</g></svg>\n{por_cima}</svg>\n')


# ------------------------------------------------------------------ letras
@cache
def fonte(nome):
    # o corpo em que cada fonte cai certinho na grade de pixels
    return ImageFont.truetype(str(ARTE / f"{nome}.woff"), {"Tiny5": 8, "Jersey10": 1400 / 75}[nome])


def _mascara(txt, nome, base, alto):
    f = fonte(nome)
    m = Image.new("1", (int(f.getlength(txt)) + 6, alto), 0)
    d = ImageDraw.Draw(m)
    d.fontmode = "1"
    d.text((2, base), txt, font=f, fill=1, anchor="ls")
    return m.convert("L")


def largura(txt):
    caixa = _mascara(txt, "Tiny5", 9, 13).getbbox()
    return caixa[2] - caixa[0] if caixa else 0


def escrever(txt, cor, contorno=None):
    """Texto miúdo. A altura é sempre a mesma, com a linha de base no 9, pra palavra nenhuma pular."""
    m = _mascara(txt, "Tiny5", 9, 13)
    im = Image.new("RGBA", m.size)
    if contorno:
        borda = Image.new("L", m.size)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                borda = ImageChops.lighter(borda, ImageChops.offset(m, dx, dy))
        im.paste(contorno, mask=borda)
    im.paste(cor, mask=m)
    x0, _, x1, _ = im.getbbox()
    return im.crop((x0, 0, x1, 13))


def linha(txt, cor):
    """Uma linha comprida na letra dos títulos do jogo. Vai no triplo do tamanho, e o navegador alisa."""
    m = _mascara(txt, "Jersey10", 13, 18)
    im = Image.new("RGBA", m.size)
    im.paste(cor, mask=m)
    return im.resize((im.width * 3, im.height * 3), 0), im.width, im.height


def tabua(*linhas, pes=11):
    """Tabuleta de madeira com pés."""
    letras = [escrever(x, "#fff6dc") for x in linhas]
    w, h = max(x.width for x in letras) + 8, 8 * len(letras) + 4
    im = Image.new("RGBA", (w, h + pes))
    d = ImageDraw.Draw(im)
    for x in (5, w - 9) if pes else ():
        d.rectangle((x, h - 1, x + 3, h + pes - 1), fill=CONTORNO)
        d.rectangle((x + 1, h - 1, x + 2, h + pes - 2), fill="#8a5742")
    d.rectangle((0, 0, w - 1, h - 1), fill=CONTORNO)
    d.rectangle((1, 1, w - 2, h - 2), fill="#a86a3c")
    d.line((1, 1, w - 2, 1), fill="#dca772")
    d.line((1, h - 2, w - 2, h - 2), fill="#7a4a2c")
    for canto in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
        im.putpixel(canto, (0, 0, 0, 0))
    for i, x in enumerate(letras):
        im.alpha_composite(x, ((w - x.width) // 2, i * 8))
    return im


def balao(*linhas):
    """Balão de fala, com o bico pra baixo e à esquerda."""
    letras = [escrever(x, CONTORNO) for x in linhas]
    w, h = max(x.width for x in letras) + 8, 8 * len(letras) + 5
    im = Image.new("RGBA", (w, h + 3))
    d = ImageDraw.Draw(im)
    d.rectangle((1, 0, w - 2, h - 1), fill=CONTORNO)
    d.rectangle((0, 1, w - 1, h - 2), fill=CONTORNO)
    d.rectangle((1, 1, w - 2, h - 2), fill="#ffffff")
    for i, meia in enumerate((3, 2, 1)):
        d.line((8, h - 1 + i, 8 + 2 * meia, h - 1 + i), fill=CONTORNO)
        if meia > 1:
            d.line((9, h - 1 + i, 7 + 2 * meia, h - 1 + i), fill="#ffffff")
    for i, x in enumerate(letras):
        im.alpha_composite(x, (4, i * 8 + 1))
    return im


def acaso(*de_que):
    """Número entre 0 e 1 que é sempre o mesmo pra mesma coisa."""
    return int(hashlib.sha256(repr(de_que).encode()).hexdigest()[:12], 16) / 16**12
