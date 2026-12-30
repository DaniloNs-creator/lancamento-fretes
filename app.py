import hmac
import os
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone

import pandas as pd
import streamlit as st

from robo import cadastro, visual
from robo.execucao import ATIVOS, Local, Nuvem
from robo.fila import ErroFila, Fila, GitHub, segundos_desde

NUVEM = sys.platform != "win32" or "FRETES_NUVEM" in os.environ
BRASILIA = timezone(timedelta(hours=-3))
COLUNAS = {"hora": "Hora", "transportadora": "Transportadora", "numero": "CT-e",
           "situacao": "Situação", "pedido": "Pedido", "item": "Item", "obs": "Observação"}

st.set_page_config(page_title="Lançamento de Fretes", page_icon="🚚", layout="wide")
st.html(visual.CSS)


def html(texto):
    st.markdown(texto, unsafe_allow_html=True)


def segredo(nome):
    try:
        return st.secrets[nome]
    except (KeyError, FileNotFoundError):
        return ""


# ---------- acesso ----------
@st.cache_resource
def tentativas():
    return {"erros": 0, "ate": 0.0}


def exigir_senha(senha):
    if st.session_state.get("liberado"):
        return
    html(visual.topo())
    _, meio, _ = st.columns([1, 1.4, 1])
    with meio, st.container(key="cartao_login"):
        html(visual.titulo("Acesso", "Informe a senha para usar o painel."))
        with st.form("login", border=False):
            digitada = st.text_input("Senha", type="password")
            entrar = st.form_submit_button("Entrar", type="primary", width="stretch")
        t = tentativas()
        if entrar:
            if time.time() < t["ate"]:
                st.error("Muitas tentativas. Aguarde 5 minutos.")
            elif hmac.compare_digest(digitada.encode(), senha.encode()):
                t["erros"] = 0
                st.session_state.liberado = True
                st.rerun()
            else:
                t["erros"] += 1
                if t["erros"] >= 10:
                    t.update(erros=0, ate=time.time() + 300)
                st.error("Senha incorreta.")
    st.stop()


@st.cache_resource
def backend_local():
    return Local()


@st.cache_resource
def backend_nuvem(repo, token):
    return Nuvem(Fila(GitHub(repo, token)))


if NUVEM:
    if not (segredo("fila_token") and segredo("fila_repo")):
        html(visual.topo())
        st.write("")
        html(visual.estado("aviso", "Painel em configuração",
                           "Falta cadastrar a conexão com o robô nos Secrets do app."))
        st.stop()
    if segredo("senha"):  # opcional: sem ela, o painel fica aberto a quem tiver o link
        exigir_senha(segredo("senha"))
    robo = backend_nuvem(segredo("fila_repo"), segredo("fila_token"))
else:
    robo = backend_local()


@st.cache_data(ttl=3 if NUVEM else 0.5, show_spinner=False)
def situacao():
    return robo.painel()


@st.cache_data(ttl=20, show_spinner=False)
def historico():
    return robo.historico()


def quando(iso):
    try:
        return datetime.fromisoformat(iso).astimezone(BRASILIA).strftime("%d/%m/%Y %H:%M")
    except (TypeError, ValueError):
        return "-"


def tabela_resultados(linhas):
    df = pd.DataFrame(linhas, columns=list(COLUNAS)).rename(columns=COLUNAS)
    st.dataframe(df, hide_index=True, width="stretch")
    return df


def cartoes(e):
    c = e.get("contagens") or {}
    html(visual.numeros([
        (c.get("Lançado", 0) + c.get("Teste", 0), "Testados" if c.get("Teste") else "Lançados", "ok"),
        (c.get("Corrigir manual", 0), "Corrigir manual", "aviso"),
        (c.get("Erro", 0), "Com erro", "erro"),
        (c.get("Verificar", 0), "Verificar no SAP", "erro")]))


