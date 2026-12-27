"""Atualiza o código do robô a partir do repositório público. Não toca em dados/."""
import io
import urllib.request
import zipfile
from pathlib import Path

RAIZ = Path(__file__).parent.parent
ZIP = "https://codeload.github.com/DaniloNs-creator/lancamento-fretes/zip/refs/heads/main"


def aplicar(conteudo, raiz=RAIZ):
    with zipfile.ZipFile(io.BytesIO(conteudo)) as z:
        arquivos = {}
        for nome in z.namelist():
            rel = nome.partition("/")[2]
            # .bat fica de fora: o Windows não aceita trocar o que está em execução
            if nome.endswith("/") or ".." in rel.split("/"):
                continue
            if rel in ("app.py", "requirements.txt") or rel.startswith("robo/"):
                arquivos[rel] = z.read(nome)
    if "app.py" not in arquivos or "robo/agente.py" not in arquivos:
        raise ValueError("pacote incompleto")
    for rel, dados in arquivos.items():
        destino = raiz / rel
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_bytes(dados)
    return len(arquivos)


if __name__ == "__main__":
    if not (RAIZ / ".git").exists():
        try:
            with urllib.request.urlopen(ZIP, timeout=30) as r:
                aplicar(r.read())
            print("Robô atualizado.")
        except Exception as e:
            print(f"Seguindo com a versão atual ({type(e).__name__}).")
