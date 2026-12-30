"""Abre programas de fora e encerra cada um com tudo o que ele abriu, e só isso.

O Remotion abre navegadores que não caem junto com ele: no Linux e no macOS eles formam um grupo à parte,
e no Windows ninguém avisa os filhos. No Windows, quem junta a árvore é um Job Object, que também cai se
este script morrer. Nos outros, a árvore é anotada antes de começar a encerrar, porque depois que o pai
morre não dá mais para saber de quem eram os filhos.
"""
from __future__ import annotations

import os
import shutil
import signal
import subprocess
import time
from pathlib import Path

from comum import WINDOWS

PACIENCIA = 5.0  # segundos para cada programa se fechar sozinho


class Processo:
    """Um programa aberto por nós, com a saída gravada num arquivo de registro."""

    def __init__(self, comando: list[str], registro: Path, pasta: Path | None = None,
                 ambiente: dict | None = None, com_entrada: bool = False):
        self.registro = registro
        registro.parent.mkdir(parents=True, exist_ok=True)
        if WINDOWS:
            opcoes = {"creationflags": subprocess.CREATE_NO_WINDOW}
        else:
            # Em outra sessão, o Ctrl+C do terminal chega só a este script, que fecha tudo em ordem.
            opcoes = {"start_new_session": True}
            if avisador := shutil.which("setpriv"):  # se este script for morto, o programa também fecha
                comando = [avisador, "--pdeathsig", "TERM", *comando]
        with open(registro, "wb") as saida:
            self.popen = subprocess.Popen(
                comando,
                cwd=pasta,
                env={**os.environ, "NO_COLOR": "1", **(ambiente or {})},
                stdin=subprocess.PIPE if com_entrada else subprocess.DEVNULL,
                stdout=saida,
                stderr=subprocess.STDOUT,
                **opcoes,
            )
        self._job = _criar_job(self.popen.pid) if WINDOWS else None

    def codigo(self) -> int | None:
        """O código de saída, ou None se ainda está rodando."""
        codigo = self.popen.poll()
        if codigo is not None and self._job:
            _fechar_job(self._job)  # leva junto quem tiver sobrado
            self._job = None
        return codigo

    def esperar(self, limite: float | None = None) -> int | None:
        """Espera terminar. Se `limite` (em `time.monotonic()`) chegar antes, encerra e devolve None."""
        try:
            while self.codigo() is None:
                if limite is not None and time.monotonic() >= limite:
                    encerrar([self])
                    return None
                time.sleep(0.05)
        except BaseException:
            encerrar([self])
            raise
        return self.codigo()


def encerrar(processos: list[Processo]) -> None:
    """Fecha os programas e todos os que eles abriram. Só volta quando nenhum estiver rodando."""
    vivos = [p for p in processos if p.codigo() is None]
    if not vivos:
        return
    if WINDOWS:
        for processo in vivos:
            if processo._job:
                _k32.TerminateJobObject(processo._job, 1)
            else:
                subprocess.run(["taskkill", "/PID", str(processo.popen.pid), "/T", "/F"], capture_output=True)
        for processo in vivos:
            processo.popen.wait()
            processo.codigo()
        return

    arvore = _descendentes([p.popen.pid for p in vivos])
    _avisar(arvore, signal.SIGTERM)
    limite = time.monotonic() + PACIENCIA
    while _de_pe(arvore):
        if time.monotonic() >= limite:
            # Quem nasceu depois do primeiro aviso também entra.
            arvore.update(_descendentes([p.popen.pid for p in vivos]))
            _avisar(arvore, signal.SIGKILL)
            break
        time.sleep(0.05)
        for processo in vivos:
            processo.popen.poll()  # recolhe quem já fechou
    for processo in vivos:
        processo.popen.wait()


# ---------------------------------------------------------------------------
# Linux e macOS
# ---------------------------------------------------------------------------

_PROC = Path("/proc")


def _estado(processo: int) -> list[str]:
    """No Linux: situação, pai e outros números do processo. Vazio se ele não existe."""
    try:
        # O nome do programa vem entre parênteses e pode ter espaço ou parêntese.
        return (_PROC / str(processo) / "stat").read_text(errors="replace").rpartition(")")[2].split()
    except OSError:
        return []