def mostrar_execucao(e):
    s = e["estado"]
    if s == "aguardando":
        html(visual.estado("", "Enviando para o robô", "Ele começa em alguns segundos.", True))
    elif s == "contagem":
        restam = 15 if e.get("contagem") is None else e["contagem"]
        if NUVEM:  # o status chega com atraso: calcula pelo horário de início
            restam = e.get("config", {}).get("espera", 15) - segundos_desde(e.get("inicio"))
        html(visual.contagem(max(0, restam)))
    elif s == "rodando":
        if NUVEM and segundos_desde(e.get("atualizado")) > 200:
            html(visual.estado("erro", "Sem contato com o robô",
                               "Confira se o computador do SAP está ligado e com internet."))
        else:
            html(visual.estado("", f"Lançando {e.get('transportadora') or ''}",
                               f"CT-e {e['atual']}" if e.get("atual") else "Consultando a lista no SAP",
                               True))
    else:
        tipo, texto = {"concluido": ("ok", "Concluído"), "parado": ("aviso", "Interrompido")}.get(
            s, ("erro", "Parou por segurança"))
        html(visual.estado(tipo, texto, e.get("mensagem", "").removeprefix("Concluído. ")))
    if e.get("resultados") or s not in ("aguardando", "contagem"):
        cartoes(e)
    if e.get("resultados"):
        tabela_resultados(e["resultados"])
    if e.get("cortado"):
        st.caption("Lista longa: aqui aparecem só os itens que exigem atenção.")
    if e.get("log"):
        with st.expander("Registro detalhado"):
            st.code("\n".join(reversed(e["log"])))


# ---------- página ----------
try:
    online, atual = situacao()
except ErroFila as erro:
    html(visual.topo(False))
    st.error(str(erro))
    st.stop()

ativa = bool(atual and atual["estado"] in ATIVOS)
html(visual.topo(online if NUVEM else "local"))

aba_novo, aba_historico, aba_baixar = st.tabs(["Lançamento", "Histórico", "Baixar aplicativo"])


@st.fragment(run_every=1 if ativa else None)
def acompanhamento():
    try:
        _, e = situacao()
        if e is None and st.session_state.get("numero"):
            e = robo.ultima(st.session_state.numero)
    except ErroFila as erro:
        st.warning(f"{erro} Tentando de novo.")
        return
    if e is None:
        return
    with st.container(key="cartao_execucao"):
        mostrar_execucao(e)
        if e["estado"] in ATIVOS:
            if st.button("Parar", icon=":material/stop_circle:"):
                robo.parar(e["numero"])
                st.toast("O robô vai parar no próximo ponto seguro.")
    if ativa and e["estado"] not in ATIVOS:
        st.session_state.numero = e["numero"]
        situacao.clear()
        historico.clear()
        st.rerun()


