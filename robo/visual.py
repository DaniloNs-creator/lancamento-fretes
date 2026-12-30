"""HTML e CSS do painel. Todo texto variável passa por escape antes de virar HTML.

Identidade visual igual à do app SPED EFD 2.0 (AuditTaxCore): azul cobalto,
fonte de título condensada (Bahnschrift) e o motivo da barra "|".
"""
from html import escape as e

CSS = """
<style>
:root{
  --tinta:#141a2e;--suave:#566079;--linha:#d5dae6;--fundo:#edf0f5;--noite:#0b1020;
  --area:#2443c4;--trilho2:#1d2648;--claro:#a9b8ff;
  --ok:#1a7a46;--ok-bg:#def2e6;--ok-tx:#125431;
  --aviso:#b07400;--aviso-bg:#fcefd3;--aviso-tx:#6b4000;
  --erro:#c0202f;--erro-bg:#fbe7e9;--erro-tx:#8f1622;
  --titulo:Bahnschrift,"DIN Alternate","Roboto Condensed","Segoe UI",sans-serif;
  --corpo:"Segoe UI Variable Text","Segoe UI",system-ui,-apple-system,sans-serif;
  --mono:"Cascadia Mono",Consolas,"Roboto Mono",ui-monospace,monospace;
}
html,body,.stApp,.stApp input,.stApp textarea,.stApp select,.stApp button,
.stApp p,.stApp label,.stMarkdown{font-family:var(--corpo)}
.stApp :is(h1,h2,h3,h4){font-family:var(--titulo);letter-spacing:-.005em;text-wrap:balance}
/* Não deixar a fonte do texto sobrepor os ícones do Streamlit (Material Symbols). */
[data-testid="stIconMaterial"],.material-symbols-rounded,.material-symbols-outlined,
.material-icons,[data-testid="stExpanderToggleIcon"]{
  font-family:'Material Symbols Rounded','Material Symbols Outlined','Material Icons'!important}

.stApp{background:#fff}
.block-container{max-width:1120px;padding-top:1.1rem;padding-bottom:3rem}
[data-testid="stHeader"]{background:transparent}
#MainMenu,footer,[data-testid="stAppDeployButton"],[data-testid="stToolbar"]{display:none}
.stApp a{color:var(--area);text-decoration:none;font-weight:600}
.stApp a:hover{text-decoration:underline}
:focus-visible{outline:2px solid var(--area);outline-offset:2px}

/* ---------- cabeçalho (barra escura, igual ao SPED) ---------- */
.topo{display:flex;justify-content:space-between;align-items:center;gap:.5rem 1rem;
  flex-wrap:wrap;background:var(--noite);border-radius:10px;padding:13px 20px;margin-bottom:1.1rem}
.topo .marca{margin:0;color:#fff;font:600 22px/1.1 var(--titulo);white-space:nowrap;letter-spacing:-.005em}
.topo .marca::before,.topo .marca::after{content:"|";font-weight:300;opacity:.5;margin:0 .28em}
.topo .marca::before{margin-left:0}
.topo .sub{color:var(--claro);font-size:.9rem;margin-top:2px}
.selo{display:inline-flex;align-items:center;gap:.5rem;padding:6px 12px;border-radius:6px;
  font-size:.85rem;font-weight:600;color:#dfe4f5;background:var(--trilho2);white-space:nowrap}
.selo i{width:.6rem;height:.6rem;border-radius:50%;background:#ff9199;flex:none}
.selo.on i{background:#7fd6a4;animation:pulso 2s infinite}
@keyframes pulso{50%{box-shadow:0 0 0 6px rgba(127,214,164,.22)}}

/* ---------- cartões ---------- */
[class*="st-key-cartao"]{background:#fff;border:1px solid var(--linha);border-radius:8px;
  padding:18px 20px;margin-bottom:2px}
.titulo{font:600 21px/1.2 var(--titulo);color:var(--tinta);letter-spacing:-.005em;
  display:flex;align-items:baseline}
.titulo::before{content:"|";font-weight:300;color:var(--area);margin-right:.38em}
.ajuda{color:var(--suave);font-size:.93rem;margin-top:.3rem;line-height:1.5;max-width:80ch}

/* ---------- estado ---------- */
.estado{position:relative;border-radius:6px;padding:12px 16px 12px 18px;background:#e9edfb;color:var(--tinta)}
.estado:before{content:"";position:absolute;left:0;top:8px;bottom:8px;width:4px;
  border-radius:0 4px 4px 0;background:var(--area)}
.estado b{display:block;font:600 1.1rem/1.2 var(--titulo);letter-spacing:-.005em}
.estado span{color:var(--suave);font-size:.92rem;overflow-wrap:anywhere}
.estado.ok{background:var(--ok-bg);color:var(--ok-tx)}.estado.ok:before{background:var(--ok)}
.estado.ok span{color:#2b6b49}
.estado.aviso{background:var(--aviso-bg);color:var(--aviso-tx)}.estado.aviso:before{background:var(--aviso)}
.estado.aviso span{color:#7a5410}
.estado.erro{background:var(--erro-bg);color:var(--erro-tx)}.estado.erro:before{background:var(--erro)}
.estado.erro span{color:#90313a}
.andando{height:5px;border-radius:6px;overflow:hidden;background:#cfd8ef;margin-top:.8rem}
.andando:after{content:"";display:block;height:100%;width:34%;border-radius:6px;
  background:var(--area);animation:vai 1.1s ease-in-out infinite}
@keyframes vai{from{transform:translateX(-110%)}to{transform:translateX(320%)}}

/* ---------- contagem ---------- */
.contagem{display:flex;align-items:center;gap:1.2rem;border-radius:6px;padding:16px 18px;
  background:var(--aviso-bg);color:var(--aviso-tx)}
.contagem .seg{font:600 clamp(3rem,10vw,4.4rem)/1 var(--titulo);color:var(--aviso);
  min-width:1.2em;text-align:center;font-variant-numeric:tabular-nums}
.contagem b{display:block;font:600 1.2rem/1.2 var(--titulo)}.contagem span{color:#7a5410;font-size:.93rem}

/* ---------- números (iguais aos indicadores do SPED) ---------- */
.numeros{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:18px 26px;margin:14px 0}
.numero b{display:block;font:600 34px/1.1 var(--titulo);color:var(--area);letter-spacing:-.005em;
  font-variant-numeric:tabular-nums;overflow-wrap:anywhere}
.numero span{color:var(--suave);font-size:14px}
.numero.ok b{color:var(--ok)}.numero.aviso b{color:var(--aviso)}.numero.erro b{color:var(--erro)}

/* ---------- passos (como usar) ---------- */
.passos{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:16px 26px;margin:.4rem 0}
.passo{display:grid;grid-template-columns:auto 1fr;gap:4px 12px;align-items:start;align-content:start}
.passo .n{grid-row:1/3;font:600 30px/1 var(--titulo);color:var(--area)}
.passo .tx{font-size:14.5px;line-height:1.45;color:var(--suave)}
.passo .tx b{color:var(--tinta)}
.nota{margin-top:1rem;border-radius:6px;padding:12px 16px;font-size:.92rem;line-height:1.55;
  background:var(--aviso-bg);color:var(--aviso-tx)}
.nota b{color:var(--aviso-tx);font-weight:700}

/* ---------- controles do Streamlit ---------- */
[data-testid="stTabs"] [role="tab"]{padding:10px 4px;margin-right:16px}
[data-testid="stTabs"] [role="tab"] p{font-size:16px;font-weight:600}
[data-testid="stTabs"] [aria-selected="true"] p{color:var(--area)}
[data-baseweb="tab-highlight"]{background:var(--area)!important;height:3px!important}
[data-baseweb="tab-border"]{background:var(--linha)!important}

.stApp button[data-testid^="stBaseButton"]{min-height:44px;border-radius:6px;font-weight:600;
  transition:transform .12s,filter .15s,background .15s,border-color .15s,box-shadow .15s}
.stApp button[data-testid^="stBaseButton"]:active{transform:translateY(1px)}
.stApp button[data-testid="stBaseButton-primary"]{background:var(--area);border-color:var(--area);color:#fff}
.stApp button[data-testid="stBaseButton-primary"]:hover{filter:brightness(1.12);box-shadow:0 8px 20px -8px var(--area)}
.stApp button[data-testid="stBaseButton-secondary"]:hover{border-color:var(--area);color:var(--area)}
.stButton>button[kind="primary"],.stDownloadButton>button[kind="primary"]{
  background:var(--area);border-color:var(--area);color:#fff}

[data-testid="stDataFrame"],[data-testid="stDataEditor"]{border-radius:6px;overflow:hidden;
  border:1px solid var(--linha)}
[data-testid="stExpander"] details{border-radius:6px;border:1px solid var(--linha);background:#fff}
.stAlert{border-radius:6px}
.stApp input{min-height:40px}
/* log: fundo escuro e monoespaçado, igual ao SPED */
[data-testid="stCode"] pre,.stCode pre{background:var(--noite)!important;color:#dfe4f5!important;
  border-radius:6px;font:13px/1.7 var(--mono)!important}
[data-testid="stSpinner"]{padding:12px 16px;border-radius:6px;background:var(--noite)}
[data-testid="stSpinner"] :is(p,span,div){color:#dfe4f5}

/* ---------- responsivo ---------- */
@media (max-width:640px){
  .block-container{padding-left:.8rem;padding-right:.8rem}
  [class*="st-key-cartao"]{padding:14px 13px}.numeros{grid-template-columns:1fr 1fr}}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}
</style>
"""


