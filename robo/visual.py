"""HTML e CSS do painel. Todo texto variável passa por escape antes de virar HTML."""
from html import escape as e

CSS = """
<style>
:root{--azul:#0b2a4a;--azul2:#14508c;--acento:#0f8f83;--linha:#dde4ec;--texto:#15273a;
--suave:#5b6b7d;--ok:#13795b;--aviso:#9a6200;--erro:#b3261e}
.block-container{max-width:1180px;padding-top:1.4rem;padding-bottom:3rem}
[data-testid="stHeader"]{background:transparent}
#MainMenu,footer,[data-testid="stAppDeployButton"]{display:none}
.topo{display:flex;justify-content:space-between;align-items:center;gap:1rem;flex-wrap:wrap;
padding:1.5rem 1.7rem;margin-bottom:.6rem;border-radius:16px;color:#fff;
background:linear-gradient(115deg,var(--azul),var(--azul2))}
.topo .nome{font-size:clamp(1.35rem,3.2vw,1.9rem);font-weight:700;line-height:1.2;color:#fff}
.topo .sub{margin-top:.3rem;color:#cfe0f1;font-size:.95rem}
.selo{display:inline-flex;align-items:center;gap:.5rem;padding:.45rem .9rem;border-radius:99px;
background:rgba(255,255,255,.13);font-size:.88rem;font-weight:600;white-space:nowrap;color:#fff}
.selo i{width:.6rem;height:.6rem;border-radius:50%;background:#ffb4a9}
.selo.on i{background:#5ee0a0;animation:pulso 2s infinite}
@keyframes pulso{50%{box-shadow:0 0 0 6px rgba(94,224,160,.18)}}
[class*="st-key-cartao"]{background:#fff;border:1px solid var(--linha);border-radius:14px;
padding:1.2rem 1.3rem;box-shadow:0 1px 3px rgba(11,42,74,.05)}
.titulo{font-size:1.08rem;font-weight:700;color:var(--azul)}
.ajuda{color:var(--suave);font-size:.9rem;margin-top:.15rem}
.estado{border-left:5px solid var(--azul2);background:#eef4fb;border-radius:10px;
padding:.95rem 1.15rem;color:var(--texto)}
.estado b{display:block;font-size:1.1rem}
.estado span{color:var(--suave);font-size:.93rem;overflow-wrap:anywhere}
.estado.ok{border-color:var(--ok);background:#ebf7f2}
.estado.aviso{border-color:#d08a00;background:#fff7e6}
.estado.erro{border-color:var(--erro);background:#fdf0ef}
.contagem{display:flex;align-items:center;gap:1.2rem;background:#fff7e6;border:1px solid #f0cf8a;
border-radius:12px;padding:1.1rem 1.3rem;color:var(--texto)}
.contagem .seg{font-size:clamp(2.8rem,9vw,4.2rem);font-weight:800;line-height:1;color:var(--aviso);
min-width:1.3em;text-align:center;font-variant-numeric:tabular-nums}
.contagem b{display:block;font-size:1.2rem}.contagem span{color:var(--suave)}
.numeros{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:.8rem;margin:.9rem 0}
.numero{border:1px solid var(--linha);border-radius:12px;padding:.8rem 1rem;background:#fff}
.numero b{display:block;font-size:1.75rem;line-height:1.15;color:var(--azul);
font-variant-numeric:tabular-nums}
.numero span{color:var(--suave);font-size:.86rem}
.numero.ok b{color:var(--ok)}.numero.aviso b{color:var(--aviso)}.numero.erro b{color:var(--erro)}
.andando{height:5px;border-radius:9px;overflow:hidden;background:#dbe6f2;margin-top:.8rem}
.andando:after{content:"";display:block;height:100%;width:35%;background:var(--acento);
border-radius:9px;animation:vai 1.6s ease-in-out infinite}
@keyframes vai{from{transform:translateX(-100%)}to{transform:translateX(300%)}}
@media (max-width:640px){.topo{padding:1.15rem}.block-container{padding-left:.8rem;padding-right:.8rem}
[class*="st-key-cartao"]{padding:1rem .9rem}.numeros{grid-template-columns:1fr 1fr}}
@media (prefers-reduced-motion:reduce){.selo.on i,.andando:after{animation:none}}
</style>
"""


def topo(online=None):
    selo = "" if online is None else (
        f'<div class="selo {"on" if online else ""}"><i></i>'
        f'{"Robô conectado ao SAP" if online == "local" else "Robô online" if online else "Robô offline"}</div>')
    return (f'<div class="topo"><div><div class="nome">Lançamento de Fretes</div>'
            f'<div class="sub">CT-e lançados no SAP de forma automática</div></div>{selo}</div>')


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
