"""Criação de pedido (ME21N): validação dos dados e o encadeamento criar -> lançar.

O fluxo do ME21N na tela real é testado no SAP (coordenadas vêm do vídeo). Aqui
garantimos a validação dos campos e que, criado o pedido, o lançamento usa o nº
retornado — com um Criador de mentira, sem depender das telas do ME21N.
"""
import json

import pytest

from robo.cadastro import erros, normalizar
from robo.executar import rodar
from sap_simulado import Q, SapSimulado

CRIA = {"nome": "Veneto", "cnpj": "11.222.333/0001-81", "quantidade": "20", "valor": "6.517,27"}


def _rodar(tmp_path, sap, alvos, **cfg):
    c = {"transportadoras": list(alvos), "data_ini": "01122026", "data_fim": "31122026",
         "espera": 15, "limite": 0, "modo_teste": False, **cfg}
    (tmp_path / "config.json").write_text(json.dumps(c))
    r = rodar(tmp_path, sap)
    linhas = (tmp_path / "resultados.csv").read_text(encoding="utf-8-sig").splitlines()[1:]
    return r.s, [l.split(";") for l in linhas]


def _ctes(n, base=670000):
    return {str(base + i): "vermelho" for i in range(n)}


class FakeCriador:
    """Finge criar o pedido no ME21N. O modo teste devolve "" (não grava)."""
    criado = []

    def __init__(self, tela, evento, parar=None, modo_teste=False, tempo=180, **kw):
        self.modo_teste = modo_teste

    def criar(self, alvo, data_ini_val, data_fim_val):
        FakeCriador.criado.append((alvo.cnpj, alvo.quantidade, alvo.valor,
                                   data_ini_val, data_fim_val))
        return "" if self.modo_teste else "4500000001"


def test_valor_normaliza():
    assert normalizar({"valor": "6.517,27"}).valor == "6517,27"
    assert normalizar({"valor": "6517"}).valor == "6517,00"
    assert normalizar({"valor": "6517.27"}).valor == "6517,27"
    assert normalizar({"valor": "1.234.567,8"}).valor == "1234567,80"
    assert normalizar({"valor": ""}).valor == ""


def test_quantidade_so_digitos():
    assert normalizar({"quantidade": " 20 un "}).quantidade == "20"


def test_erros_criacao_ok():
    assert erros(normalizar(CRIA), criar=True) == []


def test_erros_criacao_aponta_cada_campo():
    e = erros(normalizar({"cnpj": "", "quantidade": "0", "valor": "x"}), criar=True)
    assert any("CNPJ" in x for x in e)
    assert any("quantidade" in x for x in e)
    assert any("valor" in x for x in e)


def test_criacao_nao_exige_pedido_mas_lancamento_sim():
    so_cria = normalizar(CRIA)
    assert erros(so_cria, criar=True) == []          # sem pedido, tudo bem ao criar
    assert erros(so_cria, criar=False)               # para lançar, falta o pedido


@pytest.mark.skipif(not Q.exists(), reason="quadros reais do SAP não vão para o Git")
def test_cria_pedido_e_depois_lanca(tmp_path, monkeypatch):
    FakeCriador.criado = []
    monkeypatch.setattr("robo.executar.Criador", FakeCriador)
    sap = SapSimulado(_ctes(2))
    s, linhas = _rodar(tmp_path, sap, [CRIA], criar_pedido=True,
                       data_ini_val="29122026", data_fim_val="02012027")
    assert s["estado"] == "concluido", s
    situacoes = [l[3] for l in linhas]
    assert situacoes.count("Pedido") == 1 and situacoes.count("Lançado") == 2
    assert FakeCriador.criado == [("11222333000181", "20", "6517,27", "29122026", "02012027")]
    assert [c[1] for c in sap.continuar] == ["4500000001", "4500000001"]


@pytest.mark.skipif(not Q.exists(), reason="quadros reais do SAP não vão para o Git")
def test_modo_teste_cria_mas_nao_grava_nem_lanca(tmp_path, monkeypatch):
    FakeCriador.criado = []
    monkeypatch.setattr("robo.executar.Criador", FakeCriador)
    sap = SapSimulado(_ctes(2))
    s, linhas = _rodar(tmp_path, sap, [CRIA], criar_pedido=True, modo_teste=True,
                       data_ini_val="29122026", data_fim_val="02012027")
    assert s["estado"] == "concluido"
    assert [l[3] for l in linhas] == ["Teste"] and sap.continuar == []


@pytest.mark.skipif(not Q.exists(), reason="quadros reais do SAP não vão para o Git")
def test_cadastro_invalido_para_criar_nao_lanca(tmp_path, monkeypatch):
    FakeCriador.criado = []
    monkeypatch.setattr("robo.executar.Criador", FakeCriador)
    sap = SapSimulado(_ctes(2))
    ruim = {"nome": "Sem valor", "cnpj": "11.222.333/0001-81", "quantidade": "20"}
    s, linhas = _rodar(tmp_path, sap, [ruim], criar_pedido=True,
                       data_ini_val="29122026", data_fim_val="02012027")
    assert s["estado"] == "concluido"
    assert linhas[0][3] == "Erro" and FakeCriador.criado == [] and sap.continuar == []
