"""Cria a pasta de um vídeo e, com o roteiro aprovado, monta nela o projeto do Remotion.

    preparar.py --tema "Docker" [--novo]   cria videos/docker/ e mostra o caminho
    preparar.py videos/docker              confere o roteiro.json e copia o template para projeto/
    preparar.py --demo                     monta videos/demonstracao/, com as cenas prontas

Rodar de novo é seguro: atualiza o que ninguém mexeu e deixa em paz o que foi alterado no vídeo.
"""
from __future__ import annotations

import re
import unicodedata
from pathlib import Path

from comum import (AMBIENTE, TEMPLATE, Erro, Video, abrir_video, argumentos, gravar, gravar_json, iniciar, ler_json,
                   ler_roteiro, mostrar, soma)

FORA = {"node_modules", "saida", "build", "out", ".remotion", "__pycache__"}
MANIFESTO = "template.json"  # em projeto/: o que veio do template e como era
# Nomes que o Windows não aceita em arquivo nem em pasta.
RESERVADOS = {"con", "prn", "aux", "nul", *(f"{p}{n}" for p in ("com", "lpt") for n in range(10))}


def nome_da_pasta(tema: str) -> str:
    """'Ação & Reação' -> 'acao-e-reacao'"""
    por_extenso = tema.replace("+", " mais ").replace("#", " sharp ").replace("&", " e ")
    sem_acento = unicodedata.normalize("NFKD", por_extenso).encode("ascii", "ignore").decode().lower()
    nome = re.sub(r"[^a-z0-9]+", "-", sem_acento).strip("-")[:60].strip("-")
    return f"aula-{nome}" if nome in RESERVADOS else nome or "aula"


def criar_pasta(tema: str, novo: bool) -> None:
    nome = nome_da_pasta(tema)
    pasta = primeira = Path.cwd() / "videos" / nome
    numero = 2
    while novo and pasta.exists():
        pasta = primeira.with_name(f"{nome}-{numero}")
        numero += 1
    if pasta.is_dir():
        print(f"A pasta já existe e não mudou: {Video(pasta)}")
        print("Para fazer outro vídeo com o mesmo tema, use --novo.")
        return
    pasta.mkdir(parents=True)
    print(f"Pasta criada: {Video(pasta)}")


def arquivos_do_template(demo: bool) -> dict[str, Path]:
    """O que vai para projeto/: caminho lá dentro -> arquivo de origem."""
    if not (TEMPLATE / "package.json").is_file():
        raise Erro(f'Falta o template em "{TEMPLATE}". Copie de novo a pasta da skill, inteira.', AMBIENTE)
    achados, da_demo = {}, {}
    for origem in sorted(TEMPLATE.rglob("*")):
        caminho = origem.relative_to(TEMPLATE)
        if FORA.intersection(caminho.parts) or not origem.is_file():
            continue
        if caminho.parts[:2] == ("src", "demo"):
            da_demo[Path("src", "cenas", *caminho.parts[2:]).as_posix()] = origem
        elif caminho.as_posix() != "src/narrado.json":  # quem escreve o do vídeo é o narrar.py
            achados[caminho.as_posix()] = origem
    if demo:
        da_demo.pop("src/cenas/roteiro.json", None)
        achados.update(da_demo)
    return achados


def montar_projeto(video: Video, demo: bool = False) -> None:
    anotado = {}
    if (video.projeto / MANIFESTO).is_file():
        anotado = ler_json(video.projeto / MANIFESTO, "Apague esse arquivo e rode de novo.")
    antes = anotado.get("arquivos", {})
    demo = demo or anotado.get("demo", False)

    depois, copiados, alterados = {}, 0, []
    for caminho, origem in arquivos_do_template(demo).items():
        destino = video.projeto / caminho
        novo = soma(origem)
        atual = soma(destino) if destino.is_file() else None
        if atual not in (None, novo, antes.get(caminho)):  # foi alterado neste vídeo
            if novo != antes.get(caminho):
                alterados.append(caminho)
        elif atual != novo:
            gravar(destino, origem.read_bytes())
            copiados += 1
        depois[caminho] = novo
    for caminho in antes.keys() - depois.keys():  # saiu do template
        sobra = video.projeto / caminho
        if sobra.is_file() and soma(sobra) == antes[caminho]:
            sobra.unlink()
    gravar_json(video.projeto / MANIFESTO, {"demo": demo, "arquivos": depois})

    print(f"Projeto pronto em {mostrar(video.projeto)}: {copiados} de {len(depois)} arquivos copiados do template.")
    if alterados:
        print("Aviso: o template mudou nestes arquivos, mas eles foram alterados no vídeo e ficaram como estavam:")
        for caminho in alterados:
            print(f"  - {caminho}")


def principal() -> int | None:
    leitor = argumentos("Cria a pasta de um vídeo e monta nela o projeto do Remotion.")
    leitor.add_argument("pasta", nargs="?", metavar="<pasta>", help="videos/<tema>, já com o roteiro.json")
    leitor.add_argument("--tema", help="cria videos/<tema>/ e mostra o caminho")
    leitor.add_argument("--novo", action="store_true", help="com --tema: se a pasta já existir, cria <tema>-2")
    leitor.add_argument("--demo", action="store_true", help="monta a demonstração em videos/demonstracao/")
    opcoes = leitor.parse_args()
    if sum(map(bool, (opcoes.pasta, opcoes.tema, opcoes.demo))) != 1:
        leitor.error('informe uma coisa só: --tema "<tema>", <pasta> ou --demo')
    if opcoes.novo and not opcoes.tema:
        leitor.error("--novo só vale junto com --tema")

    if opcoes.tema:
        return criar_pasta(opcoes.tema, opcoes.novo)
    if opcoes.demo:
        video = Video(Path.cwd() / "videos" / "demonstracao")
        roteiro = TEMPLATE / "src" / "demo" / "roteiro.json"
        if not roteiro.is_file():
            raise Erro(f'Falta a demonstração em "{roteiro.parent}". Copie de novo a pasta da skill, inteira.', AMBIENTE)
        gravar(video.roteiro, roteiro.read_bytes())
    else:
        video = abrir_video(opcoes.pasta)
    ler_roteiro(video, avisar=True)
    montar_projeto(video, opcoes.demo)
    print(f"Próximo passo: nuvem.py enviar {video}")
    return None


if __name__ == "__main__":
    iniciar(principal)
