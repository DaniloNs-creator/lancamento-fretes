"""Transportadoras: validação do que é digitado no painel e gravação local."""
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path

ARQUIVO = Path(__file__).parent.parent / "dados" / "transportadoras.json"


@dataclass
class Transportadora:
    nome: str = ""
    br: str = ""
    cnpj: str = ""
    pedido: str = ""
    item: str = "10"
    ativo: bool = True

    @property
    def rotulo(self):
        return self.nome or self.br or self.cnpj


def _limpo(v):
    return "" if v is None or v != v else str(v).strip()


def cnpj_valido(c):
    """Aceita o CNPJ numérico e o alfanumérico (em vigor desde 2026)."""
    if not re.fullmatch(r"[0-9A-Z]{12}\d{2}", c) or len(set(c)) == 1:
        return False
    for tam in (12, 13):
        s = sum((ord(d) - 48) * (2 + i % 8) for i, d in enumerate(reversed(c[:tam])))
        r = 11 - s % 11
        if int(c[tam]) != (0 if r > 9 else r):
            return False
    return True


def normalizar(d):
    br = re.sub(r"\s", "", _limpo(d.get("br"))).upper()
    if br.isdigit():
        br = "BR" + br
    return Transportadora(
        nome=_limpo(d.get("nome")), br=br,
        cnpj=re.sub(r"[.\-/\s]", "", _limpo(d.get("cnpj"))).upper(),
        pedido=re.sub(r"\s", "", _limpo(d.get("pedido"))),
        item=_limpo(d.get("item")) or "10",
        ativo=d.get("ativo") is not False)


def erros(t):
    e = []
    if not t.br and not t.cnpj:
        e.append("informe o BR ou o CNPJ")
    if t.br and not re.fullmatch(r"BR\d{4,8}", t.br):
        e.append(f"BR inválido ({t.br})")
    if t.cnpj and not cnpj_valido(t.cnpj):
        e.append(f"CNPJ inválido ({t.cnpj})")
    if not re.fullmatch(r"\d{10}", t.pedido):
        e.append("o pedido precisa ter 10 dígitos")
    if not re.fullmatch(r"\d{1,5}", t.item):
        e.append("item inválido")
    return e


def carregar(arquivo=ARQUIVO):
    if not arquivo.exists():
        return []
    return [normalizar(d) for d in json.loads(arquivo.read_text(encoding="utf-8"))]


def salvar(lista, arquivo=ARQUIVO):
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    arquivo.write_text(json.dumps([asdict(t) for t in lista], ensure_ascii=False, indent=2),
                       encoding="utf-8")
