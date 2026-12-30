"""Leva um vídeo para ser gerado na nuvem da Anthropic e traz o MP4 de volta.

No computador da pessoa:
    nuvem.py enviar videos/docker                      monta o pacote e abre a sessão
    nuvem.py pedir videos/docker "<o que mudar>"       manda uma mensagem para a mesma sessão
    nuvem.py trazer videos/docker --partes a b c       junta o que foi baixado da página e entrega o MP4
Na nuvem:
    nuvem.py devolver videos/docker                    prepara o que vai para a página de entrega
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
from pathlib import Path, PurePosixPath

from comum import (AMBIENTE, CONTINUA, DEFEITO, SKILL, Erro, Video, abrir_video, argumentos, cache, com_virgula, gravar,
                   gravar_json, iniciar, ler_json, ler_roteiro, mostrar, soma, trava)
from entregar import entregar
from preparar import MANIFESTO
from sessao import JA_ABERTA, abrir_sessao, achar_endereco, anotar, mandar_mensagem

MARCA = "PACOTE-AULA-VIDEO.txt"
TEXTO_DA_MARCA = ("Esta pasta é do aula-video. O nuvem.py apaga e refaz tudo o que há aqui a cada envio.\n"
                  "Não guarde nada nela.\n")
LIMITE_DO_PACOTE = 100_000_000  # o Claude Code não envia repositório maior
LIMITE_DO_ANEXO = 32 * 1024 * 1024  # a página de entrega não aceita arquivo maior

DA_SKILL = ("SKILL.md", "agentes", "referencias", "scripts", "template")
DO_VIDEO = ("roteiro.md", "roteiro.json", "CREDITOS.md", "projeto")
FORA = {"node_modules", "saida", "build", "out", "__pycache__"}
SOM_VIDEO_E_MODELO = {".wav", ".mp3", ".m4a", ".ogg", ".flac", ".mp4", ".mov", ".webm", ".onnx"}

# A pessoa autorizou a sessão da nuvem a criar e atualizar a página privada de entrega. Só isto, e nada mais.
PERMISSOES = {"permissions": {"allow": [
    "mcp__claude-artifacts__publish_files",
    "mcp__claude-artifacts__edit_version",
    "mcp__claude-artifacts__declare_capabilities",
    "mcp__claude-artifacts__upload_asset",
    "mcp__claude-artifacts__get_artifact",
    "mcp__claude-artifacts__list_assets",
]}}

ESPERADOS = re.compile(r"aula\.mp4|fontes\.json|relatorio\.json|folha-\d\d\.jpg")
FONTE = re.compile(r"src/(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*\.(?:tsx?|json|css)")


# ---------------------------------------------------------------------------
# Enviar
# ---------------------------------------------------------------------------

def arquivos_de(origem: Path):
    """Os arquivos que podem viajar. Nada oculto, nada pesado, e nenhum atalho para fora da pasta."""
    atalho = origem.is_symlink() or (hasattr(origem, "is_junction") and origem.is_junction())
    if atalho or origem.name.startswith("."):
        return
    if origem.is_dir():
        for item in sorted(origem.iterdir()):
            if item.name not in FORA:
                yield from arquivos_de(item)
    elif origem.is_file() and origem.suffix.lower() not in SOM_VIDEO_E_MODELO and not origem.match("voices-*.bin"):
        yield origem


def conteudo_do_pacote(video: Video) -> dict[str, Path | bytes]:
    """Tudo o que vai para a nuvem: caminho no pacote -> arquivo ou conteúdo. O que não está aqui não vai."""
    conteudo: dict[str, Path | bytes] = {}
    for base, dentro, nomes in ((SKILL, "aula-video", DA_SKILL), (video.pasta, f"videos/{video.nome}", DO_VIDEO)):
        for nome in nomes:
            for arquivo in arquivos_de(base / nome):
                conteudo[f"{dentro}/{arquivo.relative_to(base).as_posix()}"] = arquivo
    for agente in sorted((SKILL / "agentes").glob("*.md")):
        conteudo[f".claude/agents/{agente.name}"] = agente
    conteudo[".claude/settings.json"] = (json.dumps(PERMISSOES, indent=2) + "\n").encode()
    return conteudo


def montar_pacote(video: Video) -> Path:
    """Refaz o pacote na pasta de sempre: o Claude Code lembra, por pasta, que a pessoa já deixou enviar."""
    pacote = cache() / "nuvem"
    if pacote.is_dir() and any(pacote.iterdir()) and not (pacote / MARCA).is_file():
        raise Erro(f'A pasta "{pacote}" tem arquivos que não são deste script, então não mexi em nada. '
                   "Guarde em outro lugar o que for útil, apague a pasta e rode de novo.", DEFEITO)
    conteudo = conteudo_do_pacote(video)
    tamanhos = {caminho: len(dados) if isinstance(dados, bytes) else dados.stat().st_size
                for caminho, dados in conteudo.items()}
    total = sum(tamanhos.values())
    if total > LIMITE_DO_PACOTE:
        maiores = sorted(tamanhos, key=tamanhos.get, reverse=True)[:5]
        lista = "\n".join(f"  - {caminho}: {com_virgula(tamanhos[caminho] / 1e6)} MB" for caminho in maiores)
        raise Erro(f"O pacote ficou com {com_virgula(total / 1e6, 0)} MB, e o limite é 100. Os maiores:\n{lista}")

    pacote.mkdir(parents=True, exist_ok=True)
    gravar(pacote / MARCA, TEXTO_DA_MARCA)
    for item in pacote.iterdir():
        if item.name in (".git", MARCA):
            continue
        if item.is_dir() and not item.is_symlink():
            shutil.rmtree(item)
        else:
            item.unlink()
    for caminho, dados in conteudo.items():
        destino = pacote / caminho
        destino.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(dados, bytes):
            destino.write_bytes(dados)
        else:
            shutil.copyfile(dados, destino)
    registrar(pacote, set(conteudo), f"aula-video: {video.nome}")
    print(f"Pacote montado em {pacote}: {len(conteudo)} arquivos, {com_virgula(total / 1e6)} MB.")
    print("Ele leva a permissão para a sessão criar e atualizar a página privada de entrega, e nenhuma outra.")
    return pacote


def registrar(pacote: Path, caminhos: set[str], mensagem: str) -> None:
    """Um commit só, sem passado: o Claude Code envia o histórico inteiro, e os vídeos antigos não têm que ir."""
    git(pacote, "init", "-q")
    for campo, valor in (("core.autocrlf", "false"), ("core.longpaths", "true")):
        git(pacote, "config", campo, valor)
    git(pacote, "symbolic-ref", "HEAD", "refs/heads/main")
    git(pacote, "read-tree", "--empty")
    git(pacote, "add", "-f", "--", *sorted({caminho.split("/")[0] for caminho in caminhos}))
    commit = git(pacote, "commit-tree", git(pacote, "write-tree"), "-m", mensagem)
    git(pacote, "update-ref", "refs/heads/main", commit)
    foram = set(git(pacote, "ls-tree", "-r", "-z", "--name-only", "HEAD").split("\0")) - {""}
    if foram != caminhos:
        diferentes = ", ".join(sorted(foram ^ caminhos)[:5])
        raise Erro(f"O commit do pacote saiu diferente do esperado em: {diferentes}. Nada foi enviado.", DEFEITO)


def git(pacote: Path, *opcoes: str) -> str:
    """Roda o git sem as configurações da pessoa: nada de assinatura, hook ou nome dela no pacote."""
    limpo = {nome: valor for nome, valor in os.environ.items() if not nome.startswith("GIT_")}
    neutro = {"GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1"}
    for papel in ("AUTHOR", "COMMITTER"):
        neutro |= {f"GIT_{papel}_NAME": "aula-video", f"GIT_{papel}_EMAIL": "aula-video@localhost"}
    if not shutil.which("git"):
        raise Erro("Falta o git. Instale por https://git-scm.com e rode de novo.", AMBIENTE)
    feito = subprocess.run(["git", *opcoes], cwd=pacote, env={**limpo, **neutro}, capture_output=True,
                           encoding="utf-8", errors="replace")
    if feito.returncode:
        raise Erro(f"O git falhou em `git {' '.join(opcoes[:2])}`: {feito.stderr.strip()}", DEFEITO)
    return feito.stdout.strip()


def enviar(video: Video, pedido: str | None, sessao: str | None, so_montar: bool) -> None:
    anotacao = video.pasta / "nuvem.json"
    nome = f"aula-video-{video.nome}"
    if sessao:
        endereco = achar_endereco(sessao)
        if not endereco:
            raise Erro(f'"{sessao}" não parece uma sessão. O endereço é assim: https://claude.ai/code/session_...')
        anotar(anotacao, endereco, nome)
        print(f"Sessão anotada em {mostrar(anotacao)}: {endereco}")
        return
    ler_roteiro(video)
    with trava(cache() / "nuvem.trava", JA_ABERTA):
        pacote = montar_pacote(video)
    if so_montar:
        print("Nada foi enviado.")
        return
    endereco = abrir_sessao(pacote, pedido or (
        f"Gere o vídeo de videos/{video.nome}. Leia aula-video/referencias/nuvem.md e siga a parte Na nuvem, do "
        "começo ao fim. O roteiro já foi aprovado: não mude o texto."), nome, anotacao)
    print(f"Sessão aberta: {endereco}\nO endereço ficou em {mostrar(anotacao)}.")


def pedir(video: Video, texto: str) -> None:
    anotacao = video.pasta / "nuvem.json"
    dados = ler_json(anotacao, f"Este vídeo ainda não foi para a nuvem. Rode antes: nuvem.py enviar {video}")
    mandar_mensagem(dados["sessao"], texto, video.pasta)
    print(f"Mensagem enviada para {dados['endereco']}")


# ---------------------------------------------------------------------------
# Devolver: roda na nuvem
# ---------------------------------------------------------------------------

def devolver(video: Video) -> None:
    """Junta em saida/entrega/ o que volta para a pessoa. Ali também mora a página, que não é tocada."""
    if not video.mp4.is_file():
        raise Erro(f"Ainda não há aula.mp4. Rode antes: renderizar.py {video}")
    relatorio = video.conferencia / "relatorio.json"
    if not relatorio.is_file() or relatorio.stat().st_mtime < video.mp4.stat().st_mtime:
        raise Erro(f"O vídeo mudou depois da última conferência. Rode antes: conferir.py {video}")

    entrega = video.saida / "entrega"
    entrega.mkdir(parents=True, exist_ok=True)
    for antigo in entrega.iterdir():
        if ESPERADOS.fullmatch(antigo.name) or antigo.name == "entrega.json":
            antigo.unlink()
    folhas = sorted(video.conferencia.glob("folha-[0-9][0-9].jpg"))
    for arquivo in (video.mp4, relatorio, *folhas):
        shutil.copyfile(arquivo, entrega / arquivo.name)
    mudaram, nao_voltam = fontes_que_mudaram(video)
    gravar_json(entrega / "fontes.json", mudaram)

    prontos = sorted(arquivo for arquivo in entrega.iterdir() if ESPERADOS.fullmatch(arquivo.name))
    for arquivo in prontos:
        if arquivo.stat().st_size > LIMITE_DO_ANEXO:
            raise Erro(f"{arquivo.name} tem {com_virgula(arquivo.stat().st_size / 1e6)} MB, e a página aceita até 32 "
                       "MiB por arquivo. Baixe o `mp4MaximoMB` no desempenho.json e rode o renderizar.py.", DEFEITO)
    medidas = ler_json(relatorio)
    gravar_json(entrega / "entrega.json", {
        "video": video.nome,
        "duracao": medidas["duracao"],
        "defeitos": medidas["defeitos"],
        "arquivos": {a.name: {"bytes": a.stat().st_size, "sha256": soma(a)} for a in prontos},
    })
    print(f"Entrega pronta em {mostrar(entrega)}. Envie todos para a página, com o entrega.json junto:")
    for arquivo in (entrega / "entrega.json", *prontos):
        print(f"  {arquivo.name}  {arquivo.stat().st_size} bytes  {soma(arquivo)}")
    if nao_voltam:
        print(f"Aviso: estes arquivos do projeto mudaram, mas só src/ volta para a pessoa: {', '.join(nao_voltam)}")


def fontes_que_mudaram(video: Video) -> tuple[dict[str, str], list[str]]:
    """O que foi escrito em src/ (caminho -> texto) e o que mudou fora dali ou não é texto.

    O narrado.json fica de fora: ele aponta para os áudios, que só existem na nuvem.
    """
    manifesto = video.projeto / MANIFESTO
    originais = ler_json(manifesto)["arquivos"] if manifesto.is_file() else {}
    mudaram, nao_voltam = {}, []
    for arquivo in arquivos_de(video.projeto):
        caminho = arquivo.relative_to(video.projeto).as_posix()
        if caminho in (MANIFESTO, "package-lock.json", "src/narrado.json") or originais.get(caminho) == soma(arquivo):
            continue
        try:
            if not FONTE.fullmatch(caminho):
                raise ValueError
            mudaram[caminho] = arquivo.read_bytes().decode("utf-8")
        except ValueError:
            nao_voltam.append(caminho)
    return mudaram, nao_voltam


# ---------------------------------------------------------------------------
# Trazer: o que chega é tratado como dado de fora
# ---------------------------------------------------------------------------

def buscar_entrega(video: Video, partes: list[str]) -> dict[str, bytes]:
    """Os arquivos da entrega, já conferidos: nome -> conteúdo.

    A página é privada, e só o Claude da pessoa consegue baixar dela. Ele salva cada arquivo em pedaços e os passa
    aqui, na ordem. Os nomes dos pedaços não importam: quem diz o que é o quê são o tamanho e o SHA-256 que estão no
    entrega.json. Se o caminho de volta mudar, só esta função muda.
    """
    if not partes:
        anotacao = video.pasta / "nuvem.json"
        onde = f" A sessão é {ler_json(anotacao)['endereco']}." if anotacao.is_file() else ""
        raise Erro(f"O vídeo ainda não chegou.{onde} Quando ela terminar, baixe os arquivos da página de entrega e "
                   f"rode: nuvem.py trazer {video} --partes <parte1> <parte2> ...", CONTINUA)
    pedacos = []
    for parte in partes:
        if not Path(parte).is_file():
            raise Erro(f'Não achei a parte "{parte}". Baixe de novo e confira o caminho.')
        pedacos.append(Path(parte).read_bytes())

    lista = next((achada for achada in map(ler_lista, pedacos) if achada), None)
    if not lista:
        raise Erro("Falta o entrega.json entre as partes. É ele que diz o tamanho e o SHA-256 de cada arquivo: baixe-o "
                   "da página também.")
    achados = juntar(pedacos, lista)
    if "aula.mp4" not in achados:
        raise Erro("O aula.mp4 não chegou inteiro: nenhuma sequência de partes tem o tamanho e o SHA-256 que estão no "
                   "entrega.json. Nada foi gravado. Baixe as partes de novo e passe todas, na ordem.", DEFEITO)
    if faltam := sorted(lista.keys() - achados.keys()):
        print(f"Aviso: não vieram, ou vieram com defeito: {', '.join(faltam)}")
    return achados


def ler_lista(dados: bytes) -> dict[str, tuple[int, str]] | None:
    """Se for o entrega.json, o tamanho e o SHA-256 de cada arquivo esperado."""
    try:
        arquivos = json.loads(dados)["arquivos"] if len(dados) < 100_000 else {}
        return {nome: (int(item["bytes"]), str(item["sha256"])) for nome, item in arquivos.items()
                if ESPERADOS.fullmatch(nome)}
    except (ValueError, KeyError, TypeError, AttributeError):
        return None


def juntar(pedacos: list[bytes], lista: dict[str, tuple[int, str]]) -> dict[str, bytes]:
    achados: dict[str, bytes] = {}
    i = 0
    while i < len(pedacos):
        juntos = b""
        for j in range(i, len(pedacos)):
            juntos += pedacos[j]
            nome = next((nome for nome, (tamanho, sha) in lista.items() if nome not in achados
                         and tamanho == len(juntos) and sha == hashlib.sha256(juntos).hexdigest()), None)
            if nome:
                achados[nome] = juntos
                i = j
                break
        i += 1
    return achados


def trazer(video: Video, partes: list[str], arquivo: str | None) -> None:
    if arquivo:
        if not Path(arquivo).is_file():
            raise Erro(f'Não achei o arquivo "{arquivo}".')
        achados = {"aula.mp4": Path(arquivo).read_bytes()}
    else:
        achados = buscar_entrega(video, partes)
    if achados["aula.mp4"][4:8] != b"ftyp":
        raise Erro("O que chegou como aula.mp4 não é um MP4. Nada foi gravado.", DEFEITO)

    if "fontes.json" in achados:
        gravar_fontes(video, achados["fontes.json"])
    if "relatorio.json" in achados:
        gravar(video.conferencia / "relatorio.json", achados["relatorio.json"])
    folhas = sorted(nome for nome in achados if nome.startswith("folha-") and achados[nome][:2] == b"\xff\xd8")
    if folhas:
        for antiga in video.conferencia.glob("folha-[0-9][0-9].jpg"):
            antiga.unlink()
    for folha in folhas:
        gravar(video.conferencia / folha, achados[folha])
    gravar(video.mp4, achados["aula.mp4"])
    print(f"Vídeo gravado em {mostrar(video.mp4)}, "
          f"{'sem conferência, porque veio à mão' if arquivo else 'com tamanho e SHA-256 conferidos'}.")
    if folhas:
        print(f"Olhe as folhas antes de dizer que ficou pronto: {mostrar(video.conferencia)}/{folhas[0]}"
              f"{f' a {folhas[-1]}' if len(folhas) > 1 else ''}")
    entregar(video)


def gravar_fontes(video: Video, dados: bytes) -> None:
    """Grava as cenas que voltaram, só dentro de src/. O que a pessoa tinha mudado ali fica guardado ao lado."""
    try:
        fontes = json.loads(dados)
    except ValueError:
        fontes = None
    if not isinstance(fontes, dict):
        print("Aviso: o fontes.json não pôde ser lido, então as cenas não foram atualizadas.")
        return
    manifesto = video.projeto / MANIFESTO
    originais = ler_json(manifesto)["arquivos"] if manifesto.is_file() else {}
    raiz = (video.projeto / "src").resolve()
    gravados, guardados, recusados = 0, 0, []
    for caminho, texto in fontes.items():
        destino = video.projeto / PurePosixPath(caminho)
        # O formato já barra "..", barra invertida e caminho absoluto; o `resolve` barra atalho para fora.
        if not FONTE.fullmatch(caminho) or not isinstance(texto, str) or not destino.resolve().is_relative_to(raiz):
            recusados.append(caminho)
            continue
        novo = texto.encode("utf-8")
        if destino.is_file() and (atual := destino.read_bytes()) != novo:
            if soma(destino) != originais.get(caminho):
                gravar(video.saida / "antes-de-trazer" / caminho, atual)
                guardados += 1
        gravar(destino, novo)
        gravados += 1
    print(f"{gravados} arquivos de src/ atualizados.")
    if guardados:
        print(f"A versão anterior de {guardados} deles ficou em {mostrar(video.saida / 'antes-de-trazer')}")
    if recusados:
        print(f"Aviso: recusei o que não devia vir: {', '.join(map(ascii, recusados[:5]))}")


# ---------------------------------------------------------------------------
# Comando
# ---------------------------------------------------------------------------

def principal() -> None:
    leitor = argumentos("Leva um vídeo para ser gerado na nuvem e traz o MP4 de volta.")
    acoes = leitor.add_subparsers(dest="acao", required=True, metavar="<ação>")
    ajudas = {
        "enviar": "monta o pacote e abre a sessão na nuvem",
        "pedir": "manda uma mensagem para a mesma sessão",
        "trazer": "junta o que foi baixado da página e entrega o MP4",
        "devolver": "na nuvem: prepara o que vai para a página de entrega",
    }
    comandos = {acao: acoes.add_parser(acao, help=ajuda, description=ajuda.capitalize() + ".", allow_abbrev=False)
                for acao, ajuda in ajudas.items()}
    for comando in comandos.values():
        comando.add_argument("pasta", metavar="<pasta>", help="videos/<tema>")
    comandos["enviar"].add_argument("--sessao", metavar="<endereço>", help="só anota uma sessão aberta à mão")
    comandos["enviar"].add_argument("--pedido", metavar="<texto>", help="troca o que a sessão recebe como tarefa")
    comandos["enviar"].add_argument("--so-montar", action="store_true", help="monta o pacote e não envia nada")
    comandos["pedir"].add_argument("texto", metavar="<texto>", help="o que mudar no vídeo")
    comandos["trazer"].add_argument("--partes", nargs="+", default=[], metavar="<parte>",
                                    help="o que foi baixado da página, na ordem, com o entrega.json junto")
    comandos["trazer"].add_argument("--arquivo", metavar="<mp4>", help="o MP4 que a pessoa baixou à mão")
    opcoes = leitor.parse_args()

    video = abrir_video(opcoes.pasta, com_projeto=opcoes.acao != "pedir" and not getattr(opcoes, "sessao", None))
    if opcoes.acao == "enviar":
        enviar(video, opcoes.pedido, opcoes.sessao, opcoes.so_montar)
    elif opcoes.acao == "pedir":
        pedir(video, opcoes.texto)
    elif opcoes.acao == "trazer":
        trazer(video, opcoes.partes, opcoes.arquivo)
    else:
        devolver(video)


if __name__ == "__main__":
    iniciar(principal)
