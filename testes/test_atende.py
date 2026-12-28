"""python -m unittest discover testes"""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from horta import atende, dados  # noqa: E402


class GitHubFalso:
    """Um repositório de mentira atrás de subprocess.run, com páginas de 2 issues."""

    def __init__(self):
        self.issues, self.labels, self.escritas, self.comentarios = {}, set(), [], {}

    def abrir(self, titulo, quem="visita", label=False, criada="2026-12-01T12:00:00Z"):
        n = len(self.issues) + 1
        self.issues[n] = {"number": n, "title": titulo, "user": {"login": quem}, "state": "open", "state_reason": None,
                          "labels": [{"name": "canteiro"}] if label else [], "createdAt": criada}
        return n

    def evento(self, n):
        return json.loads(json.dumps({"action": "opened", "issue": self.issues[n]}))

    def tem_label(self, n):
        return any(x["name"] == "canteiro" for x in self.issues[n]["labels"])

    def run(self, args, input=None, **opcoes):
        assert isinstance(args, list) and args[:2] == ["gh", "api"] and not opcoes.get("shell")
        caminho, corpo = args[2], json.loads(input) if input else None
        metodo = args[args.index("--method") + 1] if "--method" in args else "GET"
        if caminho == "graphql":
            return self.ok({"data": {"repository": {"issues": self.pagina(corpo["variables"])}}})
        if metodo != "GET":
            self.escritas.append((metodo, caminho, corpo))
        if caminho.endswith("/labels") and "/issues/" not in caminho:
            if corpo["name"] in self.labels:
                return subprocess.CompletedProcess(args, 1, "", "gh: Validation Failed (HTTP 422)")
            self.labels.add(corpo["name"])
            return self.ok({})
        n, resto = re.fullmatch(r"repos/EnzuBR/EnzuBR/issues/(\d+)(/.*)?", caminho).groups()
        issue = self.issues[int(n)]
        if metodo == "GET":
            return self.ok(issue)
        if metodo == "PATCH":
            issue.update(corpo)
        elif resto == "/comments":
            self.comentarios.setdefault(int(n), []).append(corpo["body"])
        elif resto == "/labels":
            assert set(corpo["labels"]) <= self.labels, "label usada antes de existir"
            issue["labels"] += [{"name": x} for x in corpo["labels"]]
        elif metodo == "DELETE" and resto == "/labels/canteiro":
            issue["labels"] = []
        else:
            raise AssertionError(caminho)
        return self.ok({})

    def pagina(self, v):
        assert v["label"] == "canteiro"
        todas = [i for n, i in self.issues.items() if self.tem_label(n)]
        ini = int(v["depois"] or 0)
        return {"nodes": [{"number": i["number"], "title": i["title"], "createdAt": i["createdAt"], "author": i["user"]} for i in todas[ini:ini + 2]],
                "pageInfo": {"hasNextPage": ini + 2 < len(todas), "endCursor": str(ini + 2)}}

    @staticmethod
    def ok(x):
        return subprocess.CompletedProcess([], 0, json.dumps(x), "")


class Base(unittest.TestCase):
    def setUp(self):
        self.g = GitHubFalso()
        for p in (mock.patch.object(subprocess, "run", self.g.run), mock.patch.object(dados, "REPO", "EnzuBR/EnzuBR")):
            p.start()
            self.addCleanup(p.stop)

    def atender(self, titulo, quem="visita"):
        n = self.g.abrir(titulo, quem)
        return n, atende.atender(self.g.evento(n))

    def fechada(self, n, motivo, texto):
        self.assertEqual((self.g.issues[n]["state"], self.g.issues[n]["state_reason"]), ("closed", motivo))
        self.assertEqual(self.g.comentarios[n], [texto])


