"""Abre sessões do Claude Code na nuvem e manda mensagens para elas. Só este arquivo sabe como isso é feito.

O Claude Code só cria a sessão num terminal de verdade e, na primeira vez, pergunta se a pessoa confia na pasta e
se pode enviá-la à Anthropic. Quem responde é a pessoa; nada aqui responde por ela. No Windows, abre-se uma janela
para isso. No Linux e no macOS, se aparecer uma pergunta, tudo para e a pessoa recebe o comando para rodar.
"""
from __future__ import annotations

import datetime
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

from comum import (AMBIENTE, CONTINUA, DEFEITO, WINDOWS, Erro, cache, gravar_json, ler_json, mostrar, preparar_saida,
                   trava)

ESPERA = 540  # segundos para a pessoa responder: cabe no limite de 10 minutos de um comando
SILENCIO = 90  # sem escrever nada por tanto tempo, o Claude Code só pode estar esperando resposta
PERGUNTAS = ("trustthisfolder?", "uploadthisrepositorytoanthropic?", "entertoconfirm")
JA_ABERTA = "Já há uma janela do Claude Code aberta, esperando a resposta da pessoa. Responda nela."


def achar_claude() -> list[str]:
    """O Claude Code: o que chamou este script, o do sistema ou o que vem na extensão do VS Code."""
    programa = "claude.exe" if WINDOWS else "claude"
    for achado in (os.environ.get("CLAUDE_CODE_EXECPATH"), shutil.which("claude")):
        if achado and Path(achado).suffix.lower() in (".cmd", ".bat", ".ps1"):
            # Atalho do npm: passaria o texto pelo cmd.exe, que estraga aspas e %. Vai direto ao programa.
            pacote = Path(achado).parent / "node_modules" / "@anthropic-ai" / "claude-code"
            node = shutil.which("node")
            if (pacote / "bin" / programa).is_file():
                return [str(pacote / "bin" / programa)]
            if (pacote / "cli.js").is_file() and node:
                return [node, str(pacote / "cli.js")]
        elif achado and Path(achado).is_file():
            return [achado]
    da_extensao = Path.home().glob(f".vscode*/extensions/anthropic.claude-code-*/resources/native-binary/{programa}")
    if versoes := sorted(da_extensao, key=lambda p: [int(n) for n in re.findall(r"\d+", p.parents[2].name)]):
        return [str(versoes[-1])]
    raise Erro("Não achei o Claude Code neste computador. Instale por https://code.claude.com e rode de novo.",
               AMBIENTE)


def abrir_sessao(pacote: Path, pedido: str, nome: str, anotacao: Path) -> str:
    """Cria a sessão com o conteúdo de `pacote`, grava o endereço em `anotacao` e o devolve."""
    comando = [*achar_claude(), "-n", nome, "--cloud", pedido]
    if WINDOWS:
        tela = _numa_janela(comando, pacote, nome, anotacao)
    else:
        tela = _num_terminal(comando, pacote)
    if endereco := achar_endereco(tela):
        if not WINDOWS:
            anotar(anotacao, endereco, nome)
        return endereco
    if "nothingwasuploaded" in _junto(tela):
        raise Erro("A resposta foi não: nada foi enviado e nenhuma sessão foi criada. Só tente de novo se a pessoa "
                   "pedir.", DEFEITO)
    fim = "\n".join([linha.rstrip() for linha in tela.splitlines() if linha.strip()][-15:])
    raise Erro(f"O Claude Code não criou a sessão. O que ele disse:\n{fim or '(nada)'}", DEFEITO)


def achar_endereco(texto: str) -> str | None:
    """O endereço de uma sessão dentro de um texto. Aceita também só o identificador."""
    achado = re.search(r"\b(?:session|cse)_[A-Za-z0-9]{8,}", texto)
    return f"https://claude.ai/code/{achado[0]}" if achado else None


def anotar(anotacao: Path, endereco: str, nome: str) -> None:
    """Guarda a sessão no nuvem.json do vídeo, sem perder o endereço das anteriores."""
    antigas = []
    if anotacao.is_file():
        antes = ler_json(anotacao)
        antigas = [e for e in [antes.get("endereco"), *antes.get("anteriores", [])] if e and e != endereco]
    gravar_json(anotacao, {
        "endereco": endereco,
        "sessao": endereco.rpartition("/")[2],
        "nome": nome,
        "aberta_em": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "anteriores": antigas,
    })


