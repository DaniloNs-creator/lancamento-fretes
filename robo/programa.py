"""Robô de Fretes: fica aberto na máquina do SAP e executa os pedidos do site.

Empacotado com o Python oficial embutido pelo .github/workflows/robo.yml — sem
programa compilado, para os antivírus não acusarem um falso vírus.

  Robo de Fretes.bat                      abre a janela e fica de plantão
  python RoboFretes.py --executar PASTA   processo de um lançamento (uso interno)
  python RoboFretes.py --autoteste        confere se o pacote foi montado completo
"""
import ctypes
import getpass
import sys
import time
from pathlib import Path

REPO_FILA = "DaniloNs-creator/lancamento-fretes-sap"
SERVICO = "LancamentoFretesSAP"


def cofre():
    """Gerenciador de Credenciais do Windows."""
    from keyring.backends.Windows import WinVaultKeyring
    return WinVaultKeyring()


def _fila(token):
    from .fila import Fila, GitHub
    return Fila(GitHub(REPO_FILA, token))


def dizer(msg=""):
    print(f"  {msg}" if msg else "", flush=True)


def titulo(txt):
    try:
        ctypes.windll.kernel32.SetConsoleTitleW(txt)
    except Exception:
        pass


def autoteste():
    """Roda no empacotamento: garante que tudo importa e os modelos existem."""
    import numpy as np

    from . import visao
    from .execucao import EXECUCOES  # noqa: F401
    from .tela import Tela
    for p in visao.ASSETS.glob("*.png"):
        visao.localizar(np.zeros((1080, 1920, 3), np.uint8), p.stem)
    assert len(list(visao.ASSETS.glob("*"))) >= 11, "faltam imagens"
    cofre()
    assert Tela().capturar().ndim == 3


def ja_aberto():
    """Dois robôs no mesmo computador brigariam pelo mouse e pelo mesmo pedido."""
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    ja_aberto.trava = k.CreateMutexW(None, False, "Local\\RoboFretes")
    return ctypes.get_last_error() == 183


def obter_token():
    """Pega a chave do cofre (conferindo) ou pede ao usuário, e guarda a que funciona."""
    from .fila import ErroFila
    guardada = None if "--trocar-chave" in sys.argv else cofre().get_password(SERVICO, "github")
    pediu = False
    while True:
        if guardada:
            token = guardada
        else:
            if not pediu:
                dizer()
                dizer("Cole a chave do GitHub e tecle Enter (ela não aparece na tela).")
                pediu = True
            try:
                token = getpass.getpass("  Chave: ").strip()
            except (EOFError, KeyboardInterrupt):
                sys.exit()
            if not token:
                continue
        try:
            _fila(token).dar_sinal()
        except ErroFila as e:
            dizer(str(e))
            guardada = None
            continue
        cofre().set_password(SERVICO, "github", token)
        return token


def plantao(token):
    from .agente import Agente
    from .execucao import abrir_processo
    from .fila import ErroFila

    def avisar(m):
        dizer(f"{time.strftime('%H:%M:%S')}  {m}")

    ag = Agente(_fila(token), abrir=abrir_processo, avisar=avisar)
    ag.recuperar()
    dizer()
    dizer("Tudo pronto. Deixe esta janela aberta (pode minimizar),")
    dizer("o SAP logado, maximizado e a tela desbloqueada.")
    dizer("Para desligar o robô, feche esta janela.")
    dizer()
    falha = False
    while True:
        try:
            ag.ciclo()
            if falha:
                avisar("Conexão restabelecida.")
            falha, espera = False, 5
        except ErroFila as e:
            if not falha:
                avisar(f"{e} Continuo tentando.")
            falha, espera = True, 30
        time.sleep(espera)


def main():
    if "--autoteste" in sys.argv:
        autoteste()
        return
    if "--executar" in sys.argv:
        from .executar import rodar
        from .tela import Tela
        rodar(Path(sys.argv[sys.argv.index("--executar") + 1]), Tela())
        return
    titulo("Robô de Fretes")
    dizer()
    dizer("============================================")
    dizer("  ROBÔ DE FRETES")
    dizer("============================================")
    if ja_aberto():
        dizer("O robô já está aberto neste computador.")
        time.sleep(5)
        return
    try:
        plantao(obter_token())
    except KeyboardInterrupt:
        pass