class Titulos(unittest.TestCase):
    def test_grafias(self):
        casos = {
            "berinjela": ["plantar berinjela", "  PLANTAR:   Berinjela!!! ", "plantar beringela", "plantar berigela", "plantar brinjela",
                          "plantar berijela", "plantar uma berinjela", "plantar berinjelas", "“plantar” berinjéla"],
            "chuchu": ["plantar chuchu", "plantar xuxu", "plantar xuchu", "plantar chuchú", "plantar chucu"],
            "jilo": ["plantar jiló", "plantar JILO", "plantar gilo", "plantar um pé de jiló", "plantar jilo\u0301"],
            "abobrinha": ["plantar abobrinha", "plantar aboborinha", "plantar abobrina", "plantar abrobrinha"],
            "beterraba": ["plantar beterraba", "plantar beteraba", "plantar betarraba", "plantar bete-rraba"],
            None: ["plantar", "plantar abóbora", "plantar tomate", "plantar milho", "plantar batata", "plantar quiabo", "plantar pepino",
                   "plantar cenoura", "plantar 🍆", "berinjela", "transplantar berinjela", "", "quero plantar jiló"],
        }
        for certo, titulos in casos.items():
            for t in titulos:
                with self.subTest(t):
                    self.assertEqual(dados.planta_do_titulo(t), certo)


