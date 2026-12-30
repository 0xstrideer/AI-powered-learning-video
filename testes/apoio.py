"""O que os testes têm em comum: uma skill de mentira em pasta temporária, com programas de mentira no lugar do
Remotion e do ffmpeg.

Nada aqui instala, gera voz, desenha ou toca nas pastas da pessoa: a pasta pessoal e a de Downloads são trocadas
antes de os scripts serem importados.
"""
from __future__ import annotations

import atexit
import contextlib
import importlib.util
import io
import json
import os
import runpy
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

REPOSITORIO = Path(__file__).resolve().parents[1]
FALSOS = Path(__file__).resolve().parent / "falsos"
WINDOWS = os.name == "nt"
TEM_PILLOW = importlib.util.find_spec("PIL") is not None

# Espaço e acento no caminho, de propósito.
BASE = Path(tempfile.mkdtemp(prefix="aula-vídeo teste ")).resolve()


def apagar(pasta: Path) -> None:
    """Apaga uma pasta destes testes. No Windows, o que o git guarda é só leitura e precisa ser liberado antes."""
    def liberar(funcao, caminho, _):
        with contextlib.suppress(OSError):
            os.chmod(caminho, stat.S_IWRITE)
            funcao(caminho)

    if pasta.exists():
        shutil.rmtree(pasta, onerror=liberar)


atexit.register(apagar, BASE)

