"""O balcão da horta: atende quem abre issue pra plantar ou arrancar."""
import json
import os
from pathlib import Path

from . import dados

PERFIL = "https://github.com/EnzuBR"
ARRANCAR = "https://github.com/EnzuBR/EnzuBR/issues/new?title=arrancar"
NOMES = {"berinjela": "Berinjela", "chuchu": "Chuchu", "jilo": "Jiló", "abobrinha": "Abobrinha", "beterraba": "Beterraba"}
# o que pode acompanhar "arrancar" sem virar outro assunto
ENFEITE = set("a o as os minha meu planta plantinha pe de vaso por favor".split())

CACHE = f"O desenho em {PERFIL} leva uns 5 minutos pra trocar, por causa do cache do GitHub."
PLANTOU = """{nome} na terra. Agora é esperar, que planta não responde a cobrança.

Com 2 dias vira vaso de barro, com 7 acorda com cara e com 30 ganha fantasia. Ninguém aqui explica a parte da cara.

""" + CACHE + f" Se bater arrependimento, dá pra [arrancar]({ARRANCAR})."
JA_TEM = f"""Você já tem {{nome}} no canteiro, e é uma planta por pessoa. A terra é pouca e a raposa não ajuda.

Pra trocar, [arranque a atual]({ARRANCAR}) e plante de novo. A idade volta pro zero."""
NAO_TEM = """Essa semente a horta não tem. Tem berinjela, chuchu, jiló, abobrinha e beterraba.

Abra outra issue com o título `plantar jiló`, por exemplo. Alguém precisa querer o jiló."""
ARRANCOU = "Arrancada. A terra agradece e não guarda mágoa.\n\n" + CACHE + " Quando quiser voltar, é só plantar outra."
NADA_PRA_ARRANCAR = "Procurei no canteiro e não achei planta sua. Mais fácil de arrancar, impossível."


def responder(numero, texto, motivo):
    issue = f"repos/{dados.REPO}/issues/{numero}"
    dados.gh(f"{issue}/comments", "--method", "POST", corpo={"body": texto})
    dados.gh(issue, "--method", "PATCH", corpo={"state": "closed", "state_reason": motivo})


def garantir_label():
    try:
        dados.gh(f"repos/{dados.REPO}/labels", "--method", "POST",
                 corpo={"name": dados.LABEL, "color": "6b3fa0", "description": "Planta de visita no canteiro do perfil"})
    except RuntimeError as erro:
        if "HTTP 422" not in str(erro):     # 422 é label que já existe
            raise


def quer_arrancar(p):
    resto = [x for x in p[1:] if x not in ENFEITE]
    return p[:1] == ["arrancar"] and (not resto or len(resto) == 1 and dados.qual_planta(resto) is not None)


def atender(evento):
    """Devolve True quando o canteiro precisa de desenho novo."""
    if evento.get("action") != "opened" or "issue" not in evento:
        return False
    issue = evento["issue"]
    numero, quem = int(issue["number"]), (issue.get("user") or {}).get("login", "")
    p = dados.palavras(issue["title"])
    arrancar = quer_arrancar(p)
    if not dados.LOGIN.fullmatch(quem) or not (arrancar or p[:1] == ["plantar"]):
        return False

    # o evento é uma foto antiga: numa reexecução, quem sabe se já foi atendida é a issue de agora
    agora = dados.gh(f"repos/{dados.REPO}/issues/{numero}")
    if any(x["name"].lower() == dados.LABEL for x in agora["labels"]):
        return True
    if agora["state"] != "open":
        return arrancar

    def dele():
        return [i for i in dados.issues_do_canteiro() if i["quem"].lower() == quem.lower() and i["numero"] != numero]

    if arrancar:
        minhas = dele()
        for i in minhas:
            dados.gh(f"repos/{dados.REPO}/issues/{i['numero']}/labels/{dados.LABEL}", "--method", "DELETE")
        responder(numero, ARRANCOU if minhas else NADA_PRA_ARRANCAR, "completed" if minhas else "not_planned")
        return bool(minhas)

    planta = dados.qual_planta(p[1:])
    if not planta:
        responder(numero, NAO_TEM, "not_planned")
        return False
    minhas = dele()
    if minhas:
        nome = NOMES.get(minhas[0]["planta"], "planta").lower()
        responder(numero, JA_TEM.format(nome=nome), "not_planned")
        return False
    garantir_label()
    dados.gh(f"repos/{dados.REPO}/issues/{numero}/labels", "--method", "POST", corpo={"labels": [dados.LABEL]})
    responder(numero, PLANTOU.format(nome=NOMES[planta]), "completed")
    return True


def principal():
    evento = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
    mudou = atender(evento)
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write(f"mudou={'sim' if mudou else 'nao'}\n")
