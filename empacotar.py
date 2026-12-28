"""Monta o pacote do robô: Python oficial embutido + scripts, num .zip.

Não há programa compilado — só o python.exe oficial (assinado pela Python
Software Foundation) e arquivos de texto. É isso que evita o falso alarme de
vírus que os programas "tudo num .exe" costumam provocar.

  python empacotar.py        gera dist/RoboFretes.zip
"""
import shutil
import subprocess
import urllib.request
import zipfile
from pathlib import Path

RAIZ = Path(__file__).parent
VERSAO = "3.12.8"  # precisa ter uma versão embutida (embeddable) publicada
EMBED = f"https://www.python.org/ftp/python/{VERSAO}/python-{VERSAO}-embed-amd64.zip"
GETPIP = "https://bootstrap.pypa.io/get-pip.py"
INCLUIR = ["RoboFretes.py", "robo", "requirements-robo.txt"]
BAT = (
    "@echo off\r\n"
    "title Robo de Fretes\r\n"
    'cd /d "%~dp0"\r\n'
    "echo Abrindo o Robo de Fretes...\r\n"
    '"%~dp0runtime\\python.exe" "%~dp0RoboFretes.py"\r\n'
    "echo.\r\n"
    "echo O robo foi fechado. Pode fechar esta janela.\r\n"
    "pause >nul\r\n"
)


def baixar(url, destino):
    with urllib.request.urlopen(url, timeout=180) as r:
        destino.write_bytes(r.read())


def montar(saida=RAIZ / "dist"):
    saida.mkdir(parents=True, exist_ok=True)
    pasta = saida / "RoboFretes"
    if pasta.exists():
        shutil.rmtree(pasta)
    runtime = pasta / "runtime"
    runtime.mkdir(parents=True)

    emb = saida / "embed.zip"
    baixar(EMBED, emb)
    with zipfile.ZipFile(emb) as z:
        z.extractall(runtime)
    emb.unlink()

    # habilita site-packages (import site) e põe a pasta do pacote (..) no caminho,
    # para o Python embutido achar RoboFretes.py e a pasta robo
    pth = next(runtime.glob("python*._pth"))
    texto = pth.read_text().replace("#import site", "import site")
    pth.write_text(texto.rstrip() + "\n..\n")

    getpip = saida / "get-pip.py"
    baixar(GETPIP, getpip)
    py = str(runtime / "python.exe")
    subprocess.run([py, str(getpip), "--no-warn-script-location"], check=True)
    getpip.unlink()
    # setuptools é preciso para montar o pyautogui (que vem só como código-fonte)
    subprocess.run([py, "-m", "pip", "install", "--no-warn-script-location",
                    "setuptools", "wheel"], check=True)
    subprocess.run([py, "-m", "pip", "install", "--no-warn-script-location",
                    "-r", str(RAIZ / "requirements-robo.txt")], check=True)

    for nome in INCLUIR:
        orig, dest = RAIZ / nome, pasta / nome
        if orig.is_dir():
            shutil.copytree(orig, dest, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        else:
            shutil.copy2(orig, dest)
    (pasta / "Robo de Fretes.bat").write_text(BAT, encoding="ascii")

    # Confere, com o próprio Python embutido, que tudo importa e os modelos estão lá
    subprocess.run([py, str(pasta / "RoboFretes.py"), "--autoteste"], check=True, cwd=str(pasta))

    final = saida / "RoboFretes.zip"
    final.unlink(missing_ok=True)
    with zipfile.ZipFile(final, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(pasta.rglob("*")):
            z.write(f, f.relative_to(saida))
    print("OK", final, final.stat().st_size, "bytes")
    return final


if __name__ == "__main__":
    montar()