def mandar_mensagem(sessao: str, texto: str, pasta: Path) -> None:
    """Põe uma mensagem na fila de uma sessão que já existe. Não espera a resposta."""
    if texto.startswith("-"):  # uma lista de mudanças não pode parecer uma opção
        texto = f"Mudanças:\n{texto}"
    feito = subprocess.run([*achar_claude(), "-p", texto, "--cloud", sessao, "--output-format", "json"], cwd=pasta,
                           stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8", errors="replace")
    try:
        resposta = json.loads(feito.stdout)
    except ValueError:
        resposta = {}
    if feito.returncode or not isinstance(resposta, dict) or not resposta.get("ok"):
        motivo = isinstance(resposta, dict) and resposta.get("error") or (feito.stderr or feito.stdout).strip()
        raise Erro(f"A mensagem não chegou à sessão. O Claude Code disse: {motivo or '(nada)'}", DEFEITO)


def _junto(texto: str) -> str:
    """Sem espaços nem quebras: o terminal desenha o texto aos pedaços."""
    return re.sub(r"\s+", "", texto).lower()


# ---------------------------------------------------------------------------
# Linux e macOS
# ---------------------------------------------------------------------------

def limpar_tela(texto: str) -> str:
    """Tira do que saiu do terminal os códigos de cor, de posição e de título."""
    texto = re.sub(r"\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)", "", texto)
    texto = re.sub(r"\x1b\[\d*C", " ", texto)  # "ande para a direita" faz o papel do espaço
    texto = re.sub(r"\x1b(?:\[[0-?]*[ -/]*[@-~]|[ -/]*[0-~])", "", texto)
    return texto.replace("\r", "")


def _num_terminal(comando: list[str], pacote: Path) -> str:
    import fcntl
    import pty
    import select
    import struct
    import termios

    processo, terminal = pty.fork()
    if processo == 0:  # daqui até o exec, já é o outro programa
        try:
            fcntl.ioctl(0, termios.TIOCSWINSZ, struct.pack("HHHH", 50, 200, 0, 0))
            os.environ.setdefault("TERM", "xterm-256color")
            os.chdir(pacote)
            os.execv(comando[0], comando)
        finally:
            os._exit(127)

    bruto, comeco = b"", time.monotonic()
    ouvido = comeco
    try:
        while True:
            if select.select([terminal], [], [], 0.5)[0]:
                try:
                    pedaco = os.read(terminal, 65536)
                except OSError:  # no Linux, é assim que se sabe que o programa terminou
                    pedaco = b""
                if not pedaco:
                    return limpar_tela(bruto.decode("utf-8", "replace"))
                bruto, ouvido = bruto + pedaco, time.monotonic()
            agora = time.monotonic()
            junto = _junto(limpar_tela(bruto.decode("utf-8", "replace")))
            perguntou = any(pergunta in junto for pergunta in PERGUNTAS)
            if perguntou or agora - ouvido > SILENCIO or agora - comeco > ESPERA:
                raise Erro(
                    "O Claude Code está esperando uma resposta, e quem responde é a pessoa. Ela precisa rodar isto uma "
                    f"vez no terminal dela:\n  cd {shlex.quote(str(pacote))} && {shlex.join(comando)}\n"
                    "Se a sessão for criada ali, anote o endereço dela com: nuvem.py enviar <pasta> --sessao <endereço>",
                    DEFEITO)
    finally:
        _fechar(processo)
        os.close(terminal)


def _fechar(processo: int) -> None:
    """Espera o programa do terminal sair e, se ele não sair, encerra o grupo dele, que é só dele."""
    for sinal in (None, signal.SIGTERM, signal.SIGKILL):
        if sinal:
            os.killpg(processo, sinal)
        for _ in range(20):
            if os.waitpid(processo, os.WNOHANG)[0]:
                return
            time.sleep(0.1)


# ---------------------------------------------------------------------------
# Windows
# ---------------------------------------------------------------------------

def _numa_janela(comando: list[str], pacote: Path, nome: str, anotacao: Path, visivel: bool = True) -> str:
    """Abre uma janela de terminal, espera a pessoa responder nela e devolve o que ficou escrito na tela.

    A janela cuida de si: se este script parar de esperar, ela continua e anota a sessão do mesmo jeito.
    """
    dados, resposta = cache() / "registros" / "janela.json", cache() / "registros" / "tela.json"
    with trava(cache() / "nuvem.trava", JA_ABERTA):
        resposta.unlink(missing_ok=True)
        gravar_json(dados, {"comando": comando, "pacote": str(pacote), "nome": nome, "anotacao": str(anotacao),
                            "resposta": str(resposta), "visivel": visivel})
    janela = _nova_janela(dados, pacote, visivel)
    print("Abri uma janela do Claude Code. Se ela fizer perguntas, quem responde é a pessoa.")
    limite = time.monotonic() + ESPERA
    while not resposta.is_file():
        if janela.poll() is not None and not resposta.is_file():
            raise Erro("A janela foi fechada antes de o Claude Code terminar, e não sei se a sessão chegou a ser "
                       "criada. Confira em https://claude.ai/code antes de tentar de novo.", DEFEITO)
        if time.monotonic() > limite:
            raise Erro("A janela do Claude Code continua aberta, esperando a resposta da pessoa. Quando a sessão for "
                       f"criada, o endereço dela aparece em {mostrar(anotacao)}.", CONTINUA)
        time.sleep(0.2)
    return ler_json(resposta)["tela"]


def _nova_janela(dados: Path, pacote: Path, visivel: bool) -> subprocess.Popen:
    aparencia = subprocess.STARTUPINFO()
    if not visivel:
        aparencia.dwFlags, aparencia.wShowWindow = subprocess.STARTF_USESHOWWINDOW, subprocess.SW_HIDE
    return subprocess.Popen([sys.executable, str(Path(__file__).resolve()), str(dados)], cwd=pacote,
                            creationflags=subprocess.CREATE_NEW_CONSOLE, startupinfo=aparencia)


def _dentro_da_janela(arquivo: str) -> None:
    """O que roda na janela nova."""
    preparar_saida()
    dados = json.loads(Path(arquivo).read_text(encoding="utf-8"))
    with trava(cache() / "nuvem.trava", JA_ABERTA):
        janela = _por_na_frente() if dados["visivel"] else None
        print("aula-video: enviando o roteiro e o projeto para a nuvem da Anthropic.\n"
              "Se o Claude Code perguntar algo aqui embaixo, escolha com as setas e confirme com Enter.\n")
        try:
            subprocess.run(dados["comando"], cwd=dados["pacote"])
        except OSError as erro:
            print(f"Não abriu: {erro}")
        tela = _ler_tela()
        if endereco := achar_endereco(tela):
            anotar(Path(dados["anotacao"]), endereco, dados["nome"])
        gravar_json(Path(dados["resposta"]), {"tela": tela})
        if janela:
            print("\nPode voltar para a conversa. Esta janela se fecha sozinha.")
            time.sleep(3)
            _user32().SetWindowPos(janela, -2, 0, 0, 0, 0, 0x3)  # deixa de ficar por cima das outras


def _user32():
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.WinDLL("user32")
    user32.GetAncestor.restype = wintypes.HWND
    user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
    user32.IsWindowVisible.argtypes = [wintypes.HWND]
    user32.SetForegroundWindow.argtypes = [wintypes.HWND]
    user32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, *[ctypes.c_int] * 4, wintypes.UINT]
    return user32


