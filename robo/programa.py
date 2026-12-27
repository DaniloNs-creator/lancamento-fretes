"""RoboFretes.exe: janela única do robô, sem instalar Python.

Gerado pelo workflow .github/workflows/robo.yml.
  RoboFretes.exe                    abre a janela e fica de plantão
  RoboFretes.exe --executar PASTA   processo de um lançamento (uso interno)
  RoboFretes.exe --autoteste        confere se o programa foi montado completo
"""
import ctypes
import queue
import sys
import threading
import time
from pathlib import Path

REPO_FILA = "DaniloNs-creator/lancamento-fretes-sap"
SERVICO = "LancamentoFretesSAP"


def cofre():
    """Gerenciador de Credenciais do Windows."""
    from keyring.backends.Windows import WinVaultKeyring
    return WinVaultKeyring()


def autoteste():
    import numpy as np

    from . import visao
    from .execucao import EXECUCOES
    from .tela import Tela
    for p in visao.ASSETS.glob("*.png"):
        visao.localizar(np.zeros((1080, 1920, 3), np.uint8), p.stem)
    assert len(list(visao.ASSETS.glob("*"))) >= 11, "faltam imagens"
    assert "_MEI" not in str(EXECUCOES), "resultados iriam para pasta temporária"
    cofre()
    assert Tela().capturar().ndim == 3


def ja_aberto():
    """Dois robôs no mesmo computador brigariam pelo mouse e pelo mesmo pedido."""
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    ja_aberto.trava = k.CreateMutexW(None, False, "Local\\RoboFretes")
    return ctypes.get_last_error() == 183


class Janela:
    def __init__(self):
        import tkinter as tk
        self.tk = tk
        self.fila_ui = queue.Queue()
        r = self.raiz = tk.Tk()
        r.title("Robô de Fretes")
        r.geometry("440x230")
        r.resizable(False, False)
        r.configure(bg="#f4f7fa")
        topo = tk.Frame(r, bg="#0b2a4a")
        topo.pack(fill="x")
        tk.Label(topo, text="Robô de Fretes", bg="#0b2a4a", fg="white",
                 font=("Segoe UI", 15, "bold")).pack(anchor="w", padx=18, pady=12)
        self.titulo = tk.Label(r, bg="#f4f7fa", fg="#15273a", font=("Segoe UI", 12, "bold"))
        self.titulo.pack(anchor="w", padx=18, pady=(14, 2))
        self.texto = tk.Label(r, bg="#f4f7fa", fg="#5b6b7d", font=("Segoe UI", 10),
                              wraplength=400, justify="left")
        self.texto.pack(anchor="w", padx=18)
        self.campo = self.botao = None

    def mostrar(self, titulo, texto):
        self.titulo.config(text=titulo)
        self.texto.config(text=texto)

    def pedir_chave(self, aviso="Cole a chave do GitHub. É só na primeira vez."):
        self.mostrar("Conectar ao site", aviso)
        if not self.campo:
            self.campo = self.tk.Entry(self.raiz, show="•", width=52)
            self.campo.pack(padx=18, pady=8, anchor="w")
            self.botao = self.tk.Button(self.raiz, text="Conectar", command=self.conectar,
                                        bg="#0f8f83", fg="white", relief="flat", padx=16, pady=4)
            self.botao.pack(padx=18, anchor="w")
            self.campo.bind("<Return>", lambda _: self.conectar())
        self.botao.config(state="normal")
        self.campo.focus()

    def conectar(self):
        chave = self.campo.get().strip()
        if chave:
            self.botao.config(state="disabled")
            self.iniciar(chave, nova=True)

    def iniciar(self, chave, nova=False):
        self.mostrar("Conectando...", "Aguarde alguns segundos.")
        threading.Thread(target=self.plantao, args=(chave, nova), daemon=True).start()

    # ---- fora da thread da janela: só fala com ela por fila_ui ----
    def plantao(self, chave, nova):
        from .agente import Agente
        from .execucao import abrir_processo
        from .fila import ErroFila, Fila, GitHub

        def abrir(cfg, pasta):
            self.fila_ui.put(("minimizar",))  # não pode cobrir o SAP
            return abrir_processo(cfg, pasta)
        ag = Agente(Fila(GitHub(REPO_FILA, chave)), abrir=abrir,
                    avisar=lambda m: self.fila_ui.put(("aviso", m)))
        pronto = False
        while True:
            try:
                if not pronto:
                    ag.recuperar()
                    ag.fila.dar_sinal()
                    if nova:
                        cofre().set_password(SERVICO, "github", chave)
                    self.fila_ui.put(("online",))
                    pronto = True
                if ag.ciclo():
                    self.fila_ui.put(("online",))
                espera = 5
            except ErroFila as e:
                if not pronto and "GitHub:" in str(e):
                    self.fila_ui.put(("chave", f"{e} Confira a chave e cole de novo."))
                    return
                self.fila_ui.put(("aviso", f"{e} Tentando de novo."))
                pronto, espera = False, 30
            time.sleep(espera)

    def atender_fila(self):
        while not self.fila_ui.empty():
            tipo, *d = self.fila_ui.get()
            if tipo == "minimizar":
                self.raiz.iconify()
            elif tipo == "chave":
                self.pedir_chave(d[0])
            elif tipo == "aviso":
                self.mostrar("Robô de Fretes", d[0])
            else:
                if self.campo:
                    self.campo.destroy()
                    self.botao.destroy()
                    self.campo = None
                self.mostrar("Pronto. Pode iniciar pelo site.",
                             "Deixe este programa aberto (pode minimizar), o SAP logado e "
                             "maximizado e a tela desbloqueada.")
        self.raiz.after(200, self.atender_fila)

    def abrir(self):
        chave = cofre().get_password(SERVICO, "github")
        self.iniciar(chave) if chave else self.pedir_chave()
        self.atender_fila()
        self.raiz.mainloop()


def main():
    if "--autoteste" in sys.argv:
        try:
            autoteste()
        except Exception:  # sem isto, o programa abriria uma caixa de erro e ficaria parado
            import traceback
            Path("autoteste.txt").write_text(traceback.format_exc(), encoding="utf-8")
            sys.exit(1)
    elif "--executar" in sys.argv:
        from .executar import rodar
        from .tela import Tela
        rodar(Path(sys.argv[sys.argv.index("--executar") + 1]), Tela())
    elif ja_aberto():
        ctypes.windll.user32.MessageBoxW(0, "O robô já está aberto neste computador.",
                                         "Robô de Fretes", 0x40)
    else:
        Janela().abrir()
