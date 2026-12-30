"""Leitura da tela do SAP: só recebe imagens (BGR) e devolve informação.

Nada aqui move o mouse, por isso tudo pode ser testado com quadros gravados.
Coordenadas medidas em 1920x1080, SAP maximizado, escala 100%.
"""
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

ASSETS = Path(__file__).parent / "assets"
LARGURA_DIGITO = 8
ALTURA_LINHA = 26
LINHAS_VISIVEIS = 14  # a 15a linha aparece cortada e é ignorada
SEMELHANCA_MINIMA = 0.86
NOTA_MINIMA_DIGITO = 0.75

# Canto superior esquerdo de cada modelo na tela em que foi recortado
ORIGEM = {
    "comando": (22, 92), "selecao": (8, 143), "lista": (10, 184),
    "menu_filtro": (196, 180), "filtro": (378, 180), "multi": (336, 152),
    "aba_excluir": (462, 228), "detalhe": (464, 208), "etapas": (11, 658),
    # ME21N — criação de pedido (âncoras de UI, sem dados sensíveis)
    "me21n": (265, 94), "matchcode": (973, 170), "iniciar_pesq": (1158, 756),
    "idfiscal": (726, 250), "tab_dados": (740, 179), "tab_org": (900, 179),
    "tab_classcont": (1050, 501), "tab_fatura": (788, 691), "tab_fornec": (656, 501),
    "lbl_org": (44, 228), "lbl_inic": (44, 228), "lbl_conta": (44, 605),
    "lbl_imposto": (458, 740), "criado": (44, 164),
}
_cache = {}


def _modelo(nome):
    if nome not in _cache:
        if nome.startswith("dig_"):
            _cache[nome] = np.load(ASSETS / f"{nome}.npy")
        else:
            dados = np.fromfile(ASSETS / f"{nome}.png", np.uint8)
            _cache[nome] = cv2.imdecode(dados, cv2.IMREAD_GRAYSCALE)
    return _cache[nome]


def cinza(img):
    return cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)


def localizar(img, nome):
    """Deslocamento (dx, dy) do modelo em relação à posição original, ou None."""
    g, m = cinza(img), _modelo(nome)
    ox, oy = ORIGEM[nome]
    h, w = m.shape
    # Primeiro perto do lugar de sempre; se não achar, na tela toda
    for x0, y0, x1, y1 in ((max(0, ox - 30), max(0, oy - 30), ox + w + 30, oy + h + 30),
                           (0, 0, g.shape[1], g.shape[0])):
        area = g[y0:y1, x0:x1]
        if area.shape[0] < h or area.shape[1] < w:
            continue
        _, nota, _, (x, y) = cv2.minMaxLoc(cv2.matchTemplate(area, m, cv2.TM_CCOEFF_NORMED))
        if nota >= SEMELHANCA_MINIMA:
            return x + x0 - ox, y + y0 - oy
    return None


def ler_digitos(img, x0, yc, fonte="dig_lista", maximo=10):
    """Lê dígitos a partir de x0, com o texto centrado em yc.

    Devolve "" se estiver vazio e None se houver algo ilegível.
    """
    modelos = _modelo(fonte)[:, 2:14, :]
    folga = 2
    y1, y2 = yc - 6 - folga, yc + 6 + folga
    x1, x2 = x0 - folga, x0 + LARGURA_DIGITO * maximo + folga
    if y1 < 0 or x1 < 0 or y2 > img.shape[0] or x2 > img.shape[1]:
        return None
    area = cinza(img[y1:y2, x1:x2]).astype(np.float32)
    area = np.median(area) - area
    m = modelos.reshape(10, -1)
    m = m - m.mean(1, keepdims=True)
    m /= np.linalg.norm(m, axis=1, keepdims=True)

    def ler(dx, dy, ate):
        texto, notas = "", []
        for i in range(ate):
            c = area[dy:dy + 12, dx + 8 * i:dx + 8 * i + 8].ravel()
            if c.max() < 60:
                break
            c = c - c.mean()
            n = m @ (c / (np.linalg.norm(c) + 1e-6))
            texto += str(int(n.argmax()))
            notas.append(float(n.max()))
        return texto, notas

    # Acha o melhor encaixe com os primeiros dígitos e só então lê tudo
    melhor, encaixe = -1.0, None
    for dy in range(2 * folga + 1):
        for dx in range(2 * folga + 1):
            _, notas = ler(dx, dy, min(3, maximo))
            if notas and np.mean(notas) > melhor:
                melhor, encaixe = np.mean(notas), (dx, dy)
    if encaixe is None:
        return ""
    texto, notas = ler(*encaixe, maximo)
    return texto if min(notas) >= NOTA_MINIMA_DIGITO else None


def tem_texto(img, x1, y1, x2, y2):
    a = cinza(img[y1:y2, x1:x2]).astype(np.int16)
    return int((np.median(a) - a > 90).sum()) >= 8


def cor_status(img, x1, yc):
    """Bolinha acesa no semáforo que começa em x1."""
    p = img[yc - 8:yc + 9, x1:x1 + 34].astype(np.int16)
    b, g, r = p[..., 0], p[..., 1], p[..., 2]
    cont = {
        "vermelho": int(((r > 140) & (g < 70) & (b < 90)).sum()),
        "amarelo": int(((r > 180) & (g > 90) & (g < 185) & (b < 110)).sum()),
        "verde": int(((g > 90) & (r < 90) & (b < 90) & (g - r > 35)).sum()),
    }
    cor = max(cont, key=cont.get)
    return cor if cont[cor] >= 10 else "apagado"


