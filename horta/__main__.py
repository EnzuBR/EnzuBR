"""python -m horta desenha SAIDA/ [cache-calendario.json]
python -m horta atende"""
import json
import sys
from datetime import datetime
from pathlib import Path
from xml.etree import ElementTree

from . import dados


def desenha(saida, guardado=None):
    from .canteiro import canteiro
    from .roca import roca

    if guardado and guardado.exists():
        semanas = json.loads(guardado.read_text(encoding="utf-8"))
    else:
        semanas = dados.calendario()
        if guardado:
            guardado.write_text(json.dumps(semanas), encoding="utf-8")
    plantas, hoje = dados.plantas(), datetime.now(dados.BRASILIA).date()

    # primeiro desenha e confere tudo, depois grava: ou saem os seis ou não sai nenhum
    prontos = {}
    for tema in ("dia", "noite"):
        prontos[f"roca-{tema}"] = roca(tema, semanas, plantas, hoje)
        prontos[f"canteiro-{tema}"] = canteiro(tema, plantas, hoje, 8)
        prontos[f"canteiro-cel-{tema}"] = canteiro(tema, plantas, hoje, 4)
    for svg in prontos.values():
        ElementTree.fromstring(svg)
    saida.mkdir(parents=True, exist_ok=True)
    for nome, svg in prontos.items():
        (saida / f"{nome}.svg").write_text(svg, encoding="utf-8", newline="\n")
        print(f"{nome}.svg", len(svg.encode()) // 1024, "KB")


def principal(args):
    if args[:1] == ["desenha"] and len(args) in (2, 3):
        desenha(*map(Path, args[1:]))
    elif args == ["atende"]:
        from .atende import principal as atende
        atende()
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    principal(sys.argv[1:])
