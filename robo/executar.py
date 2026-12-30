"""Processo do robô, separado do Streamlit: python -m robo.executar <pasta>

Lê config.json da pasta e grava status.json e resultados.csv.
Para interromper, basta existir o arquivo PARAR na pasta.
"""
import csv
import json
import os
import sys
import traceback
from datetime import datetime
from pathlib import Path

from .cadastro import erros, normalizar
from .criador import Criador
from .lancador import Interrompido, Lancador, TelaInesperada

COLUNAS = ["hora", "transportadora", "numero", "situacao", "pedido", "item", "obs", "chave"]


class Registro:
    def __init__(self, pasta):
        self.pasta = pasta
        self.alvo = None
        self.s = {"estado": "iniciando", "pid": os.getpid(), "contagem": None,
                  "transportadora": "", "atual": "", "mensagem": "", "log": []}
        with open(pasta / "resultados.csv", "w", newline="", encoding="utf-8-sig") as f:
            csv.writer(f, delimiter=";").writerow(COLUNAS)
        self.gravar()

    def gravar(self):
        tmp = self.pasta / "status.tmp"
        tmp.write_text(json.dumps(self.s, ensure_ascii=False), encoding="utf-8")
        for _ in range(20):
            try:
                os.replace(tmp, self.pasta / "status.json")
                return
            except PermissionError:  # o painel está lendo neste instante
                import time
                time.sleep(0.05)

    def evento(self, tipo, **d):
        if tipo == "foto":  # foto de um passo, para diagnóstico
            try:
                import cv2
                pasta = self.pasta / "passos"
                pasta.mkdir(exist_ok=True)
                cv2.imencode(".png", d["img"])[1].tofile(str(pasta / f"{d['nome']}.png"))
            except Exception:
                pass
            return
        hora = datetime.now().strftime("%H:%M:%S")
        if tipo == "contagem":
            self.s.update(estado="contagem" if d["restam"] else "rodando", contagem=d["restam"])
        elif tipo == "transportadora":
            self.s.update(transportadora=d["nome"], atual="")
            self.s["log"].append(f"{hora}  Transportadora: {d['nome']}")
        elif tipo == "atual":
            self.s["atual"] = d["numero"]
        elif tipo == "log":
            self.s["log"].append(f"{hora}  {d['msg']}")
        elif tipo == "resultado":
            with open(self.pasta / "resultados.csv", "a", newline="", encoding="utf-8-sig") as f:
                csv.writer(f, delimiter=";").writerow(
                    [hora, self.alvo.rotulo, d["numero"], d["situacao"], self.alvo.pedido,
                     self.alvo.item, d["obs"], d["chave"]])
            self.s["log"].append(f"{hora}  CT-e {d['numero']}: {d['situacao']}. {d['obs']}".rstrip())
        self.s["log"] = self.s["log"][-300:]
        self.gravar()

    def fim(self, estado, mensagem):
        self.s.update(estado=estado, mensagem=mensagem, atual="", contagem=None)
        self.evento("log", msg=mensagem)


def rodar(pasta, tela):
    cfg = json.loads((pasta / "config.json").read_text(encoding="utf-8"))
    reg = Registro(pasta)
    parar = (pasta / "PARAR").exists
    criar = cfg.get("criar_pedido", False)
    robo = Lancador(tela, reg.evento, parar=parar,
                    modo_teste=cfg["modo_teste"], limite=cfg["limite"],
                    tempo_lancamento=cfg.get("tempo_lancamento", 180))
    criador = Criador(tela, reg.evento, parar=parar, modo_teste=cfg["modo_teste"],
                      tempo=cfg.get("tempo_criacao", 180), pausa=cfg.get("pausa_criacao", 2.0))
    try:
        robo.contagem(cfg["espera"])
        for d in cfg["transportadoras"]:
            reg.alvo = normalizar(d)
            if criar:
                reg.evento("transportadora", nome=reg.alvo.rotulo)
                problemas = erros(reg.alvo, criar=True)
                if problemas:
                    reg.evento("resultado", numero="", chave="", situacao="Erro",
                               obs="Para criar o pedido: " + "; ".join(problemas))
                    continue
                numero = criador.criar(reg.alvo, cfg["data_ini_val"], cfg["data_fim_val"])
                if cfg["modo_teste"]:
                    reg.evento("resultado", numero="", chave="", situacao="Teste",
                               obs="Pedido preenchido no ME21N; não gravei.")
                    continue
                reg.alvo.pedido = numero
                reg.evento("resultado", numero="", chave="", situacao="Pedido",
                           obs=f"Pedido {numero} criado no ME21N.")
            if not robo.processar(reg.alvo, cfg["data_ini"], cfg["data_fim"],
                                  anunciar=not criar):
                break
        reg.fim("concluido", "Concluído. Teste finalizado, nada foi lançado." if cfg["modo_teste"]
                else f"Concluído. {robo.lancados} CT-e lançado(s).")
    except Interrompido:
        reg.fim("parado", f"Parado por você. {robo.lancados} CT-e lançado(s).")
    except Exception as e:
        if type(e).__name__ == "FailSafeException":
            reg.fim("parado", "Parado: o mouse foi levado ao canto superior esquerdo.")
            return reg
        if not isinstance(e, TelaInesperada):
            (pasta / "erro.txt").write_text(traceback.format_exc(), encoding="utf-8")
        try:
            import cv2
            cv2.imencode(".png", tela.capturar())[1].tofile(str(pasta / "erro.png"))
        except Exception:
            pass
        reg.fim("erro", str(e) or type(e).__name__)
    return reg


if __name__ == "__main__":
    from .tela import Tela
    rodar(Path(sys.argv[1]), Tela())