def _pais() -> dict[int, int]:
    """Quem abriu quem, no computador inteiro: processo -> pai."""
    if (_PROC / "self" / "stat").exists():
        estados = {int(p.name): _estado(int(p.name)) for p in _PROC.iterdir() if p.name.isdigit()}
        return {processo: int(estado[1]) for processo, estado in estados.items() if estado}
    lista = subprocess.run(["ps", "-A", "-o", "pid=,ppid="], capture_output=True, text=True).stdout
    return {int(processo): int(pai) for processo, pai in map(str.split, lista.splitlines())}


def _descendentes(raizes: list[int]) -> dict[int, int]:
    """Os processos dados e todos os que vieram deles, cada um com a sua sessão."""
    filhos: dict[int, list[int]] = {}
    for processo, pai in _pais().items():
        filhos.setdefault(pai, []).append(processo)
    achados: dict[int, int] = {}
    fila = list(raizes)
    while fila:
        processo = fila.pop()
        sessao = _sessao(processo)
        if sessao is not None and processo not in achados:
            achados[processo] = sessao
            fila += filhos.get(processo, [])
    return achados


def _sessao(processo: int) -> int | None:
    """A sessão de quem está rodando. Quem já fechou e só espera ser recolhido não conta."""
    if _estado(processo)[:1] == ["Z"]:
        return None
    try:
        return os.getsid(processo)
    except OSError:
        return None


def _de_pe(arvore: dict[int, int]) -> list[int]:
    """Quem ainda roda. A sessão confirma que o número não passou para outro programa."""
    return [processo for processo, sessao in arvore.items() if _sessao(processo) == sessao]


def _avisar(arvore: dict[int, int], sinal: int) -> None:
    for processo in _de_pe(arvore):
        try:
            os.kill(processo, sinal)
        except OSError:
            pass  # fechou neste instante


# ---------------------------------------------------------------------------
# Windows
# ---------------------------------------------------------------------------

if WINDOWS:
    import ctypes
    from ctypes import wintypes

    _k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _k32.CreateJobObjectW.restype = wintypes.HANDLE
    _k32.CreateJobObjectW.argtypes = [wintypes.LPVOID, wintypes.LPCWSTR]
    _k32.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID, wintypes.DWORD]
    _k32.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    _k32.TerminateJobObject.argtypes = [wintypes.HANDLE, wintypes.UINT]
    _k32.OpenProcess.restype = wintypes.HANDLE
    _k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    _k32.CloseHandle.argtypes = [wintypes.HANDLE]

    class _Limites(ctypes.Structure):  # JOBOBJECT_EXTENDED_LIMIT_INFORMATION
        _fields_ = [
            ("tempos", ctypes.c_int64 * 2),
            ("marcas", wintypes.DWORD),
            ("memoria_minima", ctypes.c_size_t),
            ("memoria_maxima", ctypes.c_size_t),
            ("processos", wintypes.DWORD),
            ("afinidade", ctypes.c_size_t),
            ("prioridade", wintypes.DWORD),
            ("agenda", wintypes.DWORD),
            ("leituras", ctypes.c_uint64 * 6),
            ("memorias", ctypes.c_size_t * 4),
        ]

    _CAI_COM_O_DONO = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    _LIMITES_DO_JOB = 9  # JobObjectExtendedLimitInformation
    _PARA_O_JOB = 0x0100 | 0x0001  # PROCESS_SET_QUOTA | PROCESS_TERMINATE


def _criar_job(processo: int) -> int | None:
    """Põe o processo numa caixa: o que ele abrir nasce dentro dela. None se o Windows recusar."""
    job = _k32.CreateJobObjectW(None, None)
    limites = _Limites(marcas=_CAI_COM_O_DONO)
    _k32.SetInformationJobObject(job, _LIMITES_DO_JOB, ctypes.byref(limites), ctypes.sizeof(limites))
    aberto = _k32.OpenProcess(_PARA_O_JOB, False, processo)
    entrou = _k32.AssignProcessToJobObject(job, aberto)
    if aberto:
        _k32.CloseHandle(aberto)
    if entrou:
        return job
    _k32.CloseHandle(job)
    return None


def _fechar_job(job: int) -> None:
    _k32.CloseHandle(job)
