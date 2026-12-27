import json

import pytest

from robo.cadastro import cnpj_valido, erros, normalizar
from robo.executar import rodar
from sap_simulado import Q, SapSimulado

pytestmark = pytest.mark.skipif(not Q.exists(), reason="quadros reais do SAP não vão para o Git")
BR = {"nome": "Transp", "br": "BR1234567", "pedido": "4500000001"}


def executar(tmp_path, sap, alvos=(BR,), **cfg):
    c = {"transportadoras": list(alvos), "data_ini": "01122026", "data_fim": "31122026",
         "espera": 15, "limite": 0, "modo_teste": False, **cfg}
    (tmp_path / "config.json").write_text(json.dumps(c))
    r = rodar(tmp_path, sap)
    linhas = (tmp_path / "resultados.csv").read_text(encoding="utf-8-sig").splitlines()[1:]
    return r.s, {l.split(";")[2]: l.split(";")[3] for l in linhas}


def ctes(n, cor="vermelho", base=670000):
    return {str(base + i): cor for i in range(n)}


def test_lanca_todos_os_vermelhos_ate_o_fim(tmp_path):
    dados = {**ctes(4, "verde", 660000), **ctes(20), **ctes(2, "amarelo", 675000)}
    sap = SapSimulado(dados, pos_ordenacao=5)
    s, r = executar(tmp_path, sap)
    assert s["estado"] == "concluido", s
    assert [c[0] for c in sap.continuar] == sorted(ctes(20), reverse=True)
    assert set(r.values()) == {"Lançado"} and len(r) == 20
    assert all(sap.ctes[n] == "amarelo" for n in ctes(2, base=675000))
    assert sap.campos["br"] == "BR1234567" and sap.relogio >= 15


def test_rola_a_barra_quando_os_de_cima_sao_pulados(tmp_path):
    dados = ctes(34)
    pulados = sorted(dados, reverse=True)[:31]
    sap = SapSimulado(dados, preenchidos=pulados)
    s, r = executar(tmp_path, sap)
    assert s["estado"] == "concluido", s
    assert sorted(c[0] for c in sap.continuar) == ["670000", "670001", "670002"]
    assert sum(v == "Corrigir manual" for v in r.values()) == 31 and sap.max_topo > 14


def test_duas_linhas_pula_mesmo_vazias(tmp_path):
    sap = SapSimulado(ctes(4), preenchidos=["670003"], duas_vazias=["670001"])
    s, r = executar(tmp_path, sap)
    assert s["estado"] == "concluido", s
    assert r == {"670003": "Corrigir manual", "670002": "Lançado",
                 "670001": "Corrigir manual", "670000": "Lançado"}
    assert [c[0] for c in sap.continuar] == ["670002", "670000"]


def test_cada_transportadora_usa_o_seu_pedido(tmp_path):
    sap = SapSimulado(ctes(2))
    original, consultas = sap.teclar, []

    def teclar(*t):
        original(*t)
        if t == ("f8",):
            consultas.append(dict(sap.campos))
            sap.ctes = ctes(2, base=670000 + 1000 * len(consultas))
    sap.teclar = teclar
    outra = {"cnpj": "11.222.333/0001-81", "pedido": "4500001234", "item": "20"}
    s, _ = executar(tmp_path, sap, [BR, outra])
    assert s["estado"] == "concluido", s
    assert [c[1:] for c in sap.continuar] == [("4500000001", "10")] * 2 + [("4500001234", "20")] * 2
    assert consultas[1]["cnpj"] == "11222333000181"


def test_modo_teste_nao_lanca(tmp_path):
    sap = SapSimulado(ctes(3))
    s, r = executar(tmp_path, sap, modo_teste=True)
    assert sap.continuar == [] and r == {"670002": "Teste"} and sap.estado == "detalhe"


def test_limite(tmp_path):
    sap = SapSimulado(ctes(5))
    executar(tmp_path, sap, limite=2)
    assert len(sap.continuar) == 2


