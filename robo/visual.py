"""HTML e CSS do painel. Todo texto variável passa por escape antes de virar HTML."""
from html import escape as e

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

:root{
  --azul:#0b2a4a;--azul2:#14508c;--azul3:#1f6fb8;--acento:#0f8f83;
  --linha:#e3e9f1;--linha2:#eef2f7;--fundo:#f4f7fb;
  --texto:#13273d;--suave:#5f6f82;--suave2:#8795a6;
  --ok:#0f7a58;--ok-bg:#e9f7f1;--aviso:#9a6200;--aviso-bg:#fff6e4;
  --erro:#b3261e;--erro-bg:#fdeeec;--info-bg:#eaf2fb;
  --sombra:0 1px 2px rgba(11,42,74,.06),0 6px 20px rgba(11,42,74,.06);
  --sombra2:0 2px 4px rgba(11,42,74,.08),0 14px 34px rgba(11,42,74,.10);
  --raio:16px;
}

.stApp,.stApp button,.stApp input,.stApp textarea,.stApp select,
.stApp p,.stApp label,.stApp h1,.stApp h2,.stApp h3,.stApp h4,.stMarkdown{
  font-family:'Inter',-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif}
/* NÃO deixar o Inter sobrepor a fonte dos ícones do Streamlit (Material Symbols),
   senão os ícones viram texto ("stop_circle", setas dos expansores). */
[data-testid="stIconMaterial"],.material-symbols-rounded,.material-symbols-outlined,
.material-icons,[data-testid="stExpanderToggleIcon"]{
  font-family:'Material Symbols Rounded','Material Symbols Outlined','Material Icons'!important}