def topo(online=None):
    selo = "" if online is None else (
        f'<div class="selo {"on" if online else ""}"><i></i>'
        f'{"Robô conectado ao SAP" if online == "local" else "Robô online" if online else "Robô offline"}</div>')
    return ('<div class="topo"><div><p class="marca">Lançamento de Fretes</p>'
            '<div class="sub">Lançamento automático de CT-e no SAP</div></div>'
            f'{selo}</div>')


def titulo(texto, ajuda=""):
    return f'<div class="titulo">{e(texto)}</div>' + (f'<div class="ajuda">{e(ajuda)}</div>' if ajuda else "")


def estado(tipo, texto, detalhe="", andando=False):
    return (f'<div class="estado {tipo}"><b>{e(texto)}</b><span>{e(detalhe)}</span>'
            f'{"<div class=andando></div>" if andando else ""}</div>')


def contagem(segundos):
    return (f'<div class="contagem"><div class="seg">{int(segundos)}</div><div>'
            '<b>Abra a tela do SAP agora</b><span>Deixe o SAP maximizado e na frente. '
            'Quando a contagem acabar, não mexa no mouse nem no teclado.</span></div></div>')


def numeros(itens):
    """itens: [(valor, rótulo, tipo)]"""
    return '<div class="numeros">' + "".join(
        f'<div class="numero {t if v else ""}"><b>{e(str(v))}</b><span>{e(r)}</span></div>'
        for v, r, t in itens) + "</div>"


def passos(itens):
    """Lista numerada e didática. Cada item pode trazer <b> para destacar (texto confiável)."""
    linhas = "".join(
        f'<div class="passo"><div class="n">{i}</div><div class="tx">{tx}</div></div>'
        for i, tx in enumerate(itens, 1))
    return f'<div class="passos">{linhas}</div>'


def nota(texto):
    """Aviso de destaque. 'texto' é conteúdo confiável (pode conter <b>)."""
    return f'<div class="nota">{texto}</div>'