def test_janela_deslocada(tmp_path):
    sap = SapSimulado(ctes(2), desloc=(-9, -9))
    s, _ = executar(tmp_path, sap)
    assert s["estado"] == "concluido" and len(sap.continuar) == 2


def test_cnpj_diferente_para_sem_lancar(tmp_path):
    sap = SapSimulado(ctes(2), cnpj="11444777000161")
    s, _ = executar(tmp_path, sap, [{**BR, "cnpj": "11222333000181"}])
    assert s["estado"] == "erro" and sap.continuar == []


def test_erros_nao_repetem_nem_travam(tmp_path):
    sap = SapSimulado(ctes(4), sem_material=["670003"], etapa_falha=["670002"])
    s, r = executar(tmp_path, sap)
    assert r == {"670003": "Erro", "670002": "Erro", "670001": "Lançado", "670000": "Lançado"}
    assert [c[0] for c in sap.continuar] == ["670002", "670001", "670000"]


def test_tres_erros_seguidos_param(tmp_path):
    sap = SapSimulado(ctes(6), sem_material=ctes(6))
    s, r = executar(tmp_path, sap)
    assert s["estado"] == "erro" and len(r) == 3


def test_sem_confirmacao_para_e_pede_conferencia(tmp_path):
    sap = SapSimulado(ctes(3), sem_confirmar=["670002"])
    s, r = executar(tmp_path, sap, tempo_lancamento=10)
    assert s["estado"] == "erro" and r == {"670002": "Verificar"} and len(sap.continuar) == 1


def test_parar(tmp_path):
    (tmp_path / "PARAR").touch()
    sap = SapSimulado(ctes(3))
    s, _ = executar(tmp_path, sap)
    assert s["estado"] == "parado" and sap.continuar == []


def test_cadastro():
    assert cnpj_valido("11222333000181") and not cnpj_valido("11222333000182")
    assert cnpj_valido("12ABC34501DE35")
    assert erros(normalizar(BR)) == [] and normalizar(BR).item == "10"
    assert erros(normalizar({"pedido": "4500000001"})) == ["informe o BR ou o CNPJ"]
    assert erros(normalizar({"br": "1234567", "pedido": "123"})) == ["o pedido precisa ter 10 dígitos"]


def test_cliques_perdidos_na_rolagem_nao_encerram_a_lista(tmp_path):
    dados = ctes(20)
    pulados = sorted(dados, reverse=True)[:19]
    sap = SapSimulado(dados, preenchidos=pulados)
    original, perdidos = sap.clicar, []

    def clicar(x, y, vezes=1, intervalo=0):
        if vezes > 1 and not perdidos:
            perdidos.append(1)
            return
        original(x, y, vezes)
    sap.clicar = clicar
    s, _ = executar(tmp_path, sap)
    assert s["estado"] == "concluido" and perdidos and [c[0] for c in sap.continuar] == ["670000"]


def test_periodo_vai_para_os_campos(tmp_path):
    sap = SapSimulado(ctes(1))
    executar(tmp_path, sap, data_ini="05112026", data_fim="20112026")
    assert (sap.campos["ini"], sap.campos["fim"]) == ("05112026", "20112026")


def test_fecha_janela_deixada_pelo_modo_teste(tmp_path):
    sap = SapSimulado(ctes(2))
    executar(tmp_path, sap, modo_teste=True)
    assert sap.estado == "detalhe"
    s, _ = executar(tmp_path, sap)
    assert s["estado"] == "concluido" and len(sap.continuar) == 2


@pytest.mark.parametrize("estado", ["filtro", "multi", "aba"])
def test_fecha_janelas_de_filtro(tmp_path, estado):
    sap = SapSimulado(ctes(1))
    sap.estado = estado
    s, _ = executar(tmp_path, sap)
    assert s["estado"] == "concluido", s
