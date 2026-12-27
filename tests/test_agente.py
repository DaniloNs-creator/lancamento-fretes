"""Caminho completo: site -> fila -> robô -> SAP simulado -> fila -> site."""
import io
import json
import threading
import time
import zipfile

import pytest

from github_falso import GitHubFalso
from robo.agente import Agente
from robo.atualizar import aplicar
from robo.execucao import ATIVOS, Nuvem, ler_pasta, validar
from robo.executar import rodar
from robo.fila import Fila
from sap_simulado import Q, SapSimulado

CFG = {"transportadoras": [{"nome": "Transp", "br": "BR1234567", "pedido": "4500000001"}],
       "data_ini": "01122026", "data_fim": "31122026", "espera": 15, "limite": 0, "modo_teste": False}
precisa_quadros = pytest.mark.skipif(not Q.exists(), reason="quadros reais não vão para o Git")


class Processo:
    def __init__(self, alvo):
        self.t = threading.Thread(target=alvo, daemon=True)
        self.t.start()

    def poll(self):
        return None if self.t.is_alive() else 0


def montar(tmp_path, sap):
    api = GitHubFalso()

    def abrir(cfg, pasta):
        pasta.mkdir(parents=True)
        (pasta / "config.json").write_text(json.dumps(cfg))
        return Processo(lambda: rodar(pasta, sap)), pasta
    ag = Agente(Fila(api), abrir=abrir, dormir=lambda s: time.sleep(0.02),
                avisar=lambda *a: None, pasta_base=tmp_path)
    return api, Nuvem(Fila(api)), ag


@precisa_quadros
def test_pedido_do_site_e_lancado_no_sap(tmp_path):
    sap = SapSimulado({"670001": "vermelho", "670002": "vermelho", "670003": "vermelho"},
                      duas_vazias=["670002"])
    api, site, ag = montar(tmp_path, sap)
    assert site.painel() == (False, None)
    ag.ciclo()
    assert site.painel()[0] is True
    n = site.iniciar(CFG)
    assert site.painel()[1]["estado"] == "aguardando"
    api.falhar = 0
    assert ag.ciclo()
    fim = site.ultima(n)
    assert fim["estado"] == "concluido", fim
    assert fim["contagens"] == {"Lançado": 2, "Corrigir manual": 1}
    assert [c[0] for c in sap.continuar] == ["670003", "670001"]
    assert site.painel()[1] is None and site.historico()[0]["numero"] == n
    ag.ciclo()
    assert len(sap.continuar) == 2  # não repete


def test_parar_antes_de_comecar(tmp_path):
    _, site, ag = montar(tmp_path, None)
    n = site.iniciar(CFG)
    site.parar(n)
    ag.ciclo()
    assert site.ultima(n)["estado"] == "parado"


def test_pedido_velho_nao_roda(tmp_path):
    api, site, ag = montar(tmp_path, None)
    n = site.iniciar(CFG)
    api.issues[n - 1]["body"] = json.dumps({"config": CFG, "estado": "aguardando",
                                            "criado": "2026-01-01T00:00:00+00:00"})
    ag.ciclo()
    assert "Nada foi lançado" in site.ultima(n)["mensagem"]


def test_queda_no_meio_nao_repete(tmp_path):
    api, site, ag = montar(tmp_path, None)
    n = site.iniciar(CFG)
    api.issues[n - 1]["body"] = json.dumps({"config": CFG, "estado": "rodando"})
    ag.ciclo()
    assert site.ultima(n)["estado"] == "erro" and api.issues[n - 1]["state"] == "closed"


def test_sem_registrar_o_pedido_nao_abre_o_sap(tmp_path):
    api, site, ag = montar(tmp_path, None)
    e = site.ultima(site.iniciar(CFG))
    api.falhar = 1
    ag.atender(e)
    assert not list(tmp_path.glob("pedido-*"))


@pytest.mark.parametrize("muda", [
    {"transportadoras": []}, {"data_ini": "/nSU01"}, {"data_ini": "31122026", "data_fim": "01122026"},
    {"transportadoras": [{"br": "BR1234567", "pedido": "/nSU01"}]}, {"modo_teste": "nao"}, {"limite": -1}])
def test_pedido_invalido_e_recusado(tmp_path, muda):
    assert validar(CFG) is None
    _, site, ag = montar(tmp_path, None)
    n = site.iniciar({**CFG, **muda})
    ag.ciclo()
    assert "recusado" in site.ultima(n)["mensagem"]


def test_corpo_grande_cabe_na_issue():
    api = GitHubFalso()
    f = Fila(api)
    n = f.pedir(CFG)
    r = [{"numero": str(i), "situacao": "Lançado", "obs": "x" * 40} for i in range(2000)]
    f.atualizar(n, {"resultados": r + [{"numero": "9", "situacao": "Erro", "obs": ""}], "estado": "rodando"})
    assert len(api.issues[0]["body"]) < 65536 and len(f.obter(n)["resultados"]) == 1


def test_atualizacao_preserva_dados(tmp_path):
    m = io.BytesIO()
    with zipfile.ZipFile(m, "w") as z:
        for n in ("app.py", "robo/agente.py", "robo.bat", "dados/x.json", "robo/../../fora.py"):
            z.writestr("repo-main/" + n, "novo")
    (tmp_path / "dados").mkdir()
    (tmp_path / "dados/x.json").write_text("meu")
    assert aplicar(m.getvalue(), tmp_path) == 2
    assert (tmp_path / "dados/x.json").read_text() == "meu" and not (tmp_path / "robo.bat").exists()


def test_robo_abrindo_conta_como_ativo(tmp_path):
    (tmp_path / "status.json").write_text('{"estado": "iniciando", "contagem": null, "log": []}')
    assert ler_pasta(tmp_path)["estado"] in ATIVOS
