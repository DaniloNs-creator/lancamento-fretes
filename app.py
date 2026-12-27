import json
import subprocess
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

import pandas as pd
import streamlit as st

from robo import cadastro, pacote

RAIZ = Path(__file__).parent
EXECUCOES = RAIZ / "dados" / "execucoes"
VERSAO = "1.0"
NO_WINDOWS = sys.platform == "win32"

st.set_page_config(page_title="Lançamento de Fretes SAP", page_icon="🚚", layout="wide")


def ler_status(pasta):
    try:
        return json.loads((pasta / "status.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def ler_resultados(pasta):
    try:
        return pd.read_csv(pasta / "resultados.csv", sep=";", dtype=str,
                           encoding="utf-8-sig").fillna("")
    except (OSError, pd.errors.EmptyDataError):
        return pd.DataFrame()


def iniciar(config):
    pasta = EXECUCOES / datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    pasta.mkdir(parents=True)
    (pasta / "config.json").write_text(json.dumps(config, ensure_ascii=False), encoding="utf-8")
    with open(pasta / "saida.txt", "w", encoding="utf-8") as saida:
        st.session_state.processo = subprocess.Popen(
            [sys.executable, "-m", "robo.executar", str(pasta)], cwd=RAIZ,
            stdout=saida, stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NO_WINDOW)
    st.session_state.pasta = str(pasta)


def rodando():
    p = st.session_state.get("processo")
    return p is not None and p.poll() is None


st.title("🚚 Lançamento de Fretes no SAP")
st.caption("Monitor CT-e (ZHBRMM_CTE_MONITOR): lança todos os CT-e com bolinha vermelha.")

st.caption(f"Versão {VERSAO}")


def pagina_da_nuvem():
    """O servidor não alcança o SAP de ninguém: aqui só se entrega o robô."""
    st.info("O robô usa o mouse e o teclado do computador onde o SAP está aberto. "
            "Por isso ele roda no seu computador, e não neste site.")
    st.subheader("1. Baixe o robô")
    st.download_button("Baixar o robô", pacote.gerar(RAIZ), f"LancamentoFretes_{VERSAO}.zip",
                       "application/zip", type="primary", icon="⬇️")
    st.subheader("2. Abra no computador do SAP")
    st.markdown("""
- É preciso ter Windows e [Python](https://www.python.org/downloads/) instalados.
- Extraia o zip em uma pasta sua e dê dois cliques em `iniciar.bat`.
- Na primeira vez ele instala o que falta, com internet. Depois o painel abre no navegador.
""")
    st.subheader("3. Faça o primeiro teste")
    st.markdown("""
- Deixe o SAP logado e maximizado, em 1920x1080, com a escala do Windows em 100%.
- Preencha o BR ou o CNPJ, o pedido e o período.
- Mantenha o **modo teste** ligado: ele preenche um CT-e e para antes do Continuar.
- Se ficou certo, desligue o modo teste e rode com **Máximo de CT-e = 1**.
- **Emergência:** leve o mouse ao canto superior esquerdo da tela.
""")
    st.subheader("Atualizar para uma versão nova")
    st.markdown("Feche o painel, baixe de novo e extraia por cima da pasta antiga. "
                "As transportadoras e o histórico são mantidos.")


if not NO_WINDOWS:
    pagina_da_nuvem()
    st.stop()

aba_lancar, aba_historico = st.tabs(["Lançar", "Histórico"])

with aba_lancar:
    st.subheader("1. Transportadoras")
    st.caption("Preencha o BR ou o CNPJ, e o pedido. Com os dois, o robô filtra pelo BR "
               "e confere o CNPJ em cada CT-e.")
    if "base" not in st.session_state:
        linhas = [vars(t) for t in cadastro.carregar()]
        st.session_state.base = pd.DataFrame(
            linhas, columns=["ativo", "nome", "br", "cnpj", "pedido", "item"])
    tabela = st.data_editor(
        st.session_state.base, num_rows="dynamic", hide_index=True, width="stretch",
        disabled=rodando(), key="tabela",
        column_config={
            "ativo": st.column_config.CheckboxColumn("Lançar", default=True, width="small"),
            "nome": st.column_config.TextColumn("Transportadora"),
            "br": st.column_config.TextColumn("BR (código)"),
            "cnpj": st.column_config.TextColumn("CNPJ"),
            "pedido": st.column_config.TextColumn("Pedido"),
            "item": st.column_config.TextColumn("Item", default="10", width="small"),
        })
    todas = [cadastro.normalizar(d) for d in tabela.to_dict("records")]
    todas = [t for t in todas if t.nome or t.br or t.cnpj or t.pedido]
    problemas = [f"Linha {i}: {', '.join(e)}." for i, t in enumerate(todas, 1)
                 if t.ativo and (e := cadastro.erros(t))]
    for p in problemas:
        st.error(p)
    if st.button("Salvar transportadoras", icon="💾", disabled=rodando()):
        cadastro.salvar(todas)
        st.toast("Transportadoras salvas.")

    st.subheader("2. Período de emissão e opções")
    hoje = date.today()
    fim_mes = (hoje.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
    c1, c2, c3, c4 = st.columns(4)
    ini = c1.date_input("Data de emissão: de", hoje.replace(day=1), format="DD/MM/YYYY")
    fim = c2.date_input("até", fim_mes, format="DD/MM/YYYY")
    if ini > fim:
        st.error("A data inicial é maior que a final.")
    espera = c3.number_input("Espera para abrir o SAP (s)", 5, 60, 15)
    limite = c4.number_input("Máximo de CT-e (0 = todos)", 0, 5000, 0)
    teste = st.toggle("Modo teste: preenche o primeiro CT-e e para antes do Continuar", value=True)

    ativos = [t for t in todas if t.ativo]
    st.subheader("3. Executar")
    st.info("Deixe o SAP já logado. Ao iniciar, você tem o tempo de espera para trazer a janela "
            "do SAP maximizada para a frente. Depois, não use o mouse nem o teclado. "
            "**Emergência:** leve o mouse ao canto superior esquerdo da tela.")
    b1, b2, _ = st.columns([1, 1, 3])
    if b1.button("Iniciar teste" if teste else "Iniciar lançamento", type="primary", icon="▶️",
                 width="stretch",
                 disabled=rodando() or not ativos or bool(problemas) or ini > fim):
        cadastro.salvar(todas)
        iniciar({"transportadoras": [vars(t) for t in ativos],
                 "data_ini": ini.strftime("%d%m%Y"), "data_fim": fim.strftime("%d%m%Y"),
                 "espera": int(espera), "limite": int(limite), "modo_teste": teste})
        st.rerun()
    if b2.button("Parar", icon="⏹️", width="stretch", disabled=not rodando()):
        (Path(st.session_state.pasta) / "PARAR").touch()
        st.toast("O robô vai parar no próximo ponto seguro.")

    @st.fragment(run_every=1 if rodando() else None)
    def acompanhamento():
        if "pasta" not in st.session_state:
            return
        pasta = Path(st.session_state.pasta)
        s = ler_status(pasta)
        ativo = rodando()
        if s is None:
            if ativo:
                st.write("Iniciando o robô…")
            else:
                st.error("O robô não abriu. Veja o motivo abaixo.")
                st.code((pasta / "saida.txt").read_text(encoding="utf-8", errors="replace"))
            return
        if s["estado"] == "contagem":
            st.warning(f"### Abra a tela do SAP agora: {s['contagem']} s")
        elif s["estado"] == "concluido":
            st.success(s["mensagem"])
        elif s["estado"] == "parado":
            st.warning(s["mensagem"])
        elif s["estado"] == "erro":
            st.error(s["mensagem"])
            if (pasta / "erro.png").exists():
                with st.expander("Tela no momento do erro"):
                    st.image(str(pasta / "erro.png"))
        elif not ativo:
            st.error("O robô foi encerrado no meio. Confira o último CT-e no SAP.")
        else:
            st.info(f"Lançando {s['transportadora']} · CT-e {s['atual'] or '…'}")

        r = ler_resultados(pasta)
        if not r.empty:
            cont = r["situacao"].value_counts()
            for col, nome in zip(st.columns(4), ["Lançado", "Corrigir manual", "Erro", "Verificar"]):
                col.metric(nome, int(cont.get(nome, 0)))
            st.dataframe(r, hide_index=True, width="stretch")
        with st.expander("Registro do robô"):
            st.code("\n".join(reversed(s["log"])) or "Sem registros ainda.")
        if not ativo and st.session_state.get("processo") is not None:
            st.session_state.processo = None
            st.rerun()

    acompanhamento()

with aba_historico:
    pastas = sorted(EXECUCOES.glob("*"), reverse=True) if EXECUCOES.exists() else []
    if not pastas:
        st.write("Nenhuma execução ainda.")
    else:
        p = st.selectbox("Execução", pastas, format_func=lambda x: x.name)
        s, r = ler_status(p), ler_resultados(p)
        if s:
            st.write(s["mensagem"] or "Execução sem encerramento registrado.")
        st.dataframe(r, hide_index=True, width="stretch")
        if not r.empty:
            st.download_button("Baixar resultados (CSV)", (p / "resultados.csv").read_bytes(),
                               f"fretes_{p.name}.csv", "text/csv", icon="⬇️")
