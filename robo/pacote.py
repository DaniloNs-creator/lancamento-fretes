"""Monta o zip que cada pessoa baixa e abre no próprio computador."""
import io
import zipfile

ARQUIVOS = ["app.py", "iniciar.bat", "requirements.txt", "README.md", ".streamlit/config.toml"]


def gerar(raiz):
    """Só código: nunca inclui a pasta dados."""
    robo = [p for p in (raiz / "robo").rglob("*") if p.suffix in {".py", ".png", ".npy"}]
    memoria = io.BytesIO()
    with zipfile.ZipFile(memoria, "w", zipfile.ZIP_DEFLATED) as z:
        for p in [raiz / a for a in ARQUIVOS] + sorted(robo):
            z.write(p, f"LancamentoFretes/{p.relative_to(raiz).as_posix()}")
    return memoria.getvalue()
