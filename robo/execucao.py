"""O que o painel usa para comandar o robô: neste PC (Local) ou pela fila (Nuvem)."""
import csv
import json
import os
import re
import subprocess
import sys
from collections import Counter
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

from . import cadastro
from .fila import VALIDADE_PEDIDO, segundos_desde

RAIZ = Path(__file__).parent.parent
# Resultados vão para uma pasta sempre gravável, mesmo que o robô seja extraído em Arquivos de Programas
EXECUCOES = (Path(os.environ["LOCALAPPDATA"]) / "RoboFretes" / "execucoes"
             if os.name == "nt" and os.environ.get("LOCALAPPDATA")
             else RAIZ / "dados" / "execucoes")
ATIVOS = ("aguardando", "contagem", "rodando")


def validar(cfg):
    """Confere tudo de novo no robô: nada que venha de fora é digitado sem validação."""
    criar = cfg.get("criar_pedido", False)
    alvos = [cadastro.normalizar(t) for t in cfg.get("transportadoras", [])]
    if not alvos:
        return "Nenhuma transportadora."
    for t in alvos:
        if e := cadastro.erros(t, criar=criar):
            return f"{t.rotulo or 'Transportadora'}: {', '.join(e)}."
    try:
        datas = []
        for k in ("data_ini", "data_fim"):
            if not re.fullmatch(r"\d{8}", str(cfg[k])):
                return "Período inválido."
            datas.append(datetime.strptime(cfg[k], "%d%m%Y"))
        if datas[0] > datas[1]:
            return "A data inicial é maior que a final."
        if not (5 <= int(cfg["espera"]) <= 120 and 0 <= int(cfg["limite"]) <= 5000):
            return "Opções fora do limite."
        if not isinstance(cfg["modo_teste"], bool):
            return "Modo teste inválido."
        if criar:
            for k in ("data_ini_val", "data_fim_val"):
                if not re.fullmatch(r"\d{8}", str(cfg.get(k, ""))):
                    return "Validade do pedido inválida."
    except (KeyError, TypeError, ValueError):
        return "Pedido incompleto ou inválido."
    return None


def ler_pasta(pasta):
    """status.json + resultados.csv no mesmo formato usado pela fila."""
    try:
        s = json.loads((pasta / "status.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if s["estado"] == "iniciando":  # processo abrindo, contagem ainda não começou
        s["estado"] = "contagem"
    try:
        with open(pasta / "resultados.csv", encoding="utf-8-sig", newline="") as f:
            linhas = [{k: v for k, v in r.items() if k != "chave"}
                      for r in csv.DictReader(f, delimiter=";")]
    except OSError:
        linhas = []
    s["resultados"] = linhas
    s["contagens"] = dict(Counter(r["situacao"] for r in linhas))
    return s


def abrir_processo(config, pasta=None):
    pasta = pasta or EXECUCOES / datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    pasta.mkdir(parents=True)
    (pasta / "config.json").write_text(json.dumps(config, ensure_ascii=False), encoding="utf-8")
    with open(pasta / "saida.txt", "w", encoding="utf-8") as saida:
        p = subprocess.Popen([sys.executable, "-m", "robo.executar", str(pasta)], cwd=RAIZ,
                             stdout=saida, stderr=subprocess.STDOUT,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return p, pasta


class Local:
    remoto = False

    def __init__(self):
        self.processo = self.pasta = None

    def painel(self):
        if not self.pasta:
            return True, None
        vivo = self.processo.poll() is None
        s = ler_pasta(self.pasta) or {"estado": "aguardando", "log": [], "resultados": []}
        if not vivo and s["estado"] in ATIVOS:
            s.update(estado="erro", mensagem="O robô foi encerrado no meio. "
                                             "Confira o último CT-e no SAP.")
        s["numero"] = self.pasta.name
        return True, s

    def iniciar(self, config):
        self.processo, self.pasta = abrir_processo(config)
        return self.pasta.name

    def parar(self, numero):
        (self.pasta / "PARAR").touch()

    def ultima(self, numero):
        return self.painel()[1]

    def historico(self):
        saida = []
        for p in sorted(EXECUCOES.glob("*"), reverse=True)[:30] if EXECUCOES.exists() else []:
            if s := ler_pasta(p):
                cfg = json.loads((p / "config.json").read_text(encoding="utf-8"))
                data = datetime.strptime(p.name[:19], "%Y-%m-%d_%H-%M-%S").astimezone()
                saida.append({**s, "config": cfg, "criado": data.isoformat(), "numero": p.name})
        return saida

    def cadastro(self):
        return [asdict(t) for t in cadastro.carregar()]

    def salvar_cadastro(self, lista):
        cadastro.salvar([cadastro.normalizar(t) for t in lista])


class Nuvem:
    remoto = True

    def __init__(self, fila):
        self.fila = fila

    def painel(self):
        online, e = self.fila.painel()
        if e and e["estado"] == "aguardando" and segundos_desde(e.get("criado")) > VALIDADE_PEDIDO:
            self.fila.cancelar(e["numero"], "O robô não atendeu a tempo. Nada foi lançado.")
            e = None
        return online, e

    def iniciar(self, config):
        return self.fila.pedir(config)

    def parar(self, numero):
        self.fila.pedir_parada(numero)

    def ultima(self, numero):
        return self.fila.obter(numero)

    def historico(self):
        return self.fila.historico()

    def cadastro(self):
        return self.fila.cadastro()

    def salvar_cadastro(self, lista):
        self.fila.salvar_cadastro(lista)
