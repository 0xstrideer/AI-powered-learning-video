"""Confere e instala o que gera a voz e o vídeo. Só é preciso onde o vídeo é gerado: quase sempre, na nuvem.

    ambiente.py [videos/docker]              só confere
    ambiente.py --instalar videos/docker     instala o que falta, tudo ao mesmo tempo

Sem a pasta, trata só do que serve para todos os vídeos. Não instala Node nem Python: se faltarem, diz.
"""
from __future__ import annotations

import http.client
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

from comum import (AMBIENTE, ARQUIVO_DE_VOZES, DEFEITO, MODELO_DE_VOZ, SCRIPTS, WINDOWS, Erro, Video, abrir_video,
                   achar_node, argumentos, cache, fim_do_registro, gravar, gravar_json, iniciar, ler_json, modelos,
                   python_do_venv, soma, trava, venv, venv_pronto)
from processos import Processo, encerrar

NODE = 22
ESPACO = 3_000_000_000  # bytes livres para instalar tudo

ORIGEM_DOS_MODELOS = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1"
MODELOS = {  # tamanho e SHA-256
    MODELO_DE_VOZ: (325505369, "beb0d1848dee9a49da392cc3df26958d46cfa35d321edf434f52949153f0df3a"),
    ARQUIVO_DE_VOZES: (28214398, "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d"),
}

# O mesmo navegador que o Remotion 4.0.552 baixaria, direto da origem: o endereço do Remotion é bloqueado na nuvem.
ORIGEM_DO_NAVEGADOR = "https://storage.googleapis.com/chrome-for-testing-public/159.0.8154.112"
CHROMES = {
    "linux": ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser"],
    "darwin": ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"],
    "win32": [f"{os.environ.get(pasta, '')}\\{programa}" for programa in
              ("Google\\Chrome\\Application\\chrome.exe", "Microsoft\\Edge\\Application\\msedge.exe")
              for pasta in ("ProgramFiles", "ProgramFiles(x86)", "LocalAppData")],
}


def chamar(comando: list, pasta: Path | None = None) -> bool:
    print("$", subprocess.list2cmdline(map(str, comando)))
    return subprocess.run([str(parte) for parte in comando], cwd=pasta).returncode == 0


