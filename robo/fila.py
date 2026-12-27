"""Fila entre o site e o robô, guardada nas issues de um repositório PRIVADO.

Cada execução é uma issue: aberta enquanto roda, fechada ao terminar.
O corpo é um JSON escrito pelo robô; um comentário significa "parar".
O token só precisa da permissão Issues (leitura e escrita) nesse repositório.
"""
import json
import urllib.error
import urllib.request
from datetime import datetime, timezone

EXECUCAO, ROBO, CADASTRO = "[execucao]", "[robo]", "[cadastro]"
VALIDADE_PEDIDO = 600     # pedido parado há mais de 10 min não é executado
ROBO_ONLINE = 200         # segundos desde o último sinal
LIMITE_CORPO = 60000


class ErroFila(Exception):
    pass


def agora():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def segundos_desde(iso):
    try:
        return (datetime.now(timezone.utc) - datetime.fromisoformat(iso)).total_seconds()
    except (TypeError, ValueError):
        return float("inf")


class GitHub:
    def __init__(self, repo, token):
        self.base = f"https://api.github.com/repos/{repo}"
        self.token = token

    def __call__(self, metodo, caminho, dados=None):
        req = urllib.request.Request(
            self.base + caminho, method=metodo,
            data=None if dados is None else json.dumps(dados).encode(),
            headers={"Authorization": f"Bearer {self.token}", "User-Agent": "lancamento-fretes",
                     "Accept": "application/vnd.github+json", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.loads(r.read() or b"null")
        except urllib.error.HTTPError as e:
            motivo = {401: "token inválido ou vencido", 403: "token sem permissão ou limite atingido",
                      404: "repositório não encontrado para este token"}.get(e.code, f"HTTP {e.code}")
            raise ErroFila(f"GitHub: {motivo}.") from e
        except (urllib.error.URLError, TimeoutError, ValueError) as e:
            raise ErroFila("Sem conexão com o GitHub.") from e


def _corpo(issue):
    try:
        d = json.loads(issue.get("body") or "")
        return d if isinstance(d, dict) else {}
    except ValueError:
        return {}


class Fila:
    def __init__(self, api):
        self.api = api

    def _abertas(self, tipo):
        r = self.api("GET", "/issues?state=open&sort=created&direction=asc&per_page=100")
        return [i for i in r if i["title"].startswith(tipo)]

    def _documento(self, tipo):
        achados = self._abertas(tipo)
        return achados[0] if achados else None

    def _gravar_documento(self, tipo, dados):
        doc, corpo = self._documento(tipo), json.dumps(dados, ensure_ascii=False)
        if doc:
            self.api("PATCH", f"/issues/{doc['number']}", {"body": corpo})
        else:
            self.api("POST", "/issues", {"title": f"{tipo} não apagar", "body": corpo})

    # ---- lado do site ----
    def painel(self):
        """(robô online?, execução aberta ou None) em uma só consulta."""
        r = self.api("GET", "/issues?state=open&sort=created&direction=asc&per_page=100")
        sinal = next((_corpo(i).get("sinal") for i in r if i["title"].startswith(ROBO)), None)
        execs = [self._execucao(i) for i in r if i["title"].startswith(EXECUCAO)]
        online = segundos_desde(sinal) < ROBO_ONLINE
        if execs and execs[0]["estado"] in ("contagem", "rodando"):
            online = online or segundos_desde(execs[0].get("atualizado")) < ROBO_ONLINE
        return online, (execs[0] if execs else None)

    def pedir(self, config):
        corpo = {"config": config, "estado": "aguardando", "criado": agora()}
        i = self.api("POST", "/issues", {
            "title": f"{EXECUCAO} {agora()}", "body": json.dumps(corpo, ensure_ascii=False)})
        return i["number"]

    def pedir_parada(self, numero):
        self.api("POST", f"/issues/{numero}/comments", {"body": "PARAR"})

    def cancelar(self, numero, mensagem):
        d = self.obter(numero)
        d.update(estado="parado", mensagem=mensagem, fim=agora())
        self.atualizar(numero, d, fechar=True)

    def historico(self, quantos=30):
        r = self.api("GET", f"/issues?state=closed&sort=created&direction=desc&per_page={quantos}")
        return [self._execucao(i) for i in r if i["title"].startswith(EXECUCAO)]

    def obter(self, numero):
        return self._execucao(self.api("GET", f"/issues/{numero}"))

    def cadastro(self):
        doc = self._documento(CADASTRO)
        return _corpo(doc).get("transportadoras", []) if doc else []

    def salvar_cadastro(self, lista):
        self._gravar_documento(CADASTRO, {"transportadoras": lista})

    # ---- lado do robô ----
    def dar_sinal(self):
        self._gravar_documento(ROBO, {"sinal": agora()})

    def abertas(self):
        return [self._execucao(i) for i in self._abertas(EXECUCAO)]

    def atualizar(self, numero, dados, fechar=False):
        d = {k: v for k, v in dados.items() if k not in ("numero", "comentarios")}
        d["atualizado"] = agora()
        corpo = json.dumps(d, ensure_ascii=False)
        if len(corpo) > LIMITE_CORPO:  # guarda o que exige ação; o CSV completo fica no robô
            d["resultados"] = [r for r in d["resultados"] if r["situacao"] != "Lançado"][-300:]
            d["cortado"] = True
            corpo = json.dumps(d, ensure_ascii=False)
        self.api("PATCH", f"/issues/{numero}",
                 {"body": corpo, **({"state": "closed"} if fechar else {})})

    @staticmethod
    def _execucao(i):
        return {"estado": "aguardando", **_corpo(i), "numero": i["number"],
                "comentarios": i.get("comments", 0)}
