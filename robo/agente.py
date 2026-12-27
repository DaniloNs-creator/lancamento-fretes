"""Robô de plantão: fica aberto no computador do SAP e executa os pedidos do site.

python -m robo.agente
"""
import getpass
import os
import sys
import time

from .execucao import EXECUCOES, abrir_processo, ler_pasta, validar
from .fila import VALIDADE_PEDIDO, ErroFila, Fila, GitHub, agora, segundos_desde

REPO_FILA = os.environ.get("FRETES_REPO", "DaniloNs-creator/lancamento-fretes-sap")
SERVICO = "LancamentoFretesSAP"


class Agente:
    def __init__(self, fila, abrir=abrir_processo, dormir=time.sleep, relogio=time.monotonic,
                 avisar=print, pasta_base=EXECUCOES):
        self.fila, self.abrir, self.dormir = fila, abrir, dormir
        self.relogio, self.avisar, self.base = relogio, avisar, pasta_base
        self.ultimo_sinal = -1e9

    def recuperar(self):
        """Depois de queda: nunca repete sozinho algo que já tinha começado."""
        for e in self.fila.abertas():
            if e["estado"] != "aguardando":
                e.update(estado="erro", fim=agora(), mensagem="O robô foi reiniciado no meio. "
                         "Confira o último CT-e no SAP antes de iniciar de novo.")
                self.fila.atualizar(e["numero"], e, fechar=True)

    def ciclo(self):
        if self.relogio() - self.ultimo_sinal > 60:
            self.fila.dar_sinal()
            self.ultimo_sinal = self.relogio()
        abertas = self.fila.abertas()
        if any(e["estado"] != "aguardando" for e in abertas):
            self.recuperar()
        for e in abertas:
            if e["estado"] == "aguardando":
                self.atender(e)
                self.ultimo_sinal = -1e9
                return True
        return False

    def _encerrar(self, e, estado, mensagem):
        e.update(estado=estado, mensagem=mensagem, fim=agora())
        self._enviar(e, fechar=True, insistir=True)

    def _enviar(self, e, fechar=False, insistir=False):
        """Internet instável não derruba o lançamento; o resultado final insiste."""
        for tentativa in range(30 if insistir else 1):
            try:
                self.fila.atualizar(e["numero"], e, fechar=fechar)
                return True
            except ErroFila as erro:
                self.avisar(f"  Aviso: {erro}")
                if insistir:
                    self.dormir(min(60, 5 * (tentativa + 1)))
        return False

    def atender(self, e):
        n = e["numero"]
        if segundos_desde(e.get("criado")) > VALIDADE_PEDIDO:
            return self._encerrar(e, "parado", "Pedido antigo, não executado. Nada foi lançado.")
        if e["comentarios"]:
            return self._encerrar(e, "parado", "Cancelado antes de começar. Nada foi lançado.")
        cfg = e.get("config") or {}
        if problema := validar(cfg):
            return self._encerrar(e, "erro", f"Pedido recusado: {problema}")

        # Só abre o SAP depois de registrar que assumiu o pedido
        e.update(estado="contagem", contagem=cfg["espera"], inicio=agora())
        if not self._enviar(e):
            return
        self.avisar(f"Pedido {n} recebido. Deixe o SAP na frente e não mexa no mouse.")
        processo, pasta = self.abrir(cfg, self.base / f"pedido-{n}-{int(time.time())}")
        enviado, ultimo_envio, ultima_consulta = None, self.relogio(), self.relogio()
        while True:
            vivo = processo.poll() is None
            s = ler_pasta(pasta)
            if s:
                for k in ("estado", "contagem", "transportadora", "atual", "mensagem",
                          "resultados", "contagens"):
                    e[k] = s.get(k)
                e["log"] = s["log"][-40:]
            if not vivo:
                break
            t = self.relogio()
            foto = (e["estado"], e.get("atual"), len(e.get("resultados") or []))
            if (foto != enviado and t - ultimo_envio >= 12) or t - ultimo_envio >= 60:
                self._enviar(e)
                enviado, ultimo_envio = foto, t
            if t - ultima_consulta >= 4:
                ultima_consulta = t
                try:
                    if self.fila.obter(n)["comentarios"]:
                        (pasta / "PARAR").touch()
                except ErroFila:
                    pass
            self.dormir(1)
        if e["estado"] in ("aguardando", "contagem", "rodando"):
            e.update(estado="erro", mensagem="O robô fechou no meio. Confira o último CT-e no SAP.")
        self._encerrar(e, e["estado"], e["mensagem"])
        self.avisar(f"Pedido {n}: {e['mensagem']}")


def obter_token():
    import keyring  # Gerenciador de Credenciais do Windows
    token = keyring.get_password(SERVICO, "github")
    if not token or "--token" in sys.argv:
        print("Cole o token do GitHub (não aparece na tela) e tecle Enter:")
        token = getpass.getpass("Token: ").strip()
        Fila(GitHub(REPO_FILA, token)).dar_sinal()  # só guarda se funcionar
        keyring.set_password(SERVICO, "github", token)
    return token


def main():
    try:
        agente = Agente(Fila(GitHub(REPO_FILA, obter_token())))
        agente.recuperar()
    except ErroFila as e:
        sys.exit(f"{e} Rode de novo com: robo.bat --token")
    print("Robô de plantão. Deixe esta janela aberta, o SAP logado e a tela desbloqueada.")
    falha = False
    while True:
        try:
            agente.ciclo()
            if falha:
                print("Conexão restabelecida.")
            falha = False
        except ErroFila as e:
            if not falha:
                print(f"Aviso: {e} Vou continuar tentando.")
            falha = True
        time.sleep(30 if falha else 5)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Robô desligado.")