def baixar(endereco: str, destino: Path, certo: str = "") -> None:
    """Baixa para um arquivo provisório ao lado e só no fim, com o SHA-256 conferido, dá o nome certo."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    provisorio = destino.with_name(destino.name + ".parcial")
    print(f"Baixando {endereco}")
    try:
        with urllib.request.urlopen(endereco, timeout=60) as resposta, open(provisorio, "wb") as arquivo:
            shutil.copyfileobj(resposta, arquivo, 1 << 20)
    except (OSError, http.client.HTTPException) as erro:
        # O Python do macOS vem sem os certificados; o curl do sistema tem os dele.
        print(f"O Python não conseguiu baixar ({erro}).")
        if not shutil.which("curl") or not chamar(["curl", "-fsSL", "--retry", "3", "-o", provisorio, endereco]):
            raise Erro(f"Não consegui baixar {endereco}. Confira a internet e rode de novo.", DEFEITO) from None
    if certo and soma(provisorio) != certo:
        provisorio.unlink()
        raise Erro(f"O arquivo {destino.name} chegou diferente do esperado e foi apagado. Rode de novo.", DEFEITO)
    os.replace(provisorio, destino)


# ---------------------------------------------------------------------------
# Voz, ffmpeg e Pillow
# ---------------------------------------------------------------------------

def instalar_programas_de_voz(_: Video | None) -> None:
    if not chamar([sys.executable, "-m", "venv", "--clear", venv()]):
        raise Erro("O Python não conseguiu criar um ambiente. No Ubuntu ou Debian, instale o pacote que falta: "
                   "sudo apt install python3-venv", AMBIENTE)
    pedidos = SCRIPTS / "requirements.txt"
    python = python_do_venv()
    if not chamar([python, "-m", "pip", "install", "--disable-pip-version-check", "--no-input", "-r", pedidos]):
        raise Erro("O pip não conseguiu instalar os programas de voz. Confira a internet e rode de novo.", DEFEITO)
    if not chamar([python, "-c", "import kokoro_onnx, PIL.Image, imageio_ffmpeg; imageio_ffmpeg.get_ffmpeg_exe()"]):
        raise Erro("Os programas de voz foram instalados, mas não abrem neste computador.", DEFEITO)
    gravar(venv() / "requirements.txt", pedidos.read_bytes())


# ---------------------------------------------------------------------------
# Modelo de voz
# ---------------------------------------------------------------------------

def modelos_prontos(_: Video | None) -> bool:
    return all((modelos() / nome).is_file() and (modelos() / nome).stat().st_size == tamanho
               for nome, (tamanho, _) in MODELOS.items())


def instalar_modelos(_: Video | None) -> None:
    for nome, (tamanho, certo) in MODELOS.items():
        destino = modelos() / nome
        if not destino.is_file() or destino.stat().st_size != tamanho:
            baixar(f"{ORIGEM_DOS_MODELOS}/{nome}", destino, certo)


# ---------------------------------------------------------------------------
# Navegador
# ---------------------------------------------------------------------------

def navegador_pronto(_: Video | None) -> bool:
    anotado = cache() / "ambiente.json"
    try:
        return Path(ler_json(anotado)["navegador"]).is_file()
    except (Erro, KeyError, TypeError):
        return False


def plataforma() -> str:
    arm = platform.machine().lower() in ("arm64", "aarch64")
    if WINDOWS:
        return "win64"
    if sys.platform == "darwin":
        return "mac-arm64" if arm else "mac-x64"
    return "linux-arm64" if arm else "linux64"


def navegador_da_origem() -> Path:
    nome = f"chrome-headless-shell-{plataforma()}"
    pasta = cache() / "navegador" / ORIGEM_DO_NAVEGADOR.rpartition("/")[2]
    programa = pasta / nome / f"chrome-headless-shell{'.exe' if WINDOWS else ''}"
    if not programa.is_file():
        pacote = pasta / f"{nome}.zip"
        baixar(f"{ORIGEM_DO_NAVEGADOR}/{plataforma()}/{nome}.zip", pacote)
        with zipfile.ZipFile(pacote) as aberto:
            for item in aberto.infolist():
                extraido = Path(aberto.extract(item, pasta))
                if not WINDOWS and item.external_attr >> 16 & 0o111:  # o zipfile esquece a permissão de execução
                    extraido.chmod(0o755)
        pacote.unlink()
    return programa


def navegador_do_remotion(video: Video) -> Path | None:
    remotion = video.projeto / "node_modules" / "@remotion" / "cli" / "remotion-cli.js"
    if not remotion.is_file() or not chamar([*achar_node(), remotion, "browser", "ensure"], video.projeto):
        return None
    achados = (video.projeto / "node_modules" / ".remotion").rglob("chrome-headless-shell*")
    return next((arquivo for arquivo in achados if arquivo.is_file() and arquivo.suffix in ("", ".exe")), None)


def candidatos(video: Video | None):
    """Os navegadores possíveis, do melhor para o pior. O Chrome completo desenha quase na metade da velocidade."""
    try:
        yield navegador_da_origem(), "headless-shell"
    except (Erro, OSError, zipfile.BadZipFile) as erro:
        print(erro)
    if video and (programa := navegador_do_remotion(video)):
        yield programa, "headless-shell"
    for nome in CHROMES.get(sys.platform, CHROMES["linux"]):
        if programa := shutil.which(nome):
            yield Path(programa), "chrome-for-testing"


def abre(programa: Path, modo: str) -> bool:
    if WINDOWS and modo != "headless-shell":
        return True  # o Chrome completo do Windows não responde a --version: abre uma janela
    try:
        return chamar([programa, "--version"])
    except OSError as erro:
        print(erro)
        return False


def motor_grafico() -> str:
    """`angle` usa a placa de vídeo. Sem ela, `swangle` desenha pelo processador."""
    sem_placa = sys.platform.startswith("linux") and not list(Path("/dev/dri").glob("renderD*"))
    return "swangle" if sem_placa else "angle"


def instalar_navegador(video: Video | None) -> None:
    for programa, modo in candidatos(video):
        if abre(programa, modo):
            gravar_json(cache() / "ambiente.json",
                        {"navegador": str(programa), "modo": modo, "gl": motor_grafico()})
            return
    raise Erro("Nenhum navegador abriu para desenhar o vídeo. Instale o Google Chrome ou, no Ubuntu, as bibliotecas "
               "que ele usa: sudo apt install libnss3 libgbm1 libasound2t64 libatk-bridge2.0-0", AMBIENTE)


# ---------------------------------------------------------------------------
# Pacotes do projeto
# ---------------------------------------------------------------------------

def versao_dos_pacotes(video: Video) -> str:
    arquivos = (video.projeto / nome for nome in ("package.json", "package-lock.json"))
    return "\n".join(soma(arquivo) for arquivo in arquivos if arquivo.is_file())


def pacotes_prontos(video: Video) -> bool:
    instalados = video.projeto / "node_modules"
    anotado = instalados / ".aula-video"
    if not (instalados / "@remotion" / "cli" / "remotion-cli.js").is_file():
        return False
    return not anotado.is_file() or anotado.read_text(encoding="utf-8") == versao_dos_pacotes(video)


def instalar_pacotes(video: Video) -> None:
    npm = shutil.which("npm")
    if not npm:
        raise Erro("Falta o npm, que vem com o Node. Instale o Node 22 por https://nodejs.org.", AMBIENTE)
    silencio = ["--no-audit", "--no-fund"]
    tem_lista = (video.projeto / "package-lock.json").is_file()
    if not (tem_lista and chamar([npm, "ci", *silencio], video.projeto)) \
            and not chamar([npm, "install", *silencio], video.projeto):
        raise Erro("O npm não conseguiu instalar os pacotes do projeto. Confira a internet e rode de novo.", DEFEITO)
    gravar(video.projeto / "node_modules" / ".aula-video", versao_dos_pacotes(video))


# ---------------------------------------------------------------------------
# Comando
# ---------------------------------------------------------------------------

ITENS = {
    "voz": ("Programas de voz, ffmpeg e Pillow", lambda _: venv_pronto(), instalar_programas_de_voz),
    "modelo": ("Modelo de voz", modelos_prontos, instalar_modelos),
    "navegador": ("Navegador", navegador_pronto, instalar_navegador),
    "pacotes": ("Pacotes do projeto", pacotes_prontos, instalar_pacotes),
}


def conferir_node() -> str:
    versao = subprocess.run([*achar_node(), "--version"], capture_output=True, text=True).stdout.strip()
    numero = re.match(r"v(\d+)", versao)
    if not numero or int(numero[1]) < NODE:
        raise Erro(f"O Node instalado é o {versao or 'desconhecido'}, e o projeto precisa do {NODE} ou mais novo. "
                   "Instale por https://nodejs.org e rode de novo.", AMBIENTE)
    return versao


def instalar(faltam: list[str], pasta: list[str]) -> list[str]:
    """Instala tudo ao mesmo tempo, cada item num processo. Devolve o que não deu certo."""
    comeco = time.monotonic()
    abertos = {}
    try:
        for item in faltam:
            abertos[item] = Processo([sys.executable, str(Path(__file__).resolve()), "--so", item, *pasta],
                                     cache() / "registros" / f"{item}.txt")
        falharam = []
        while abertos:
            time.sleep(0.1)
            for item, processo in list(abertos.items()):
                if (codigo := processo.codigo()) is None:
                    continue
                del abertos[item]
                nome = ITENS[item][0]
                if codigo:
                    falharam.append(item)
                    print(f"falhou  {nome}. O que apareceu:\n{fim_do_registro(processo.registro, 12)}")
                else:
                    print(f"pronto  {nome}, em {time.monotonic() - comeco:.0f} s")
        return falharam
    finally:
        encerrar(list(abertos.values()))


def principal() -> int:
    leitor = argumentos("Confere e instala o que gera a voz e o vídeo.")
    leitor.add_argument("pasta", nargs="?", metavar="<pasta>", help="videos/<tema>, para tratar também do projeto dele")
    leitor.add_argument("--instalar", action="store_true", help="instala o que falta")
    leitor.add_argument("--so", choices=ITENS, help="só este item, neste mesmo processo")
    opcoes = leitor.parse_args()
    video = abrir_video(opcoes.pasta, com_projeto=True) if opcoes.pasta else None
    if opcoes.so:
        ITENS[opcoes.so][2](video)
        return 0

    print(f"ok      Node {conferir_node()}")
    itens = [item for item in ITENS if video or item != "pacotes"]
    faltam = [item for item in itens if not ITENS[item][1](video)]
    for item in itens:
        print(f"{'falta ' if item in faltam else 'ok    '}  {ITENS[item][0]}")
    pasta = [str(video.pasta)] if video else []
    if faltam and not opcoes.instalar:
        print(f"Para instalar: ambiente.py --instalar {video or ''}".rstrip())
        return AMBIENTE
    if faltam:
        cache().mkdir(parents=True, exist_ok=True)
        if shutil.disk_usage(cache()).free < ESPACO:
            raise Erro(f"Falta espaço em disco: a instalação pede uns {ESPACO // 10**9} GB livres.", AMBIENTE)
        with trava(cache() / "ambiente.trava", "A instalação já está em andamento. Espere terminar e rode de novo."):
            print("Instalando...")
            if falharam := instalar(faltam, pasta):
                raise Erro(f"Não deu para instalar: {', '.join(ITENS[item][0] for item in falharam)}. Resolva o que "
                           "aparece acima e rode de novo; o que já ficou pronto não é refeito.", AMBIENTE)
    escolhido = json.loads((cache() / "ambiente.json").read_text(encoding="utf-8"))
    print(f"Tudo pronto. Navegador: {escolhido['navegador']} ({escolhido['gl']}).")
    return 0


if __name__ == "__main__":
    iniciar(principal)