.stApp{background:
  radial-gradient(1200px 520px at 100% -10%,#e9f1fb 0%,rgba(233,241,251,0) 60%),
  radial-gradient(900px 480px at -10% 0%,#eaf6f3 0%,rgba(234,246,243,0) 55%),var(--fundo)}
.block-container{max-width:1200px;padding-top:1.3rem;padding-bottom:3.5rem}
[data-testid="stHeader"]{background:transparent}
#MainMenu,footer,[data-testid="stAppDeployButton"],[data-testid="stToolbar"]{display:none}
.stApp a{color:var(--azul3);text-decoration:none;font-weight:600}
.stApp a:hover{text-decoration:underline}

/* ---------- cabeçalho ---------- */
.topo{position:relative;display:flex;justify-content:space-between;align-items:center;
  gap:1rem;flex-wrap:wrap;padding:1.6rem 1.9rem;margin-bottom:1rem;border-radius:20px;
  color:#fff;overflow:hidden;box-shadow:var(--sombra2);
  background:linear-gradient(118deg,#0a2644 0%,#133f74 52%,#176aa6 100%)}
.topo:before{content:"";position:absolute;inset:0;opacity:.5;pointer-events:none;
  background:
    radial-gradient(420px 220px at 88% -40%,rgba(94,224,160,.35),transparent 70%),
    radial-gradient(360px 220px at 12% 150%,rgba(31,111,184,.55),transparent 70%)}
.topo .marca{display:flex;align-items:center;gap:1rem;position:relative;z-index:1}
.topo .logo{display:flex;align-items:center;justify-content:center;width:54px;height:54px;
  border-radius:15px;font-size:1.7rem;flex:none;
  background:rgba(255,255,255,.14);border:1px solid rgba(255,255,255,.22);
  box-shadow:inset 0 1px 0 rgba(255,255,255,.25)}
.topo .nome{font-size:clamp(1.4rem,3.2vw,2rem);font-weight:800;line-height:1.15;color:#fff;
  letter-spacing:-.02em}
.topo .sub{margin-top:.25rem;color:#d3e4f6;font-size:.95rem}
.selo{position:relative;z-index:1;display:inline-flex;align-items:center;gap:.55rem;
  padding:.5rem 1rem;border-radius:99px;font-size:.88rem;font-weight:600;white-space:nowrap;
  color:#fff;background:rgba(255,255,255,.12);border:1px solid rgba(255,255,255,.2)}
.selo i{width:.62rem;height:.62rem;border-radius:50%;background:#ffb4a9;flex:none}
.selo.on i{background:#5ee0a0;animation:pulso 2s infinite}
@keyframes pulso{50%{box-shadow:0 0 0 7px rgba(94,224,160,.22)}}

/* ---------- cartões ---------- */
[class*="st-key-cartao"]{background:#fff;border:1px solid var(--linha);border-radius:var(--raio);
  padding:1.3rem 1.4rem;box-shadow:var(--sombra);margin-bottom:.2rem;
  animation:surge .5s cubic-bezier(.2,.7,.3,1) both}
[class*="st-key-cartao"]:hover{box-shadow:var(--sombra2);border-color:#d6e0ec;transition:.25s}
@keyframes surge{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
.titulo{font-size:1.12rem;font-weight:700;color:var(--azul);letter-spacing:-.01em;
  display:flex;align-items:center;gap:.5rem}
.titulo:before{content:"";width:4px;height:1.05em;border-radius:3px;
  background:linear-gradient(var(--acento),var(--azul2))}
.ajuda{color:var(--suave);font-size:.92rem;margin-top:.35rem;line-height:1.5}

/* ---------- estado ---------- */
.estado{position:relative;border-radius:13px;padding:1rem 1.2rem 1rem 1.3rem;
  background:var(--info-bg);color:var(--texto);border:1px solid #d7e5f7}
.estado:before{content:"";position:absolute;left:0;top:10px;bottom:10px;width:5px;
  border-radius:0 5px 5px 0;background:var(--azul2)}
.estado b{display:block;font-size:1.12rem;font-weight:700}
.estado span{color:var(--suave);font-size:.93rem;overflow-wrap:anywhere}
.estado.ok{background:var(--ok-bg);border-color:#bfe7d7}.estado.ok:before{background:var(--ok)}
.estado.aviso{background:var(--aviso-bg);border-color:#f2d79a}.estado.aviso:before{background:#d08a00}
.estado.erro{background:var(--erro-bg);border-color:#f3c9c5}.estado.erro:before{background:var(--erro)}

/* ---------- contagem ---------- */
.contagem{display:flex;align-items:center;gap:1.3rem;border-radius:14px;padding:1.2rem 1.4rem;
  color:var(--texto);background:linear-gradient(100deg,#fff6e4,#fdeccb);border:1px solid #f0cf8a}
.contagem .seg{font-size:clamp(3rem,10vw,4.6rem);font-weight:800;line-height:1;color:var(--aviso);
  min-width:1.3em;text-align:center;font-variant-numeric:tabular-nums;
  text-shadow:0 2px 0 rgba(154,98,0,.1)}
.contagem b{display:block;font-size:1.25rem;font-weight:700}.contagem span{color:#7a6230}

/* ---------- números ---------- */
.numeros{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:.9rem;margin:1rem 0}
.numero{position:relative;border:1px solid var(--linha);border-radius:14px;padding:1rem 1.15rem;
  background:#fff;overflow:hidden;box-shadow:var(--sombra)}
.numero:before{content:"";position:absolute;left:0;right:0;top:0;height:4px;background:var(--azul2)}
.numero b{display:block;font-size:1.95rem;line-height:1.1;color:var(--azul);font-weight:800;
  font-variant-numeric:tabular-nums;letter-spacing:-.02em}
.numero span{color:var(--suave);font-size:.85rem;font-weight:500}
.numero.ok:before{background:var(--ok)}.numero.ok b{color:var(--ok)}
.numero.aviso:before{background:var(--aviso)}.numero.aviso b{color:var(--aviso)}
.numero.erro:before{background:var(--erro)}.numero.erro b{color:var(--erro)}

/* ---------- barra de progresso ---------- */
.andando{height:6px;border-radius:9px;overflow:hidden;background:#dbe6f2;margin-top:.9rem}
.andando:after{content:"";display:block;height:100%;width:35%;border-radius:9px;
  background:linear-gradient(90deg,var(--acento),var(--azul3));animation:vai 1.5s ease-in-out infinite}
@keyframes vai{from{transform:translateX(-110%)}to{transform:translateX(320%)}}

/* ---------- passos (como usar) ---------- */
.passos{display:grid;gap:.7rem;margin:.3rem 0 .2rem}
.passo{display:flex;gap:.9rem;align-items:flex-start;padding:.85rem 1rem;border-radius:12px;
  background:var(--linha2);border:1px solid var(--linha)}
.passo .n{flex:none;width:28px;height:28px;border-radius:50%;display:flex;align-items:center;
  justify-content:center;font-weight:700;font-size:.9rem;color:#fff;
  background:linear-gradient(var(--azul3),var(--azul2))}
.passo .tx{color:var(--texto);font-size:.95rem;line-height:1.5}
.passo .tx b{color:var(--azul)}
.nota{margin-top:1rem;border-radius:12px;padding:.9rem 1.1rem;font-size:.92rem;line-height:1.55;
  background:var(--aviso-bg);border:1px solid #f0d79a;color:#5f4a16}
.nota b{color:var(--aviso)}

/* ---------- controles do Streamlit ---------- */
.stTabs [data-baseweb="tab-list"]{gap:.35rem;background:#fff;padding:.3rem;border-radius:12px;
  border:1px solid var(--linha);box-shadow:var(--sombra);margin-bottom:.4rem}
.stTabs [data-baseweb="tab"]{height:auto;padding:.55rem 1.05rem;border-radius:9px;
  font-weight:600;color:var(--suave)}
.stTabs [data-baseweb="tab"]:hover{color:var(--azul);background:var(--linha2)}
.stTabs [aria-selected="true"]{background:linear-gradient(var(--azul2),var(--azul));color:#fff!important}
.stTabs [data-baseweb="tab-highlight"],.stTabs [data-baseweb="tab-border"]{display:none}

.stButton>button,.stDownloadButton>button{border-radius:11px;font-weight:600;padding:.6rem 1.1rem;
  border:1px solid var(--linha);transition:.2s;box-shadow:0 1px 2px rgba(11,42,74,.06)}
.stButton>button:hover,.stDownloadButton>button:hover{transform:translateY(-1px);
  box-shadow:var(--sombra)}
.stButton>button[kind="primary"],.stDownloadButton>button[kind="primary"],
[data-testid="stBaseButton-primary"]{
  border:none;color:#fff!important;background:linear-gradient(100deg,var(--acento),var(--azul2))}
.stButton>button[kind="primary"]:hover,.stDownloadButton>button[kind="primary"]:hover,
[data-testid="stBaseButton-primary"]:hover{filter:brightness(1.06)}

[data-testid="stDataFrame"],[data-testid="stDataEditor"]{border-radius:12px;overflow:hidden;
  border:1px solid var(--linha)}
[data-testid="stExpander"] details{border-radius:12px;border:1px solid var(--linha);background:#fff}
.stAlert{border-radius:12px}

/* ---------- responsivo ---------- */
@media (max-width:640px){
  .topo{padding:1.2rem 1.25rem}.block-container{padding-left:.8rem;padding-right:.8rem}
  [class*="st-key-cartao"]{padding:1.05rem .95rem}.numeros{grid-template-columns:1fr 1fr}
  .topo .logo{width:46px;height:46px;font-size:1.4rem}}
@media (prefers-reduced-motion:reduce){
  .selo.on i,.andando:after,[class*="st-key-cartao"]{animation:none}
  .stButton>button:hover,.stDownloadButton>button:hover{transform:none}}
</style>
"""


def topo(online=None):
    selo = "" if online is None else (
        f'<div class="selo {"on" if online else ""}"><i></i>'
        f'{"Robô conectado ao SAP" if online == "local" else "Robô online" if online else "Robô offline"}</div>')
    return (f'<div class="topo"><div class="marca"><div class="logo">🚚</div>'
            f'<div><div class="nome">Lançamento de Fretes</div>'
            f'<div class="sub">Lançamento automático de CT-e no SAP</div></div></div>{selo}</div>')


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
