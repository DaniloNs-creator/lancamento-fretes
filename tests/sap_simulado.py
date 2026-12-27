"""SAP de mentira: responde a cliques e teclas usando as telas gravadas."""
from pathlib import Path

import cv2
import numpy as np

from robo import visao

Q = Path(__file__).parent / "quadros"
_c = {}


def quadro(t):
    if t not in _c:
        _c[t] = cv2.imread(str(Q / f"k_{t}.png"))
    return _c[t].copy()


def chave(n, cnpj="11222333000181"):
    b = f"412612{cnpj}57001{int(n):09d}1{int(n):08d}"
    return b + visao.dv_modulo11(b)


def desenhar(img, texto, x0, yc, fonte="dig_lista"):
    m = visao._modelo(fonte)
    for i, d in enumerate(texto):
        p = img[yc - 8:yc + 8, x0 + 8 * i:x0 + 8 * i + 8].astype(np.float32)
        img[yc - 8:yc + 8, x0 + 8 * i:x0 + 8 * i + 8] = np.clip(p - m[int(d)][..., None], 0, 255)


def dentro(x, y, a, b, c, d):
    return a <= x <= c and b <= y <= d


class SapSimulado:
    """ctes: {numero: 'vermelho'|'verde'|'amarelo'}"""

    def __init__(self, ctes, preenchidos=(), duas_vazias=(), sem_material=(), etapa_falha=(),
                 sem_confirmar=(), pos_ordenacao=0, cnpj="11222333000181", desloc=(0, 0)):
        self.ctes = dict(ctes)
        self.duas_vazias = set(duas_vazias)
        self.preenchidos, self.sem_material = set(preenchidos), set(sem_material)
        self.etapa_falha, self.sem_confirmar = set(etapa_falha), set(sem_confirmar)
        self.pos_ordenacao, self.cnpj, self.desloc = pos_ordenacao, cnpj, desloc
        self.estado, self.foco, self.campos = "inicio", None, {}
        self.filtro = self.ativo = self.ordem = False
        self.topo, self.relogio, self.aguarda = 0, 0.0, 0
        self.ultimo, self.continuar, self.max_topo = "660000", [], 0
        self.coluna = None

    # ---- dados ----
    def visiveis(self):
        ns = [n for n, s in self.ctes.items() if not (self.ativo and s == "verde")]
        return sorted(ns, key=int, reverse=True) if self.ordem else ns

    def limite_topo(self):
        return max(0, len(self.visiveis()) - 14)

    # ---- desenho ----
    def _lista(self):
        img = quadro("084.0")
        verm, verde = quadro("084.0")[252:269, 143:177], quadro("050.5")[252:269, 143:177]
        am = quadro("090.5")[484:501, 79:113]
        ns = self.visiveis()[self.topo:self.topo + 14]
        for i in range(15):
            y = 260 + 26 * i
            img[y - 11:min(y + 13, 628), 43:140] = 236
            img[y - 11:min(y + 13, 628), 143:224] = 236
            if i < len(ns):
                desenhar(img, ns[i], 46, y)
                img[y + 6, 46:94] = 0
                img[y - 8:y + 9, 143:177] = {"vermelho": verm, "verde": verde, "amarelo": am}[self.ctes[ns[i]]]
        img[270:606, 955:966] = 252
        if self.limite_topo():
            y = 273 + int(309 * self.topo / self.limite_topo())
            img[y:y + 24, 955:966] = 190
        img[658:677, 118:240] = 244
        desenhar(img, self.ultimo, 120, 667)
        if self.ultimo in self.etapa_falha:
            img[815:832, 12:46] = verm
        return img

    def _detalhe(self):
        img = quadro("107.0")
        n = self.aberto
        img[255:274, 224:290] = 255
        img[309:328, 224:590] = 255
        desenhar(img, n, 226, 264, "dig_detalhe")
        desenhar(img, chave(n, self.cnpj), 226, 318, "dig_detalhe")
        for k in range(2 if n in self.preenchidos | self.duas_vazias else 1):
            y = 492 + 26 * k
            if k:
                img[y - 12:y + 13, 48:1012] = img[480:505, 48:1012]
            ped = self.campos.get("pedido", "") if n not in self.preenchidos else "4500000001"
            it = self.campos.get("item", "") if n not in self.preenchidos else "10"
            desenhar(img, ped, 165, y)
            desenhar(img, it, 312 - 8 * len(it), y)
            if self.material or n in self.preenchidos:
                desenhar(img, "72000275", 322, y)
        dx, dy = self.desloc
        if dx or dy:
            fundo, jan = self._lista(), img[196:728, 28:1051].copy()
            fundo[196 + dy:728 + dy, 28 + dx:1051 + dx] = jan
            img = fundo
        return img

    def capturar(self):
        if self.estado == "lancando":
            self.aguarda -= 1
            if self.aguarda <= 0 and self.aberto not in self.sem_confirmar:
                self.ultimo, self.estado, self.topo = self.aberto, "lista", 0
                self.ativo = self.ordem = False
                if self.aberto not in self.etapa_falha:
                    self.ctes[self.aberto] = "verde"
        if self.estado in ("detalhe", "lancando"):
            return self._detalhe()
        if self.estado == "lista":
            return self._lista()
        if self.estado == "filtro":
            return quadro("081.0" if self.filtro else "062.0")
        return quadro({"inicio": "000.0", "selecao": "010.0", "menu": "060.0",
                       "multi": "067.0", "aba": "073.5"}[self.estado])

    # ---- ações ----
    def clicar(self, x, y, vezes=1, intervalo=0):
        for _ in range(vezes):
            self._clique(x, y)

    def _clique(self, x, y):
        e = self.estado
        if e in ("inicio", "selecao", "lista") and dentro(x, y, 58, 92, 190, 114):
            self.foco = "comando"
        elif e == "selecao":
            for nome, a in {"ini": (282, 170, 368, 192), "fim": (482, 170, 568, 192),
                            "cnpj": (282, 224, 416, 246), "br": (282, 251, 368, 273)}.items():
                if dentro(x, y, *a):
                    self.foco = nome
        elif e == "lista":
            if dentro(x, y, 143, 224, 222, 246):
                self.coluna = "status"
            elif dentro(x, y, 42, 224, 140, 246):
                self.coluna = "numero"
            elif dentro(x, y, 145, 146, 164, 167):
                assert self.coluna == "status"
                self.estado = "filtro" if self.filtro else "menu"
            elif dentro(x, y, 67, 146, 89, 167):
                assert self.coluna == "numero"
                self.ordem, self.topo = True, min(self.pos_ordenacao, self.limite_topo())
            elif dentro(x, y, 953, 617, 966, 628):
                self.topo = min(self.topo + 1, self.limite_topo())
                self.max_topo = max(self.max_topo, self.topo)
            elif dentro(x, y, 46, 249, 94, 610):
                i = (y - 247) // 26
                self.aberto = self.visiveis()[self.topo + i]
                self.campos.pop("pedido", None), self.campos.pop("item", None)
                self.material, self.foco, self.estado = False, None, "detalhe"
            else:
                raise AssertionError(f"clique inesperado na lista: {x},{y}")
        elif e == "menu":
            assert dentro(x, y, 170, 175, 325, 200)
            self.estado = "filtro"
        elif e == "filtro":
            if dentro(x, y, 978, 179, 1000, 201):
                self.estado = "lista"
            elif dentro(x, y, 647, 250, 679, 276):
                self.estado = "multi"
            else:
                assert dentro(x, y, 818, 680, 842, 704)
                self.ativo, self.estado, self.topo = self.filtro, "lista", 0
        elif e in ("multi", "aba") and dentro(x, y, 786, 151, 808, 173):
            self.estado = "filtro"
        elif e == "multi":
            assert dentro(x, y, 465, 228, 622, 256)
            self.estado = "aba"
        elif e == "aba":
            if dentro(x, y, 86, 306, 121, 330):
                self.foco = "excluir"
            else:
                assert dentro(x, y, 467, 627, 488, 648) and self.campos["excluir"] == "@08@"
                self.filtro, self.estado = True, "filtro"
        elif e == "detalhe":
            x, y = x - self.desloc[0], y - self.desloc[1]
            if dentro(x, y, 161, 480, 260, 503):
                self.foco = "pedido"
            elif dentro(x, y, 1018, 207, 1040, 229):
                self.estado = "lista"
            else:
                assert dentro(x, y, 334, 417, 420, 440)
                assert self.material and self.aberto not in self.preenchidos | self.duas_vazias
                self.continuar.append((self.aberto, self.campos["pedido"], self.campos["item"]))
                self.estado, self.aguarda = "lancando", 3
        else:
            raise AssertionError(f"clique durante {e}")

    def escrever(self, texto):
        assert self.foco, "digitou sem campo em foco"
        self.campos[self.foco] = texto

    def teclar(self, *t):
        if t == ("enter",) and self.foco == "comando":
            assert self.campos["comando"] == "/nZHBRMM_CTE_MONITOR"
            self.estado, self.filtro, self.ativo, self.ordem = "selecao", False, False, False
        elif t == ("f8",):
            self.estado, self.topo = "lista", 0
        elif t == ("tab",):
            self.foco = "item"
        elif t == ("enter",) and self.foco == "item":
            self.material = self.aberto not in self.sem_material

    def copiar(self):
        return self.campos.get(self.foco)

    def arrastar(self, x, y1, y2):
        assert dentro(x, y1, 953, 270, 966, 606)
        self.topo = max(0, self.topo + round((y2 - y1) * max(1, self.limite_topo()) / 309))

    def afastar_mouse(self): pass
    def dormir(self, s): self.relogio += s
    def agora(self): return self.relogio
