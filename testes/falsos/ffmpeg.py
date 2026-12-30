"""Faz de conta que é o ffmpeg. A variável FFMPEG_FALSO, em JSON, muda o que ele responde:
    {"tamanho": 20000000}   tamanho do MP4 de qualidade fixa (as duas passadas sempre dão 1000 bytes)
    {"quebrar": true}       sai com erro
    {"travar": true}        fica parado
    {"ficha": "..."}        o que `ffmpeg -i arquivo` escreve
    {"medidas": "..."}      o que os filtros de conferência escrevem
    {"cor": [80, 80, 80]}   cor dos quadros tirados do MP4
"""
import json
import os
import re
import sys
import time
from pathlib import Path


def main() -> None:
    argumentos = sys.argv[1:]
    modo = json.loads(os.environ.get("FFMPEG_FALSO", "{}"))
    if modo.get("travar"):
        time.sleep(600)
    if modo.get("quebrar"):
        sys.exit("Conversion failed!")

    if "image2pipe" in argumentos:
        # Cada JPEG traz o número do quadro num comentário.
        quadros = [int(n) for n in re.findall(rb"quadro (\d+);", sys.stdin.buffer.read())]
        with open("chamadas.jsonl", "a", encoding="utf-8") as chamadas:
            chamadas.write(json.dumps({"quadros": quadros, "argumentos": argumentos}) + "\n")
        if argumentos[-1] != "-":
            tamanho = 1000 if "-pass" in argumentos else modo.get("tamanho", 1000)
            Path(argumentos[-1]).write_bytes(b"\0" * tamanho)
        return

    filtro = argumentos[argumentos.index("-vf") + 1] if "-vf" in argumentos else ""
    if "select=" in filtro:
        from PIL import Image

        for i, _ in enumerate(re.findall(r"eq\(n,\d+\)", filtro), 1):
            Image.new("RGB", (8, 8), tuple(modo.get("cor", (60, 60, 60)))).save(f"{i:05d}.png")
    elif filtro:
        sys.stderr.buffer.write(modo.get("medidas", "").encode())
    else:
        sys.stderr.buffer.write(modo.get("ficha", "").encode())
        sys.exit(1)  # sem arquivo de saída, o de verdade também sai com 1


main()
