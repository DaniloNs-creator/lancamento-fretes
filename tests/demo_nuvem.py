"""Site em modo nuvem com GitHub, robô e SAP falsos, para ver o layout:

streamlit run tests/demo_nuvem.py
"""
import json
import os
import runpy
import sys
import threading
import time
from pathlib import Path

import streamlit as st

RAIZ = Path(__file__).parent.parent
os.environ["FRETES_NUVEM"] = "1"
sys.path[:0] = [str(RAIZ), str(RAIZ / "tests")]
from github_falso import GitHubFalso  # noqa: E402
from robo import agente, executar, fila  # noqa: E402
from sap_simulado import SapSimulado  # noqa: E402


@st.cache_resource
def mundo():
    import tempfile
    api = GitHubFalso()

    class SapLento(SapSimulado):
        def dormir(self, s):
            super().dormir(s)
            time.sleep(s / 6)

    class P:
        def __init__(self, f):
            self.t = threading.Thread(target=f, daemon=True)
            self.t.start()

        def poll(self):
            return None if self.t.is_alive() else 0

    def abrir(cfg, pasta):
        pasta.mkdir(parents=True)
        (pasta / "config.json").write_text(json.dumps(cfg))
        sap = SapLento({str(670000 + i): "vermelho" for i in range(9)}, duas_vazias=["670006", "670002"])
        return P(lambda: executar.rodar(pasta, sap)), pasta
    ag = agente.Agente(fila.Fila(api), abrir=abrir, pasta_base=Path(tempfile.mkdtemp()),
                       relogio=lambda: time.monotonic() * 6)

    def laco():
        while True:
            ag.ciclo()
            time.sleep(1)
    threading.Thread(target=laco, daemon=True).start()
    fila.Fila(api).salvar_cadastro([
        {"nome": "Transportadora Exemplo", "br": "BR1234567", "cnpj": "", "pedido": "4500000001",
         "item": "10", "ativo": True}])
    return api


api_falsa = mundo()
fila.GitHub = lambda repo, token: api_falsa
st.secrets = {"fila_token": "x", "fila_repo": "x/y"}
runpy.run_path(str(RAIZ / "app.py"), run_name="__main__")