class Atendimento(Base):
    def test_planta_boa(self):
        n, mudou = self.atender("Plantar jiló")
        self.assertTrue(mudou and self.g.tem_label(n))
        self.fechada(n, "completed", atende.PLANTOU.format(nome="Jiló"))
        for parte in ("2 dias", "7 ", "30 ", "5 minutos", atende.PERFIL, atende.ARRANCAR):
            self.assertIn(parte, self.g.comentarios[n][0])

    def test_label_que_ja_existe(self):
        self.g.labels.add("canteiro")
        n, _ = self.atender("plantar chuchu")
        self.assertTrue(self.g.tem_label(n))

    def test_outro_erro_do_gh_nao_passa_batido(self):
        falha = subprocess.CompletedProcess([], 1, "", "HTTP 403")
        with mock.patch.object(subprocess, "run", lambda *a, **k: falha), self.assertRaises(RuntimeError):
            atende.garantir_label()

    def test_quem_ja_tem(self):
        for i in range(3):      # empurra a dela pra segunda página
            self.g.abrir("plantar chuchu", f"outro{i}", label=True)
        velha = self.g.abrir("plantar berinjela", "Visita", label=True)
        self.g.issues[velha]["state"] = "closed"
        n, mudou = self.atender("plantar jiló", "visita")
        self.assertFalse(mudou or self.g.tem_label(n))
        self.fechada(n, "not_planned", atende.JA_TEM.format(nome="berinjela"))
        self.assertIn(atende.ARRANCAR, self.g.comentarios[n][0])

    def test_legume_que_nao_tem(self):
        for titulo in ("plantar tomate", "plantar"):
            n, mudou = self.atender(titulo)
            self.assertFalse(mudou or self.g.tem_label(n))
            self.fechada(n, "not_planned", atende.NAO_TEM)

    def test_arrancar_so_as_dele(self):
        minhas = [self.g.abrir("plantar jiló", label=True), self.g.abrir("título editado", label=True)]
        alheia = self.g.abrir("plantar jiló", "vizinho", label=True)
        n, mudou = self.atender("Arrancar!")
        self.assertTrue(mudou)
        self.assertEqual([self.g.tem_label(x) for x in (*minhas, alheia)], [False, False, True])
        self.fechada(n, "completed", atende.ARRANCOU)
        novo, _ = self.atender("plantar chuchu")
        self.assertTrue(self.g.tem_label(novo))

    def test_arrancar_sem_ter(self):
        alheia = self.g.abrir("plantar jiló", "vizinho", label=True)
        n, mudou = self.atender("arrancar")
        self.assertFalse(mudou)
        self.assertTrue(self.g.tem_label(alheia))
        self.fechada(n, "not_planned", atende.NADA_PRA_ARRANCAR)

    def test_conversa_com_o_dono_fica_quieta(self):
        for titulo in ("Oi, vi seu jogo", "arrancar os cabelos com esse bug", "transplantar", "", "🍆"):
            n, mudou = self.atender(titulo)
            self.assertFalse(mudou)
            self.assertEqual(self.g.issues[n]["state"], "open")
        self.assertEqual(self.g.escritas, [])

    def test_titulo_malicioso(self):
        for titulo in ("plantar $(rm -rf /)", "plantar \"; rm -rf / #'", "plantar `id`\nmudou=sim\n@everyone", "plantar ${{ github.token }}",
                       "plantar {nome.__class__}", "plantar <script>alert(1)</script>"):
            n, mudou = self.atender(titulo)
            self.assertFalse(mudou)
            self.fechada(n, "not_planned", atende.NAO_TEM)
        n, _ = self.atender("plantar jiló $(rm -rf /) \"'\n@everyone")
        self.fechada(n, "completed", atende.PLANTOU.format(nome="Jiló"))

    def test_login_estranho(self):
        for quem in ("a b", "x\n", "<b>", "", "a" * 40):
            self.atender("plantar jiló", quem)
        self.assertEqual(self.g.escritas, [])

    def test_reexecucao(self):
        self.g.abrir("plantar chuchu", "dono-de-planta", label=True)
        for titulo, quem in (("plantar jiló", "a"), ("plantar tomate", "b"), ("plantar jiló", "dono-de-planta"), ("arrancar", "dono-de-planta"), ("arrancar", "c")):
            with self.subTest(titulo, quem=quem):
                n = self.g.abrir(titulo, quem)
                evento = self.g.evento(n)
                atende.atender(evento)
                antes = len(self.g.escritas)
                atende.atender(evento)
                self.assertEqual(len(self.g.escritas), antes)

    def test_reexecucao_com_label_e_aberta(self):
        n = self.g.abrir("plantar jiló", label=True)
        atende.atender(self.g.evento(n))
        self.assertEqual(self.g.escritas, [])

    def test_pelo_arquivo_do_evento(self):
        n = self.g.abrir("plantar jiló\nmudou=nao")
        with tempfile.TemporaryDirectory() as pasta:
            evento, saida = Path(pasta, "evento.json"), Path(pasta, "saida")
            evento.write_text(json.dumps(self.g.evento(n)), encoding="utf-8")
            with mock.patch.dict(os.environ, GITHUB_EVENT_PATH=str(evento), GITHUB_OUTPUT=str(saida)):
                atende.principal()
            self.assertEqual(saida.read_text(encoding="utf-8"), "mudou=sim\n")
        self.assertTrue(self.g.tem_label(n))

    def test_textos(self):
        for texto in (atende.PLANTOU, atende.JA_TEM, atende.NAO_TEM, atende.ARRANCOU, atende.NADA_PRA_ARRANCAR):
            self.assertNotRegex(texto, "[\u2013\u2014\U0001f000-\U0001ffff]")


class Canteiro(Base):
    def test_plantas(self):
        self.g.abrir("plantar jiló", "ana", label=True, criada="2026-12-02T02:59:00Z")     # ainda dia 1 em São Paulo
        self.g.abrir("plantar chuchu", "ANA", label=True)
        self.g.abrir("plantar xuxu", "bia", label=True)
        self.g.abrir("plantar beterraba", "sem-label")
        self.g.abrir("outro assunto", "caio", label=True)
        self.g.abrir("plantar beringela", "duda", label=True)
        self.g.issues[self.g.abrir("plantar jiló", label=True)]["user"] = None
        self.assertEqual(dados.plantas(), [
            {"quem": "duda", "planta": "berinjela", "desde": "2026-12-01", "numero": 6},
            {"quem": "bia", "planta": "chuchu", "desde": "2026-12-01", "numero": 3},
            {"quem": "ana", "planta": "jilo", "desde": "2026-12-01", "numero": 1}])


if __name__ == "__main__":
    unittest.main()