with aba_novo:
    acompanhamento()

    with st.container(key="cartao_transportadoras"):
        html(visual.titulo("Transportadoras",
                           "Marque as que entram agora. No modo criação, informe CNPJ, "
                           "quantidade de CT-e e valor total — o pedido é criado no SAP."))
        criar = st.toggle(
            "Criar o pedido no ME21N antes de lançar", value=False, disabled=ativa,
            help="O robô cria o pedido de frete (ME21N) de cada transportadora e, em "
                 "seguida, lança os CT-e. Sem marcar, ele só lança usando o pedido informado.")
        colunas = ["ativo", "nome", "br", "cnpj", "pedido", "item", "quantidade", "valor"]
        if "base" not in st.session_state:
            base = pd.DataFrame(robo.cadastro())
            for c in colunas:
                if c not in base.columns:
                    base[c] = True if c == "ativo" else ""
            st.session_state.base = base[colunas]
        ordem = (["ativo", "nome", "cnpj", "quantidade", "valor", "item"] if criar
                 else ["ativo", "nome", "br", "cnpj", "pedido", "item"])
        tabela = st.data_editor(
            st.session_state.base, num_rows="dynamic", hide_index=True, width="stretch",
            disabled=ativa, key="tabela", column_order=ordem, column_config={
                "ativo": st.column_config.CheckboxColumn(
                    "Criar e lançar" if criar else "Lançar", default=True, width="small"),
                "nome": st.column_config.TextColumn("Transportadora"),
                "br": st.column_config.TextColumn("BR (código)"),
                "cnpj": st.column_config.TextColumn("CNPJ"),
                "pedido": st.column_config.TextColumn("Pedido"),
                "item": st.column_config.TextColumn("Item", default="10", width="small"),
                "quantidade": st.column_config.TextColumn("Qtd. CT-e", width="small"),
                "valor": st.column_config.TextColumn("Valor total (R$)")})
        todas = [cadastro.normalizar(d) for d in tabela.to_dict("records")]
        todas = [t for t in todas
                 if t.nome or t.br or t.cnpj or t.pedido or t.quantidade or t.valor]
        problemas = [f"Linha {i}: {', '.join(p)}." for i, t in enumerate(todas, 1)
                     if t.ativo and (p := cadastro.erros(t, criar=criar))]
        for p in problemas:
            st.error(p)

    with st.container(key="cartao_periodo"):
        html(visual.titulo("Período de emissão"))
        hoje = datetime.now(BRASILIA).date()
        fim_mes = (hoje.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
        c1, c2 = st.columns(2)
        ini = c1.date_input("De", hoje.replace(day=1), format="DD/MM/YYYY", disabled=ativa)
        fim = c2.date_input("Até", fim_mes, format="DD/MM/YYYY", disabled=ativa)
        if ini > fim:
            st.error("A data inicial é maior que a final.")
        val_ini = val_fim = hoje
        if criar:
            html(visual.titulo("Validade do pedido",
                               "Início é a data do lançamento; o fim você define."))
            v1, v2 = st.columns(2)
            val_ini = v1.date_input("Validade de", hoje, format="DD/MM/YYYY", disabled=ativa)
            val_fim = v2.date_input("Validade até", hoje + timedelta(days=4),
                                    format="DD/MM/YYYY", disabled=ativa)
            if val_ini > val_fim:
                st.error("A validade inicial é maior que a final.")
        teste = st.toggle("Modo teste", value=True, disabled=ativa,
                          help=("Preenche o pedido no ME21N e para antes de gravar." if criar
                                else "Preenche o primeiro CT-e e para antes do Continuar."))
        with st.expander("Opções avançadas"):
            o1, o2 = st.columns(2)
            limite = o1.number_input("Máximo de CT-e (0 = todos)", 0, 5000, 0, disabled=ativa)
            espera = o2.number_input("Espera para a tela do SAP (s)", 5, 60, 15, disabled=ativa)

    ativos = [t for t in todas if t.ativo]
    if not online:
        st.warning("O robô está offline. Abra o robô na máquina do SAP "
                   "(baixe na aba Baixar aplicativo) para liberar o Iniciar.")
    if not teste and not ativa:
        st.caption("Criação e lançamento reais: o robô cria o pedido e lança os CT-e no SAP."
                   if criar else
                   "Lançamento real: todos os CT-e com bolinha vermelha do período serão lançados.")
    rotulo = ("Iniciar teste" if teste else "Criar e lançar" if criar else "Iniciar lançamento")
    if st.button(rotulo, type="primary", icon=":material/play_arrow:", width="stretch",
                 disabled=(ativa or not online or not ativos or bool(problemas)
                           or ini > fim or (criar and val_ini > val_fim))):
        try:
            situacao.clear()
            if (robo.painel()[1] or {}).get("estado") not in ATIVOS:  # outra pessoa pode ter iniciado
                robo.salvar_cadastro([vars(t) for t in todas])
                cfg = {"transportadoras": [vars(t) for t in ativos],
                       "data_ini": ini.strftime("%d%m%Y"), "data_fim": fim.strftime("%d%m%Y"),
                       "espera": int(espera), "limite": int(limite), "modo_teste": teste,
                       "criar_pedido": criar}
                if criar:
                    cfg["data_ini_val"] = val_ini.strftime("%d%m%Y")
                    cfg["data_fim_val"] = val_fim.strftime("%d%m%Y")
                st.session_state.numero = robo.iniciar(cfg)
            situacao.clear()
            st.rerun()
        except ErroFila as erro:
            st.error(str(erro))

with aba_historico:
    try:
        passadas = historico()
    except ErroFila as erro:
        passadas = []
        st.error(str(erro))
    if not passadas:
        with st.container(key="cartao_vazio"):
            html(visual.titulo("Nenhuma execução ainda", "Os lançamentos concluídos aparecem aqui."))
    else:
        def soma(k):
            return sum((x.get("contagens") or {}).get(k, 0) for x in passadas)
        html(visual.numeros([(len(passadas), "Execuções recentes", ""), (soma("Lançado"), "CT-e lançados", "ok"),
                             (soma("Corrigir manual"), "Corrigir manual", "aviso"),
                             (soma("Erro") + soma("Verificar"), "Erros e a verificar", "erro")]))
        with st.container(key="cartao_historico"):
            x = st.selectbox("Execução", passadas, format_func=lambda x: (
                f"{quando(x.get('criado'))} · " + ", ".join(
                    cadastro.normalizar(t).rotulo for t in x.get("config", {}).get("transportadoras", []))))
            mostrar_execucao(x)
            if x.get("resultados"):
                df = pd.DataFrame(x["resultados"], columns=list(COLUNAS)).rename(columns=COLUNAS)
                st.download_button("Exportar resultado (CSV)",
                                   df.to_csv(index=False, sep=";").encode("utf-8-sig"),
                                   "resultado_fretes.csv", "text/csv", icon=":material/table_view:")

PROGRAMA = ("https://github.com/DaniloNs-creator/lancamento-fretes/releases/latest/download/"
            "RoboFretes.zip")


@st.cache_resource(ttl=300, max_entries=1, show_spinner="Preparando o download...")
def pacote():
    """Busca o pacote só no clique; depois fica guardado por alguns minutos no site.
    Cache curto (5 min) para que uma versão nova do robô chegue rápido ao download."""
    with urllib.request.urlopen(PROGRAMA, timeout=120) as r:
        dados = r.read()
    if dados[:2] != b"PK":
        raise OSError("pacote indisponível")
    return dados


with aba_baixar, st.container(key="cartao_baixar"):
    html(visual.titulo("Baixar aplicativo",
                       "Pacote para Windows. Não precisa instalar nada. "
                       "Use só na máquina onde o SAP abre, uma única vez."))
    st.download_button("Baixar o robô", pacote, "RoboFretes.zip", "application/zip",
                       type="primary", on_click="ignore", icon=":material/download:")
    st.caption("Depois do clique, o download pode levar até 1 minuto para começar. "
               "Se falhar, o pacote ainda está sendo gerado: tente de novo em alguns minutos.")
    st.write("")
    html(visual.titulo("Como usar", "Só na máquina onde o SAP abre, e uma única vez."))
    html(visual.passos([
        "Baixe e <b>extraia a pasta</b> <b>RoboFretes</b> (botão direito no arquivo → <b>Extrair tudo</b>).",
        "Abra a pasta e dê dois cliques em <b>Robo de Fretes.bat</b>.",
        "Na primeira vez, cole a <b>chave do GitHub</b> e tecle Enter.",
        "Deixe a janela aberta e volte à aba <b>Lançamento</b>."]))
    html(visual.nota(
        'Se o Windows avisar que o arquivo é <b>"pouco comum"</b>: é um aviso de reputação, '
        'não um vírus — o programa é novo. Clique em <b>Mais informações</b> e em '
        '<b>Executar assim mesmo</b> (ou <b>Manter</b>). Se a opção não aparecer, a empresa '
        'bloqueia programas novos: peça à TI para liberar.'))
