"""Tudo que a horta lê do GitHub, sempre pelo gh.

O canteiro não tem banco de dados: vale planta a issue com a label `canteiro`. Só quem tem escrita no
repositório põe label, então ninguém planta por fora.
"""
import json
import os
import re
import subprocess
import unicodedata
from datetime import datetime, timedelta, timezone
from difflib import SequenceMatcher

DONO = "EnzuBR"
REPO = os.environ.get("GITHUB_REPOSITORY") or f"{DONO}/{DONO}"
LABEL = "canteiro"
BRASILIA = timezone(timedelta(hours=-3))
LOGIN = re.compile(r"[A-Za-z0-9-]{1,39}")
NIVEL = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}

PLANTAS = ("berinjela", "chuchu", "jilo", "abobrinha", "beterraba")
# grafias longe demais pro difflib, e o que parece mas não é
APELIDOS = {**{p: p for p in PLANTAS}, "xuxu": "chuchu", "xuchu": "chuchu", "chuxu": "chuchu", "abobora": None}


def gh(*args, corpo=None):
    """Chama o gh sem shell. O corpo vai em JSON pela entrada padrão, e devolve o JSON da resposta."""
    entrada = None
    if corpo is not None:
        args += ("--input", "-")
        entrada = json.dumps(corpo)
    r = subprocess.run(["gh", "api", *args], input=entrada, capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        raise RuntimeError(f"gh api {args[0]}: {r.stderr.strip()}")
    return json.loads(r.stdout) if r.stdout.strip() else None


def github(consulta, **variaveis):
    return gh("graphql", corpo={"query": consulta, "variables": variaveis})["data"]


def calendario():
    d = github("query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{weeks{contributionDays{date weekday contributionCount contributionLevel}}}}}}", u=DONO)
    semanas = d["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return [[{"date": x["date"], "dia": x["weekday"], "n": x["contributionCount"], "nivel": NIVEL[x["contributionLevel"]]} for x in s["contributionDays"]] for s in semanas]


def palavras(titulo):
    """Só letras e números, sem acento e em minúscula."""
    sem_acento = "".join(c for c in unicodedata.normalize("NFKD", titulo) if not unicodedata.combining(c))
    return re.findall(r"[a-z0-9]+", sem_acento.lower())


def qual_planta(nomes):
    """A planta que a pessoa quis dizer, ou None. Tenta tudo junto e depois palavra por palavra."""
    for nome in ["".join(nomes), *nomes]:
        nota, certo = max((SequenceMatcher(None, nome, a).ratio(), a) for a in APELIDOS)
        if nota >= 0.74 and APELIDOS[certo]:
            return APELIDOS[certo]
    return None


def planta_do_titulo(titulo):
    p = palavras(titulo)
    return qual_planta(p[1:]) if p[:1] == ["plantar"] else None


def issues_do_canteiro():
    """Toda issue com a label, aberta ou fechada, da mais velha pra mais nova."""
    dono, nome = REPO.split("/")
    consulta = """query($dono:String!,$nome:String!,$label:String!,$depois:String){repository(owner:$dono,name:$nome){
      issues(first:100,after:$depois,labels:[$label],states:[OPEN,CLOSED],orderBy:{field:CREATED_AT,direction:ASC}){
        nodes{number title createdAt author{login}} pageInfo{hasNextPage endCursor}}}}"""
    todas, depois = [], None
    while True:
        pagina = github(consulta, dono=dono, nome=nome, label=LABEL, depois=depois)["repository"]["issues"]
        for i in pagina["nodes"]:
            quem = (i["author"] or {}).get("login", "")     # conta apagada vem sem autor
            if LOGIN.fullmatch(quem):
                quando = datetime.fromisoformat(i["createdAt"].replace("Z", "+00:00")).astimezone(BRASILIA)
                todas.append({"quem": quem, "planta": planta_do_titulo(i["title"]), "desde": quando.date().isoformat(), "numero": i["number"]})
        if not pagina["pageInfo"]["hasNextPage"]:
            return todas
        depois = pagina["pageInfo"]["endCursor"]


def plantas():
    """Uma por pessoa, valendo a primeira que ela plantou, com a mais nova na frente."""
    por_pessoa = {}
    for i in issues_do_canteiro():
        if i["planta"]:
            por_pessoa.setdefault(i["quem"].lower(), i)
    return sorted(por_pessoa.values(), key=lambda i: i["numero"], reverse=True)