def _por_na_frente() -> int | None:
    """Põe esta janela por cima das outras, para a pessoa achar, e devolve qual é."""
    import ctypes

    kernel32, user32 = ctypes.WinDLL("kernel32"), _user32()
    kernel32.GetConsoleWindow.restype = ctypes.c_void_p
    for _ in range(20):  # o Terminal do Windows demora a aparecer
        # No Terminal do Windows, a janela que se vê é a dona da janela do console.
        janela = user32.GetAncestor(kernel32.GetConsoleWindow(), 3)
        if janela and user32.IsWindowVisible(janela):
            user32.SetWindowPos(janela, -1, 120, 80, 0, 0, 0x41)  # por cima, visível, sem mudar o tamanho
            user32.SetForegroundWindow(janela)
            return janela
        time.sleep(0.15)
    return None


def _ler_tela(linhas: int = 200) -> str:
    """As últimas linhas do console, sem separação: linha comprida quebrada pela janela volta a ser uma só."""
    import ctypes
    from ctypes import wintypes

    class Informacoes(ctypes.Structure):  # CONSOLE_SCREEN_BUFFER_INFO
        _fields_ = [("tamanho", wintypes._COORD), ("cursor", wintypes._COORD), ("cores", wintypes.WORD),
                    ("janela", wintypes.SMALL_RECT), ("maximo", wintypes._COORD)]

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateFileW.restype = wintypes.HANDLE
    kernel32.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD,
                                     wintypes.DWORD, wintypes.HANDLE]
    kernel32.GetConsoleScreenBufferInfo.argtypes = [wintypes.HANDLE, wintypes.LPVOID]
    kernel32.ReadConsoleOutputCharacterW.argtypes = [wintypes.HANDLE, wintypes.LPWSTR, wintypes.DWORD, wintypes._COORD,
                                                     wintypes.LPDWORD]
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    console = kernel32.CreateFileW("CONOUT$", 0xC0000000, 3, None, 3, 0, None)  # ler e escrever, compartilhado
    try:
        informacoes, lidos, texto = Informacoes(), wintypes.DWORD(), []
        if not kernel32.GetConsoleScreenBufferInfo(console, ctypes.byref(informacoes)):
            raise ctypes.WinError(ctypes.get_last_error())
        largura, ultima = informacoes.tamanho.X, informacoes.cursor.Y
        for linha in range(max(0, ultima - linhas), ultima + 1):
            letras = ctypes.create_unicode_buffer(largura + 1)
            kernel32.ReadConsoleOutputCharacterW(console, letras, largura, wintypes._COORD(0, linha),
                                                 ctypes.byref(lidos))
            texto.append(letras[:lidos.value].replace("\0", " "))
        return "".join(texto)
    finally:
        kernel32.CloseHandle(console)


if __name__ == "__main__":
    _dentro_da_janela(sys.argv[1])
