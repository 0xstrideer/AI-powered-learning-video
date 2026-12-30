"""Faz de conta que é o remotion-cli.js: entende `bundle` e `render`, e grava um JPEG mínimo por quadro.

Anota cada chamada em `chamadas.jsonl`, na pasta do projeto. O arquivo `modo.json`, na mesma pasta, pede defeitos:
    {"cortar": [5]}      grava o quadro 5 pela metade, só na primeira vez
    {"pular": [7]}       não grava o quadro 7, só na primeira vez
    {"quebrar": [9]}     sai com erro ao chegar no quadro 9, sempre
    {"travar": [3]}      depois do quadro 3, abre um "navegador" solto e fica parado
    {"dizer": "texto"}   escreve isso na saída, como um aviso da cena
"""
import base64
import json
import subprocess
import sys
import time
from pathlib import Path

JPEG = base64.b64decode(
    "/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDABsSFBcUERsXFhceHBsgKEIrKCUlKFE6PTBCYFVlZF9VXVtqeJmBanGQc1tdhbWGkJ6j"
    "q62rZ4C8ybqmx5moq6T/wAALCAAIAAgBAREA/8QAFAABAAAAAAAAAAAAAAAAAAAABf/EABQQAQAAAAAAAAAAAAAAAAAAAAD/2gAI"
    "AQEAAD8ALf/Z")

# Um processo que não cai com o pai e avisa, num arquivo, que continua vivo.
NAVEGADOR = """
import sys, time
while True:
    with open(sys.argv[1], "a") as arquivo:
        arquivo.write(".")
    time.sleep(0.05)
"""


def jpeg(quadro: int) -> bytes:
    """Um JPEG de verdade, com o número do quadro num comentário."""
    nota = f"quadro {quadro};".encode()
    return JPEG[:2] + b"\xff\xfe" + (len(nota) + 2).to_bytes(2, "big") + nota + JPEG[2:]


def primeira_vez(marca: str) -> bool:
    try:
        Path(marca).touch(exist_ok=False)
        return True
    except FileExistsError:
        return False


def main() -> None:
    comando, *resto = sys.argv[1:]
    opcoes = dict(item[2:].partition("=")[::2] for item in resto if item.startswith("--"))
    modo = json.loads(Path("modo.json").read_text(encoding="utf-8")) if Path("modo.json").exists() else {}
    with open("chamadas.jsonl", "a", encoding="utf-8") as chamadas:
        chamadas.write(json.dumps(sys.argv[1:]) + "\n")
    if "dizer" in modo:
        sys.stdout.buffer.write(f"[Tab 0, Palco@src/tres-d/Palco.tsx:10:5] {modo['dizer']}\n".encode())
        sys.stdout.flush()

    if comando == "bundle":
        saida = Path(opcoes["out-dir"])
        if saida.exists() and any(saida.iterdir()) and not (saida / "index.html").exists():
            sys.exit("O Remotion recusa uma pasta com outras coisas")
        saida.mkdir(parents=True, exist_ok=True)
        (saida / "index.html").write_text("pacote", encoding="utf-8")
        return

    destino = Path(resto[2])
    if not (Path(resto[0]) / "index.html").exists() or "." in destino.name:
        sys.exit("Pacote ou destino errado")
    destino.mkdir(parents=True, exist_ok=True)
    faixas = [tuple(map(int, faixa.split("-"))) for faixa in opcoes["frames"].split(",")]
    zeros = len(str(faixas[-1][1]))
    for de, ate in faixas:
        for quadro in range(de, ate + 1):
            if quadro in modo.get("quebrar", []):
                sys.exit(f"Error: a cena quebrou no quadro {quadro}")
            if quadro in modo.get("pular", []) and primeira_vez(f"pulou-{quadro}"):
                continue
            dados = jpeg(quadro)
            if quadro in modo.get("cortar", []) and primeira_vez(f"cortou-{quadro}"):
                dados = dados[:-20]
            (destino / f"element-{quadro:0{zeros}d}.jpeg").write_bytes(dados)
            if quadro in modo.get("travar", []):
                solto = {"creationflags": 0x00000200} if sys.platform == "win32" else {"start_new_session": True}
                subprocess.Popen([sys.executable, "-c", NAVEGADOR, "vivo.txt"], **solto)
                time.sleep(600)


main()
