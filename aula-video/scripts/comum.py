"""O que os scripts têm em comum: caminhos, mensagens, conferência do roteiro, regra do quadro e folhas.

Usa só a biblioteca padrão. O Pillow entra apenas na hora de montar uma folha de imagens.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import math
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unicodedata
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

# Códigos de saída, os mesmos em todos os scripts.
CERTO, DEFEITO, ENTRADA, CONTINUA, AMBIENTE = range(5)

WINDOWS = os.name == "nt"
SCRIPTS = Path(__file__).resolve().parent
SKILL = SCRIPTS.parent
TEMPLATE = SKILL / "template"

TIPOS = ("gancho", "mapa", "bloco", "erro", "detalhe", "recapitulacao")
VOZES = ("pf_dora", "pm_alex", "pm_santa")
LETRAS_DO_TEMA = 23
LETRAS_DO_TITULO = 28
MARGEM = 0.15  # quanto a duração pode fugir da escolhida


class Erro(Exception):
    """Problema que a pessoa consegue resolver. A mensagem diz o que falhou e o que fazer."""

    def __init__(self, mensagem: str, codigo: int = ENTRADA):
        super().__init__(mensagem)
        self.codigo = codigo


# ---------------------------------------------------------------------------
# Início, argumentos e mensagens
# ---------------------------------------------------------------------------

def preparar_saida() -> None:
    """Escreve em UTF-8, mesmo num console em cp1252, e mostra cada linha na hora."""
    for saida in (sys.stdout, sys.stderr):
        if hasattr(saida, "reconfigure"):
            saida.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)


def _parar(sinal, _):
    signal.signal(sinal, signal.SIG_IGN)  # um segundo pedido não interrompe a arrumação
    raise KeyboardInterrupt


def iniciar(principal) -> None:
    """Roda o script: saída em UTF-8, erro numa frase e código de saída certo."""
    preparar_saida()
    if sys.version_info < (3, 10):
        print("Erro: este script precisa do Python 3.10 ou mais novo.", file=sys.stderr)
        sys.exit(AMBIENTE)
    # Quem manda parar dá a chance de encerrar os programas abertos e guardar o que ficou pronto.
    for nome in ("SIGTERM", "SIGHUP", "SIGBREAK"):
        sinal = getattr(signal, nome, None)
        if sinal is not None and signal.getsignal(sinal) != signal.SIG_IGN:
            signal.signal(sinal, _parar)
    try:
        codigo = principal()
    except Erro as erro:
        print(erro if erro.codigo == CONTINUA else f"Erro: {erro}", file=sys.stderr)
        codigo = erro.codigo
    except OSError as erro:
        onde = f' em "{erro.filename}"' if erro.filename else ""
        print(f"Erro: o sistema recusou uma operação{onde}: {erro.strerror or erro}.", file=sys.stderr)
        codigo = DEFEITO
    except KeyboardInterrupt:
        print("Interrompido.", file=sys.stderr)
        codigo = DEFEITO
    sys.exit(codigo or CERTO)


_EM_PORTUGUES = {
    "usage: ": "uso: ",
    "positional arguments": "argumentos",
    "options": "opções",
    "show this help message and exit": "mostra esta ajuda e sai",
    "%(prog)s: error: %(message)s\n": "Erro: %(message)s\n",
    "argument %(argument_name)s: %(message)s": "%(argument_name)s: %(message)s",
    "the following arguments are required: %s": "faltou informar: %s",
    "unrecognized arguments: %s": "opção desconhecida: %s",
    "expected one argument": "faltou o valor",
    "expected at least one argument": "faltou pelo menos um valor",
    "invalid %(type)s value: %(value)r": "valor inválido: %(value)r",
    "invalid choice: %(value)r (choose from %(choices)s)": "%(value)r não existe; use %(choices)s",
    "not allowed with argument %s": "não combina com %s",
    "one of the arguments %s is required": "informe um destes: %s",
}


def argumentos(descricao: str) -> argparse.ArgumentParser:
    """Um `ArgumentParser` que fala português."""
    argparse._ = lambda texto: _EM_PORTUGUES.get(texto, texto)
    return argparse.ArgumentParser(description=descricao, allow_abbrev=False)


def mostrar(caminho: Path) -> str:
    """O caminho como a pessoa digitaria a partir da pasta onde ela está."""
    try:
        return Path(caminho).resolve().relative_to(Path.cwd().resolve()).as_posix()
    except ValueError:
        return str(caminho)


def com_virgula(numero: float, casas: int = 1) -> str:
    return f"{numero:.{casas}f}".replace(".", ",")


def relogio(segundos: float) -> str:
    """12.4 -> 0:12,4"""
    decimos = math.floor(segundos * 10 + 0.5)
    return f"{decimos // 600}:{decimos % 600 // 10:02d},{decimos % 10}"


# ---------------------------------------------------------------------------
# Caminhos
# ---------------------------------------------------------------------------

def cache() -> Path:
    """Onde ficam modelos de voz, navegador e o pacote da nuvem, fora do repositório."""
    return Path.home() / ".cache" / "aula-video"


MODELO_DE_VOZ, ARQUIVO_DE_VOZES = "kokoro-v1.0.onnx", "voices-v1.0.bin"


def modelos() -> Path:
    """O modelo de voz, da versão que informa o tempo de cada som."""
    return cache() / "modelos-v1.1"


@dataclass(frozen=True)
class Video:
    """Os caminhos de um vídeo, a partir de `videos/<tema>`."""

    pasta: Path

    nome = property(lambda self: self.pasta.name)
    roteiro = property(lambda self: self.pasta / "roteiro.json")
    projeto = property(lambda self: self.pasta / "projeto")
    narrado = property(lambda self: self.projeto / "src" / "narrado.json")
    desempenho = property(lambda self: self.projeto / "desempenho.json")
    publico = property(lambda self: self.projeto / "public")
    saida = property(lambda self: self.projeto / "saida")
    conferencia = property(lambda self: self.pasta / "conferencia")
    mp4 = property(lambda self: self.pasta / "aula.mp4")

    def __str__(self) -> str:
        """Pronto para copiar num comando."""
        caminho = mostrar(self.pasta)
        return f'"{caminho}"' if " " in caminho else caminho


def abrir_video(caminho: str, com_projeto: bool = False) -> Video:
    video = Video(Path(caminho).expanduser().resolve())
    if not video.pasta.is_dir():
        raise Erro(f'Não achei a pasta "{caminho}". Para criar uma: preparar.py --tema "<tema>".')
    if com_projeto and not (video.projeto / "package.json").is_file():
        raise Erro(f"O vídeo ainda não tem a pasta projeto/. Rode antes: preparar.py {video}")
    return video


# ---------------------------------------------------------------------------
# Arquivos
# ---------------------------------------------------------------------------

def ler_json(caminho: Path, conserto: str = "Corrija o arquivo e rode de novo."):
    """Lê um JSON e, se não der, diz a linha do problema e o que fazer."""
    caminho = Path(caminho)
    try:
        texto = caminho.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        raise Erro(f'Não achei o arquivo "{mostrar(caminho)}". {conserto}') from None
    except UnicodeDecodeError:
        raise Erro(f'"{mostrar(caminho)}" não está em UTF-8. Salve de novo com essa codificação.') from None
    try:
        return json.loads(texto)
    except json.JSONDecodeError as erro:
        raise Erro(
            f'"{mostrar(caminho)}" não é um JSON válido: o problema está na linha {erro.lineno}, '
            f"coluna {erro.colno}. {conserto}"
        ) from None


def gravar(caminho: Path, conteudo: str | bytes) -> None:
    """Grava de uma vez só: quem lê nunca encontra o arquivo pela metade."""
    caminho.parent.mkdir(parents=True, exist_ok=True)
    dados = conteudo.encode("utf-8") if isinstance(conteudo, str) else conteudo
    descritor, provisorio = tempfile.mkstemp(dir=caminho.parent, prefix=f".{caminho.name}.")
    try:
        with os.fdopen(descritor, "wb") as arquivo:
            arquivo.write(dados)
        if not WINDOWS:
            os.chmod(provisorio, 0o644)  # o mkstemp cria só para o dono
        trocar(Path(provisorio), caminho)
    finally:
        Path(provisorio).unlink(missing_ok=True)


def gravar_json(caminho: Path, dados) -> None:
    gravar(caminho, json.dumps(dados, ensure_ascii=False, indent=2) + "\n")


def trocar(origem: Path, destino: Path) -> None:
    """Põe `origem` no lugar de `destino`. No Windows, espera quem estiver com o arquivo aberto."""
    for tentativa in range(10):
        try:
            os.replace(origem, destino)
            return
        except PermissionError:
            if tentativa == 9:
                raise Erro(
                    f'Não consegui gravar "{mostrar(destino)}". Feche o programa que está com ele aberto '
                    "e rode de novo.",
                    DEFEITO,
                ) from None
            time.sleep(0.2)


def soma(caminho: Path) -> str:
    """SHA-256 de um arquivo."""
    conta = hashlib.sha256()
    with open(caminho, "rb") as arquivo:
        while pedaco := arquivo.read(1 << 20):
            conta.update(pedaco)
    return conta.hexdigest()


@contextlib.contextmanager
def trava(arquivo: Path, aviso: str):
    """Impede duas execuções ao mesmo tempo. O sistema solta a trava sozinho se o script morrer."""
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    with open(arquivo, "a+b") as aberto:
        try:
            if WINDOWS:
                import msvcrt

                aberto.seek(0)
                msvcrt.locking(aberto.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(aberto, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise Erro(aviso, CONTINUA) from None
        yield


# ---------------------------------------------------------------------------
# Tempo e palavras (as mesmas contas do src/tempo.ts)
# ---------------------------------------------------------------------------

def quadro(segundos: float, fps: float) -> int:
    """Instante em segundos -> quadro inteiro."""
    return math.floor(segundos * fps + 0.5)


def limpar(palavra: str) -> str:
    """A palavra sem aspas nem pontuação nas pontas, em minúsculas."""
    miolo = palavra.lstrip(" \t\"'“”‘’«»([").rstrip(" \t\"'“”‘’«»)].,;:!?…")
    return unicodedata.normalize("NFC", miolo).lower()


def achar_palavras(palavras: list[str], procurada: str | None) -> list[tuple[int, int]]:
    """Onde a palavra, ou as palavras seguidas, aparecem: (primeira, última) de cada vez."""
    alvo = [p for p in map(limpar, (procurada or "").split()) if p]
    ditas = [limpar(p) for p in palavras]
    if not alvo:
        return []
    return [(i, i + len(alvo) - 1) for i in range(len(ditas) - len(alvo) + 1) if ditas[i:i + len(alvo)] == alvo]


def nomear_partes(partes: list[dict]) -> list[str]:
    """O `tipo`; quando ele se repete na aula, `bloco-1`, `bloco-2`."""
    total, vistos, nomes = Counter(p["tipo"] for p in partes), Counter(), []
    for parte in partes:
        tipo = parte["tipo"]
        vistos[tipo] += 1
        nomes.append(tipo if total[tipo] == 1 else f"{tipo}-{vistos[tipo]}")
    return nomes


@dataclass(frozen=True)
class Momento:
    """Um quadro que vale a pena olhar."""

    quadro: int
    parte: str
    frase: int
    texto: str


def momentos(narrado: dict, fps: float) -> list[Momento]:
    """Dois quadros por frase: no meio da palavra em destaque e no fim da frase."""
    lista = []
    for parte in narrado["partes"]:
        for numero, frase in enumerate(parte["frases"], 1):
            palavras = frase["palavras"]
            fim = frase["inicio"] + frase["duracao"]
            meio = (frase["inicio"] + fim) / 2
            for primeira, ultima in achar_palavras([p["texto"] for p in palavras], frase["destaque"])[:1]:
                meio = (palavras[primeira]["inicio"] + palavras[ultima]["fim"]) / 2
            for numero_do_quadro in sorted({quadro(meio, fps), max(quadro(fim, fps) - 1, 0)}):
                lista.append(Momento(numero_do_quadro, parte["id"], numero, frase["texto"]))
    return lista


# ---------------------------------------------------------------------------
# Roteiro
# ---------------------------------------------------------------------------

def estilos_prontos() -> list[str]:
    return sorted(p.stem for p in (TEMPLATE / "src" / "temas").glob("*.ts*") if p.stem != "index")


def conferir_roteiro(dados) -> tuple[list[str], list[str]]:
    """Devolve todos os erros e todos os avisos do `roteiro.json`, cada um com o lugar."""
    erros: list[str] = []
    avisos: list[str] = []

    def campo(origem: dict, nome: str, tipos, esperado: str, onde: str = ""):
        lugar = f"{onde}: " if onde else ""
        if nome not in origem:
            erros.append(f"{lugar}falta o campo `{nome}`.")
            return None
        valor = origem[nome]
        # Em Python, True também é número.
        if not isinstance(valor, tipos) or isinstance(valor, bool):
            erros.append(f"{lugar}`{nome}` deveria ser {esperado}.")
            return None
        if isinstance(valor, (str, list)) and not (valor.strip() if isinstance(valor, str) else valor):
            erros.append(f"{lugar}`{nome}` está vazio.")
            return None
        return valor

    if not isinstance(dados, dict):
        return ["o arquivo deveria ter um objeto, entre chaves."], avisos

    tema = campo(dados, "tema", str, "um texto")
    if tema and len(tema) > LETRAS_DO_TEMA:
        avisos.append(f"`tema` tem {len(tema)} letras; no cabeçalho cabem {LETRAS_DO_TEMA}.")
    alvo = campo(dados, "duracao_alvo", int, "um número inteiro de segundos, como 60, 90 ou 120")
    if alvo is not None and alvo <= 0:
        erros.append("`duracao_alvo` deveria ser maior que zero.")
    elif alvo is not None and not 45 <= alvo <= 180:
        avisos.append(f"`duracao_alvo` é {alvo}; o formato foi pensado para 45 a 180 segundos.")
    estilo = campo(dados, "estilo", str, "um texto")
    if estilo and estilo not in estilos_prontos():
        erros.append(f'`estilo` "{estilo}" não existe. Prontos: {", ".join(estilos_prontos()) or "nenhum"}.')
    formato = campo(dados, "formato", str, 'o texto "9:16"')
    if formato and formato != "9:16":
        erros.append(f'`formato` "{formato}" ainda não existe. Use "9:16".')
    voz = campo(dados, "voz", str, "um texto")
    if voz and voz not in VOZES:
        avisos.append(f'`voz` "{voz}" não é uma das vozes em português: {", ".join(VOZES)}.')
    velocidade = campo(dados, "velocidade", (int, float), "um número, como 0.85")
    if velocidade is not None and not 0.5 <= velocidade <= 2:
        erros.append("`velocidade` deveria ficar entre 0.5 e 2.")

    for i, parte in enumerate(campo(dados, "partes", list, "uma lista") or [], 1):
        onde = f"parte {i}"
        if not isinstance(parte, dict):
            erros.append(f"{onde}: deveria ser um objeto, entre chaves.")
            continue
        tipo = campo(parte, "tipo", str, "um texto", onde)
        if tipo and tipo not in TIPOS:
            erros.append(f'{onde}: `tipo` "{tipo}" não existe. Use {", ".join(TIPOS)}.')
        titulo = campo(parte, "titulo", str, "um texto", onde)
        if titulo and len(titulo) > LETRAS_DO_TITULO:
            avisos.append(f"{onde}: `titulo` tem {len(titulo)} letras; cabem {LETRAS_DO_TITULO}.")
        campo(parte, "cena", str, "um texto", onde)
        for j, frase in enumerate(campo(parte, "frases", list, "uma lista", onde) or [], 1):
            _conferir_frase(frase, f"parte {i}, frase {j}", campo, erros, avisos)

    if not erros:
        from narrar import duracao_estimada  # aqui dentro, porque o narrar.py importa este arquivo

        duracao = duracao_estimada(dados)
        if abs(duracao - alvo) > alvo * MARGEM:
            avisos.append(
                f"a duração estimada é de {com_virgula(duracao)} s, fora dos 15% da escolhida ({alvo} s). "
                "Ajuste o texto antes de gerar a voz."
            )
    return erros, avisos


def _conferir_frase(frase, onde: str, campo, erros: list[str], avisos: list[str]) -> None:
    if not isinstance(frase, dict):
        erros.append(f"{onde}: deveria ser um objeto, entre chaves.")
        return
    texto = campo(frase, "texto", str, "um texto", onde)
    # A `fala` é opcional; o `destaque` pode ser null, mas alguém precisa ter decidido isso.
    if frase.get("fala") is not None:
        fala = campo(frase, "fala", str, "um texto ou null", onde)
        if texto and fala and len(fala.split()) != len(texto.split()):
            avisos.append(
                f"{onde}: `fala` tem {len(fala.split())} palavras e `texto`, {len(texto.split())}; "
                "a legenda pode se adiantar ou atrasar."
            )
    if "destaque" not in frase or frase["destaque"] is not None:
        destaque = campo(frase, "destaque", str, "uma palavra do texto ou null", onde)
        if texto and destaque:
            vezes = len(achar_palavras(texto.split(), destaque))
            if len(destaque.split()) > 2:
                erros.append(f'{onde}: `destaque` "{destaque}" tem mais de duas palavras.')
            elif vezes == 0:
                erros.append(f'{onde}: `destaque` "{destaque}" não aparece no texto.')
            elif vezes > 1:
                erros.append(f'{onde}: `destaque` "{destaque}" aparece {vezes} vezes no texto. Escolha outra palavra.')


def ler_roteiro(video: Video, avisar: bool = False) -> dict:
    """Lê e confere o `roteiro.json`. Com erro, para e lista tudo o que falta corrigir."""
    dados = ler_json(video.roteiro, "Ele é escrito depois que o roteiro é aprovado (veja referencias/roteiro.md).")
    erros, avisos = conferir_roteiro(dados)
    if erros:
        lista = "\n".join(f"  - {erro}" for erro in erros)
        quantos = "1 problema" if len(erros) == 1 else f"{len(erros)} problemas"
        raise Erro(f'"{mostrar(video.roteiro)}" tem {quantos}:\n{lista}\nCorrija e rode de novo.')
    if avisar:
        for aviso in avisos:
            print(f"Aviso: {aviso}")
    return dados


def mesmo_roteiro(roteiro: dict, narrado: dict) -> bool:
    """A narração foi feita com este roteiro?"""
    gerais = ("tema", "estilo", "formato", "voz", "velocidade", "duracao_alvo")
    da_parte, da_frase = ("tipo", "titulo", "cena"), ("texto", "fala", "destaque")

    def resumo(dados):
        return [dados.get(c) for c in gerais], [
            ([parte.get(c) for c in da_parte], [[frase.get(c) for c in da_frase] for frase in parte["frases"]])
            for parte in dados["partes"]
        ]

    try:
        return resumo(roteiro) == resumo(narrado)
    except (KeyError, TypeError, AttributeError):
        return False


def ler_narrado(video: Video, roteiro: dict) -> dict:
    conserto = f"Rode: narrar.py {video}"
    narrado = ler_json(video.narrado, conserto)
    if not mesmo_roteiro(roteiro, narrado):
        raise Erro(f"O roteiro.json mudou depois da narração, então os tempos não valem mais. {conserto}")
    return narrado


# ---------------------------------------------------------------------------
# Programas de fora
# ---------------------------------------------------------------------------

def venv() -> Path:
    return cache() / "venv"


def python_do_venv() -> Path:
    return venv() / ("Scripts/python.exe" if WINDOWS else "bin/python")


def venv_pronto() -> bool:
    """O ambiente.py anota o requirements.txt lá dentro, depois de instalar e testar tudo."""
    anotado = venv() / "requirements.txt"
    return anotado.is_file() and anotado.read_bytes() == (SCRIPTS / "requirements.txt").read_bytes()


def usar_venv() -> None:
    """Continua a execução no Python que tem a voz, o ffmpeg e o Pillow."""
    if os.environ.get("AULA_VIDEO_NO_VENV") or Path(sys.prefix).resolve() == venv().resolve():
        return
    if not venv_pronto():
        raise Erro("Falta o ambiente que gera a voz e o vídeo. Rode: ambiente.py --instalar <pasta>", AMBIENTE)
    os.environ["AULA_VIDEO_NO_VENV"] = "1"  # nunca trocar duas vezes
    comando = [str(python_do_venv()), *sys.argv]
    if not WINDOWS:
        os.execv(comando[0], comando)
    # No Windows, o exec solta o console antes da hora. O outro Python recebe o mesmo Ctrl+C e responde por ele.
    outro = subprocess.Popen(comando)
    while True:
        try:
            sys.exit(outro.wait())
        except KeyboardInterrupt:
            continue


def achar_node() -> list[str]:
    achado = shutil.which("node")
    if not achado:
        raise Erro("Falta o Node 22. Instale por https://nodejs.org e rode de novo.", AMBIENTE)
    return [achado]


def achar_ffmpeg() -> list[str]:
    """O que vem com o imageio-ffmpeg, que é completo; na falta dele, o do sistema."""
    try:
        import imageio_ffmpeg

        return [imageio_ffmpeg.get_ffmpeg_exe()]
    except (ImportError, RuntimeError):
        achado = shutil.which("ffmpeg")
    if not achado:
        raise Erro("Falta o ffmpeg. Rode: ambiente.py --instalar <pasta>", AMBIENTE)
    return [achado]


def fim_do_registro(caminho: Path, linhas: int = 25) -> str:
    """As últimas linhas do que um programa escreveu, sem cores nem linhas vazias."""
    try:
        texto = caminho.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    limpo = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", texto)
    return "\n".join([linha.rstrip() for linha in limpo.splitlines() if linha.strip()][-linhas:])


# ---------------------------------------------------------------------------
# Folhas de imagens
# ---------------------------------------------------------------------------

COLUNAS, LINHAS = 4, 2
LARGURA, ALTURA, LEGENDA, VAO = 360, 640, 76, 16


def _fonte(tamanho: int, projeto: Path | None):
    """Uma fonte com acentos. A que vem embutida no Pillow não tem."""
    from PIL import ImageFont

    do_projeto = []
    if projeto is not None:
        do_projeto = sorted((projeto / "node_modules" / "@fontsource").glob("*/files/*-latin-600-normal.woff*"))
    for candidata in [*do_projeto, "DejaVuSans.ttf", "LiberationSans-Regular.ttf", "arial.ttf", "Arial.ttf"]:
        try:
            return ImageFont.truetype(str(candidata), tamanho), str
        except OSError:
            continue

    def sem_acentos(texto: str) -> str:
        return unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()

    return ImageFont.load_default(tamanho), sem_acentos


def montar_folhas(itens: list[tuple[Path, str, str]], destino: Path, prefixo: str,
                  projeto: Path | None = None) -> list[Path]:
    """Junta as imagens em folhas, com título e texto embaixo de cada uma: `previa-01.jpg`, `previa-02.jpg`."""
    from PIL import Image, ImageDraw

    destino.mkdir(parents=True, exist_ok=True)
    for antiga in destino.glob(f"{prefixo}-[0-9][0-9].jpg"):
        antiga.unlink()
    fonte, escrever = _fonte(17, projeto)
    folhas = []
    por_folha = COLUNAS * LINHAS
    for inicio in range(0, len(itens), por_folha):
        grupo = itens[inicio:inicio + por_folha]
        colunas, linhas = min(COLUNAS, len(grupo)), math.ceil(len(grupo) / COLUNAS)
        folha = Image.new("RGB", (VAO + colunas * (LARGURA + VAO), VAO + linhas * (ALTURA + LEGENDA + VAO)), "#33363d")
        desenho = ImageDraw.Draw(folha)
        for i, (arquivo, titulo, texto) in enumerate(grupo):
            x = VAO + i % COLUNAS * (LARGURA + VAO)
            y = VAO + i // COLUNAS * (ALTURA + LEGENDA + VAO)
            with Image.open(arquivo) as imagem:
                miniatura = imagem.convert("RGB")
                miniatura.thumbnail((LARGURA, ALTURA))
            folha.paste(miniatura, (x, y))
            desenho.text((x, y + ALTURA + 6), escrever(titulo), font=fonte, fill="#ffb48f")
            for n, linha in enumerate(_quebrar(escrever(texto), fonte, LARGURA)[:2]):
                desenho.text((x, y + ALTURA + 28 + n * 21), linha, font=fonte, fill="#f6f4f1")
        caminho = destino / f"{prefixo}-{inicio // por_folha + 1:02d}.jpg"
        folha.save(caminho, quality=90)
        folhas.append(caminho)
    return folhas


def _quebrar(texto: str, fonte, largura: int) -> list[str]:
    linhas = [""]
    for palavra in texto.split():
        tentativa = f"{linhas[-1]} {palavra}".strip()
        if linhas[-1] and fonte.getlength(tentativa) > largura:
            linhas.append(palavra)
        else:
            linhas[-1] = tentativa
    return linhas