CASA = BASE / "casa da pessoa"
DOWNLOADS = CASA / "Meus Downloads"
SKILL = BASE / "skill" / "aula-video"
CASA.mkdir()
for variavel in ("CLAUDE_CODE_REMOTE", "CLAUDE_CODE_EXECPATH", "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
    os.environ.pop(variavel, None)
os.environ.update(HOME=str(CASA), USERPROFILE=str(CASA), AULA_VIDEO_NO_VENV="1", PYTHONUTF8="0")

shutil.copytree(REPOSITORIO / "aula-video" / "scripts", SKILL / "scripts",
                ignore=shutil.ignore_patterns("__pycache__"))
sys.path.insert(0, str(SKILL / "scripts"))

import comum  # noqa: E402
import entregar  # noqa: E402

entregar.pasta_de_downloads, DOWNLOADS_DE_VERDADE = (lambda: DOWNLOADS), entregar.pasta_de_downloads

DESEMPENHO = {
    "fps": 30, "processos": 4, "abas": 1, "quadrosPorLote": 150, "jpeg": 92, "dpr3d": 1, "antialias": True,
    "escalaPrevia": 0.5, "maxDesenhos": 40, "maxTriangulos": 60000, "crf": 18, "mp4MaximoMB": 16,
}

ARQUIVOS_DO_TEMPLATE = {
    "package.json": '{"name": "aula"}\n',
    "package-lock.json": '{"lockfileVersion": 3}\n',
    "tsconfig.json": "{}\n",
    "remotion.config.ts": "// configuração\n",
    "desempenho.json": json.dumps(DESEMPENHO),
    "testes/verificar.ts": "// confere\n",
    "node_modules/pacote/index.js": "// não pode ser copiado\n",
    ".npmrc": "//registry.npmjs.org/:_authToken=segredo\n",
    "src/index.ts": "// entrada\n",
    "src/Aula.tsx": "// aula\n",
    "src/narrado.json": '{"do": "template"}\n',
    "src/cenas/index.ts": "// sem cenas\n",
    "src/cenas/objeto.tsx": "// objeto de exemplo\n",
    "src/temas/index.ts": "// temas\n",
    "src/temas/escuro.ts": "// escuro\n",
    "src/demo/index.ts": "// cenas da demonstração\n",
    "src/demo/objeto.tsx": "// objeto da demonstração\n",
    "src/demo/gancho.tsx": "// gancho da demonstração\n",
}


def frase(texto: str, destaque: str | None = None, fala: str | None = None) -> dict:
    return {"texto": texto, "fala": fala, "destaque": destaque}


def roteiro_pequeno() -> dict:
    """Três partes, quatro frases e 22 palavras. Sem áudio, dá 10,43 s."""
    return {
        "tema": "Ação e Reação",
        "duracao_alvo": 10,
        "estilo": "escuro",
        "formato": "9:16",
        "voz": "pm_alex",
        "velocidade": 0.85,
        "partes": [
            {"tipo": "gancho", "titulo": "Por que quebra?", "cena": "1: a caixa cai.",
             "frases": [frase("A caixa quebra no chão.", "quebra")]},
            {"tipo": "bloco", "titulo": "O chão empurra", "cena": "1: o chão empurra. 2: uma seta.",
             "frases": [frase("O chão empurra a caixa de volta.", "de volta"), frase("Essa força é a reação.", "reação")]},
            {"tipo": "recapitulacao", "titulo": "Força dupla", "cena": "1: duas setas.",
             "frases": [frase("Toda ação tem uma reação.", "Toda")]},
        ],
    }


def escrever(pasta: Path, arquivos: dict[str, str]) -> None:
    for caminho, texto in arquivos.items():
        destino = pasta / caminho
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(texto, encoding="utf-8", newline="\n")


def estado(pasta: Path) -> set:
    return {(str(a), a.stat().st_mtime_ns, a.stat().st_size) for a in pasta.rglob("*")}


def montar_template() -> None:
    """Refaz o template só se o teste anterior mexeu nele: escrever tudo de novo a cada teste demora no Windows."""
    global _montado
    template = SKILL / "template"
    if _montado and estado(template) == _montado:
        return
    shutil.rmtree(template, ignore_errors=True)
    escrever(template, ARQUIVOS_DO_TEMPLATE)
    escrever(template, {"src/demo/roteiro.json": json.dumps(roteiro_pequeno(), ensure_ascii=False)})
    _montado = estado(template)


_montado: set = set()


class Teste(unittest.TestCase):
    """Cada teste começa numa pasta de trabalho vazia, com o template inteiro."""

    maxDiff = None

    def setUp(self):
        calado = contextlib.redirect_stdout(io.StringIO())
        calado.__enter__()
        self.addCleanup(calado.__exit__, None, None, None)
        montar_template()
        self.trabalho = Path(tempfile.mkdtemp(prefix="trabalho é ", dir=BASE))
        self.addCleanup(os.chdir, os.getcwd())
        self.addCleanup(apagar, comum.cache())
        self.addCleanup(apagar, DOWNLOADS)
        os.chdir(self.trabalho)

    def trocar(self, objeto, nome: str, valor) -> None:
        """Troca um atributo até o fim do teste."""
        dentro = mock.patch.object(objeto, nome, valor)
        dentro.start()
        self.addCleanup(dentro.stop)

    def rodar(self, modulo, *argumentos, codigo: int = 0) -> str:
        """Roda o script neste processo, confere o código de saída e devolve tudo o que ele escreveu."""
        texto = io.StringIO()
        antes = {sinal: signal.getsignal(sinal) for sinal in signal.valid_signals()}
        try:
            with mock.patch.object(sys, "argv", [f"{modulo.__name__}.py", *map(str, argumentos)]), \
                    contextlib.redirect_stdout(texto), contextlib.redirect_stderr(texto), \
                    self.assertRaises(SystemExit) as saida:
                comum.iniciar(modulo.principal)
        finally:
            for sinal, tratador in antes.items():
                if signal.getsignal(sinal) != tratador:
                    signal.signal(sinal, tratador)
        self.assertEqual(saida.exception.code, codigo, texto.getvalue())
        return texto.getvalue()

    def rodar_script(self, nome: str, *argumentos, codigo: int = 0, **ambiente) -> str:
        """Roda o script como a pessoa rodaria, em outro processo, e devolve a saída lida como UTF-8."""
        feito = subprocess.run([sys.executable, str(SKILL / "scripts" / nome), *map(str, argumentos)],
                               capture_output=True, env={**os.environ, **ambiente}, timeout=60)
        texto = (feito.stdout + feito.stderr).decode("utf-8")
        self.assertEqual(feito.returncode, codigo, texto)
        return texto

    def criar_video(self, roteiro: dict | None = None, narrado: bool = True) -> comum.Video:
        """Uma pasta de vídeo com o projeto montado e, se for o caso, os tempos sem áudio."""
        import narrar
        import preparar

        video = comum.Video(self.trabalho / "videos" / "ação e reação")
        pronto = BASE / f"video pronto {narrado}"
        comum_a_todos = roteiro is None and estado(SKILL / "template") == _montado
        if comum_a_todos and pronto.is_dir():  # copiar é bem mais rápido que montar de novo
            shutil.copytree(pronto, video.pasta)
            return video
        comum.gravar_json(video.roteiro, roteiro or roteiro_pequeno())
        self.rodar(preparar, video.pasta)
        if narrado:
            self.rodar(narrar, video.pasta, "--sem-audio")
        if comum_a_todos:
            shutil.copytree(video.pasta, pronto)
        return video


class NaHora:
    """No lugar do `Processo`, roda o programa de mentira aqui mesmo. Abrir processo de verdade demora no Windows."""

    def __init__(self, comando, registro, pasta=None, ambiente=None, com_entrada=False):
        self.registro, self._script, self._argumentos, self._pasta = registro, comando[1], comando[2:], pasta
        self._codigo = None
        self._entrada = b""
        self.popen = self
        self.stdin = _Entrada(self) if com_entrada else None
        self._recebeu = threading.Event()
        registro.parent.mkdir(parents=True, exist_ok=True)
        if not com_entrada:
            self._rodar()

    def codigo(self):
        return self._codigo

    def esperar(self, limite=None):
        if self.stdin is not None:
            self._recebeu.wait()
            self._rodar()
        return self._codigo

    def _rodar(self):
        saida = io.TextIOWrapper(io.BytesIO(), encoding="utf-8", write_through=True)
        antes, os_argumentos = os.getcwd(), [str(self._script), *map(str, self._argumentos)]
        os.chdir(self._pasta)
        try:
            with mock.patch.multiple(sys, argv=os_argumentos, stdout=saida, stderr=saida,
                                     stdin=io.TextIOWrapper(io.BytesIO(self._entrada))):
                runpy.run_path(str(self._script))
            self._codigo = 0
        except SystemExit as fim:
            if isinstance(fim.code, str):
                saida.write(fim.code)
            self._codigo = 1 if isinstance(fim.code, str) else fim.code or 0
        finally:
            os.chdir(antes)
        self.registro.write_bytes(saida.buffer.getvalue())


class _Entrada(io.BytesIO):
    def __init__(self, dono: NaHora):
        super().__init__()
        self._dono = dono

    def close(self):
        if not self.closed:
            self._dono._entrada = self.getvalue()
            self._dono._recebeu.set()
        super().close()


def ler(caminho: Path):
    return json.loads(caminho.read_text(encoding="utf-8"))