def dv_modulo11(chave43):
    s = sum(int(d) * (2 + i % 8) for i, d in enumerate(reversed(chave43)))
    r = 11 - s % 11
    return "0" if r > 9 else str(r)


def chave_valida(chave):
    return bool(chave) and len(chave) == 44 and dv_modulo11(chave[:43]) == chave[43]


@dataclass
class Linha:
    numero: str
    status: str
    x: int
    y: int


@dataclass
class Detalhe:
    numero: str
    chave: str
    chave_ok: bool
    linhas: int      # linhas que existem na tabela, preenchidas ou não
    pedido: str
    item: str
    tem_material: bool
    dx: int
    dy: int


def linhas_da_lista(img):
    """Linhas inteiras visíveis. None se a lista não está na frente."""
    d = localizar(img, "lista")
    if d is None:
        return None
    dx, dy = d
    saida = []
    for i in range(LINHAS_VISIVEIS):
        y = 260 + ALTURA_LINHA * i + dy
        n = ler_digitos(img, 46 + dx, y, maximo=9)
        if n == "":
            break
        saida.append(Linha(n, cor_status(img, 143 + dx, y), 70 + dx, y))
    return saida


def polegar_rolagem(img):
    """(topo, base) do polegar da barra vertical, ou None se não há barra."""
    d = localizar(img, "lista")
    if d is None:
        return None
    dx, dy = d
    col = cinza(img[270 + dy:606 + dy, 957 + dx:964 + dx]).mean(1)
    ys = np.where((col > 170) & (col < 215))[0]
    if len(ys) < 8:
        return None
    return int(ys[0]) + 270 + dy, int(ys[-1]) + 270 + dy


def ler_detalhe(img):
    d = localizar(img, "detalhe")
    if d is None:
        return None
    dx, dy = d
    chave = ler_digitos(img, 226 + dx, 318 + dy, "dig_detalhe", 44)
    # Toda linha existente tem o semáforo na coluna Status, mesmo com pedido vazio
    linhas = 0
    while linhas < 6:
        y = 492 + ALTURA_LINHA * linhas + dy
        if not tem_texto(img, 80 + dx, y - 7, 110 + dx, y + 8):
            break
        linhas += 1
    return Detalhe(
        numero=ler_digitos(img, 226 + dx, 264 + dy, "dig_detalhe", 9),
        chave=chave, chave_ok=chave_valida(chave), linhas=linhas,
        pedido=ler_digitos(img, 165 + dx, 492 + dy, maximo=10),
        item=_ler_item(img, dx, dy),
        tem_material=tem_texto(img, 322 + dx, 485 + dy, 480 + dx, 499 + dy),
        dx=dx, dy=dy)


def _ler_item(img, dx, dy):
    """Item é alinhado à direita, terminando em x=312."""
    a = cinza(img[486 + dy:498 + dy, 266 + dx:313 + dx]).astype(np.int16)
    cols = np.where((np.median(a) - a > 60).any(0))[0]
    if not len(cols):
        return ""
    n = max(1, round((46 - cols[0]) / 8))
    return ler_digitos(img, 312 + dx - 8 * n, 492 + dy, maximo=n)


def etapas_cores(img):
    """Cores das 5 etapas do painel "Etapas da CT-e" de baixo, ou None se o painel
    (com a lista atrás) não está na tela.

    Não lê o NÚMERO do painel: ele ficava em posição variável e derrubava a
    conferência. Quem acabou de ser lançado é o CT-e aberto; a confirmação é a cor
    das etapas (verde = lançado).
    """
    d = localizar(img, "etapas")
    if d is None or localizar(img, "lista") is None:
        return None
    dx, dy = d
    return [cor_status(img, 12 + dx, 719 + ALTURA_LINHA * i + dy) for i in range(5)]


def filtro_ja_definido(img, dx, dy):
    """Ícone vermelho de "diferente de" ao lado do campo Id."""
    p = img[254 + dy:272 + dy, 287 + dx:305 + dx].astype(np.int16)
    return int(((p[..., 2] > 140) & (p[..., 1] < 70)).sum()) >= 30


# ---------- ME21N: criação de pedido ----------
def centro(img, nome):
    """(cx, cy) do centro do modelo localizado na tela, ou None.

    Útil para clicar numa aba ou botão onde quer que o SAP o tenha colocado
    (as abas do pedido reorganizam conforme a tela)."""
    d = localizar(img, nome)
    if d is None:
        return None
    ox, oy = ORIGEM[nome]
    h, w = _modelo(nome).shape
    return ox + w // 2 + d[0], oy + h // 2 + d[1]


def numero_pedido_criado(img):
    """Lê o nº do pedido na barra de status depois de gravar.

    A mensagem é "Pedido quadro criado sob o nº NNNNNNNNNN" e o número tem 10
    dígitos começando em 45. Como o tamanho da mensagem varia, varremos a faixa
    da barra de status procurando esse número. Devolve o número ou None.
    """
    for yc in (992, 989, 995):
        for x0 in range(60, 1000, 4):
            n = ler_digitos(img, x0, yc, "dig_detalhe", 10)
            if n and len(n) == 10 and n.startswith("45"):
                return n
    return None
