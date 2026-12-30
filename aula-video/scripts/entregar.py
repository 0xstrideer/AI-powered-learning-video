"""Copia o aula.mp4 para a pasta Downloads da pessoa, sem nunca escrever por cima de outro arquivo.

    entregar.py videos/docker     grava Downloads/aula-docker.mp4, ou aula-docker-2.mp4 se já houver outro
"""
from __future__ import annotations

import re
import shutil
import sys
from pathlib import Path

from comum import WINDOWS, Erro, Video, abrir_video, argumentos, iniciar, soma


def pasta_de_downloads() -> Path:
    """A pasta Downloads de verdade: a pessoa pode ter mudado de lugar, e no Linux o nome segue o idioma."""
    if WINDOWS:
        achada = _do_windows()
    else:
        achada = None if sys.platform == "darwin" else _do_linux()
    return achada or Path.home() / "Downloads"


def _do_windows() -> Path | None:
    import ctypes
    import uuid

    downloads = (ctypes.c_byte * 16).from_buffer_copy(uuid.UUID("374DE290-123F-4565-9164-39C4925E467B").bytes_le)
    caminho = ctypes.c_wchar_p()
    try:  # 0x4000: responde mesmo se a pasta ainda não existir
        erro = ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(downloads), 0x4000, None, ctypes.byref(caminho))
        return None if erro else Path(caminho.value)
    finally:
        ctypes.windll.ole32.CoTaskMemFree(ctypes.cast(caminho, ctypes.c_void_p))


def _do_linux() -> Path | None:
    try:
        texto = (Path.home() / ".config" / "user-dirs.dirs").read_text(encoding="utf-8")
    except OSError:
        return None
    achado = re.search(r'^XDG_DOWNLOAD_DIR="(.+)"', texto, re.MULTILINE)
    pasta = Path(achado[1].replace("$HOME", str(Path.home()))) if achado else None
    return None if pasta == Path.home() else pasta  # apontar para a pasta pessoal quer dizer "não tenho"


def entregar(video: Video) -> Path:
    if not video.mp4.is_file():
        raise Erro(f"Este vídeo ainda não tem aula.mp4. Gere com renderizar.py {video} ou traga da nuvem com "
                   f"nuvem.py trazer {video}")
    pasta = pasta_de_downloads()
    pasta.mkdir(parents=True, exist_ok=True)
    pronto, numero = soma(video.mp4), 1
    while True:
        destino = pasta / f"aula-{video.nome}{f'-{numero}' if numero > 1 else ''}.mp4"
        try:
            novo = open(destino, "xb")  # falha se já existir, mesmo que tenha aparecido agora
        except FileExistsError:
            if destino.is_file() and soma(destino) == pronto:
                print(f"Este vídeo já estava em Downloads: {destino}")
                return destino
            numero += 1
            continue
        try:
            with novo, open(video.mp4, "rb") as origem:
                shutil.copyfileobj(origem, novo, 1 << 20)
        except BaseException:
            destino.unlink(missing_ok=True)
            raise
        print(f"Vídeo copiado para Downloads: {destino}")
        return destino


def principal() -> None:
    leitor = argumentos("Copia o aula.mp4 para a pasta Downloads.")
    leitor.add_argument("pasta", metavar="<pasta>", help="videos/<tema>, com o aula.mp4 pronto")
    entregar(abrir_video(leitor.parse_args().pasta))


if __name__ == "__main__":
    iniciar(principal)
