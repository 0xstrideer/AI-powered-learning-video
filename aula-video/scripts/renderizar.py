"""Gera as imagens de prévia e o MP4.

    renderizar.py videos/docker --previa            dois quadros por frase, em folhas para olhar
    renderizar.py videos/docker                     todos os quadros e o aula.mp4
    renderizar.py videos/docker --partes bloco-2    só essa parte; o MP4 sai se o resto já estiver pronto

Os quadros ficam guardados. Se parar no meio, sai com o código 3: rode de novo e ele continua.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
from pathlib import Path

from comum import (AMBIENTE, CONTINUA, DEFEITO, Erro, Video, abrir_video, achar_ffmpeg, achar_node, argumentos, cache,
                   com_virgula, fim_do_registro, gravar, gravar_json, iniciar, ler_json, ler_narrado, ler_roteiro,
                   momentos, montar_folhas, mostrar, quadro, relogio, soma, trava, trocar, usar_venv)
from processos import Processo, encerrar

PAUSA = 0.1  # segundos entre uma olhada e outra nos lotes
TEMPO_NA_NUVEM = 540  # segundos: cabe no limite de 10 minutos de um comando, com folga para guardar tudo
TENTATIVAS = 2  # vezes que um lote pode falhar
MINIMO_DO_LOTE = 10  # com menos quadros que isso, abrir o navegador custa mais que desenhar
AVISAR_A_CADA = 15  # segundos
FOLGA_DO_MP4 = 0.96  # para as duas passadas não estourarem o tamanho máximo

# Campos do desempenho.json que não mudam a imagem. Todos os outros entram na chave dos quadros.
NEUTROS = {"processos", "abas", "quadrosPorLote", "escalaPrevia", "maxDesenhos", "maxTriangulos", "crf", "mp4MaximoMB"}
USADOS = ("fps", "processos", "abas", "quadrosPorLote", "jpeg", "escalaPrevia", "crf", "mp4MaximoMB")

# O JPEG do navegador usa a matriz de cor bt601 e a faixa inteira; vídeo HD usa bt709 e a faixa de TV.
CONVERTER_COR = "scale=in_range=full:in_color_matrix=bt601:out_range=tv:out_color_matrix=bt709,format=yuv420p"


def ler_desempenho(video: Video) -> dict:
    dados = ler_json(video.desempenho, f"Rode: preparar.py {video}")
    faltam = [campo for campo in USADOS if not isinstance(dados.get(campo), (int, float)) or dados[campo] <= 0]
    if faltam:
        raise Erro(f'"{mostrar(video.desempenho)}" precisa de um número maior que zero em: {", ".join(faltam)}.')
    return dados


# ---------------------------------------------------------------------------
# Quais quadros valem
# ---------------------------------------------------------------------------

def resumo(dados) -> str:
    return hashlib.sha256(json.dumps(dados, sort_keys=True).encode()).hexdigest()


def fontes(video: Video) -> dict[str, str]:
    """Tudo o que entra na imagem, menos os dados da aula: caminho -> SHA-256."""
    achadas = [video.projeto / nome for nome in
               ("package.json", "package-lock.json", "tsconfig.json", "remotion.config.ts")]
    achadas += [*(video.projeto / "src").rglob("*"), *video.publico.rglob("*")]
    dos_dados = ("src/narrado.json", "src/demo/", "public/audio/")
    nomes = {arquivo.relative_to(video.projeto).as_posix(): arquivo for arquivo in achadas if arquivo.is_file()}
    return {nome: soma(arquivo) for nome, arquivo in sorted(nomes.items()) if not nome.startswith(dos_dados)}


def pastas_dos_quadros(video: Video, narrado: dict, desempenho: dict, escala: float = 1) -> dict[str, str]:
    """Id de cada parte -> `<id>-<chave>`. A chave muda com tudo o que muda a imagem da parte, e só com isso."""
    comuns, cenas = {}, {}
    ids = {parte["id"] for parte in narrado["partes"]}
    for nome, valor in fontes(video).items():
        caminho = Path(nome)
        da_parte = caminho.parent == Path("src/cenas") and caminho.stem in ids
        (cenas.setdefault(caminho.stem, {}) if da_parte else comuns)[nome] = valor
    geral = [
        comuns,
        {campo: valor for campo, valor in desempenho.items() if campo not in NEUTROS},
        [narrado["tema"], narrado["estilo"], narrado["formato"], len(ids), escala],
    ]

    def tempos(parte):
        return [parte["inicio"], parte["fim"], [
            [frase["inicio"], frase["duracao"], [[p["inicio"], p["fim"]] for p in frase["palavras"]]]
            for frase in parte["frases"]
        ]]

    def conteudo(parte):
        textos = [[frase["texto"], frase["destaque"]] for frase in parte["frases"]]
        return [parte["id"], parte["titulo"], textos, tempos(parte), cenas.get(parte["id"])]

    pastas, partes = {}, narrado["partes"]
    for i, parte in enumerate(partes):
        # A câmera sai de onde a parte anterior a deixou, e o objeto da aula lembra de tudo o que já aconteceu.
        dados = [geral, [conteudo(p) for p in partes[max(i - 1, 0):i + 1]], [tempos(p) for p in partes[:i]]]
        pastas[parte["id"]] = f"{parte['id']}-{resumo(dados)[:12]}"
    return pastas


def quadros_da_aula(video: Video, narrado: dict, desempenho: dict) -> dict[str, dict[int, Path]]:
    """Id de cada parte -> os quadros dela, do primeiro ao último: número -> arquivo."""
    fps, achados = desempenho["fps"], {}
    for parte, pasta in zip(narrado["partes"], pastas_dos_quadros(video, narrado, desempenho).values()):
        numeros = range(quadro(parte["inicio"], fps), quadro(parte["fim"], fps))
        achados[parte["id"]] = {n: video.saida / "quadros" / pasta / f"{n:05d}.jpeg" for n in numeros}
    return achados


def inteiro(imagem: Path) -> bool:
    """O JPEG existe e não foi cortado no meio."""
    try:
        with open(imagem, "rb") as arquivo:
            comeco = arquivo.read(2)
            arquivo.seek(-2, os.SEEK_END)
            return comeco == b"\xff\xd8" and arquivo.read(2) == b"\xff\xd9"
    except OSError:
        return False


# ---------------------------------------------------------------------------
# Remotion
# ---------------------------------------------------------------------------

def comando_do_remotion(video: Video, simular: bool = False) -> list[str]:
    programa = video.projeto / "node_modules" / "@remotion" / "cli" / "remotion-cli.js"
    if simular:
        return ["node", str(programa)]
    if not programa.is_file():
        raise Erro(f"Faltam os pacotes do projeto. Rode: ambiente.py --instalar {video}", AMBIENTE)
    return [*achar_node(), str(programa)]


def opcoes_do_navegador(simular: bool = False) -> list[str]:
    """O navegador que o ambiente.py testou e a forma de desenhar o 3D nele."""
    anotado = cache() / "ambiente.json"
    if simular and not anotado.is_file():
        return ["--browser-executable=<navegador>", "--gl=<swangle ou angle>"]
    conserto = "Rode: ambiente.py --instalar <pasta>"
    if not anotado.is_file():
        raise Erro(f"Falta escolher o navegador que desenha o vídeo. {conserto}", AMBIENTE)
    dados = ler_json(anotado, conserto)
    if not simular and not Path(dados["navegador"]).is_file():
        raise Erro(f'O navegador que desenha o vídeo sumiu de "{dados["navegador"]}". {conserto}', AMBIENTE)
    return [f"--browser-executable={dados['navegador']}", f"--chrome-mode={dados['modo']}", f"--gl={dados['gl']}"]


def comando_do_pacote(video: Video, simular: bool = False) -> list[str]:
    return [*comando_do_remotion(video, simular), "bundle", "src/index.ts",
            f"--out-dir={video.saida / 'pacote'}", "--log=warn"]


def comando_do_lote(video: Video, quadros: list[int], destino: Path, desempenho: dict, escala: float,
                    simular: bool = False) -> list[str]:
    return [
        *comando_do_remotion(video, simular), "render", str(video.saida / "pacote"), "Aula", str(destino),
        "--sequence", "--image-format=jpeg", f"--jpeg-quality={desempenho['jpeg']}",
        f"--frames={faixas(quadros)}", f"--concurrency={em_paralelo(desempenho)[1]}",
        *opcoes_do_navegador(simular), "--timeout=60000", "--log=warn",
        *([f"--scale={escala}"] if escala != 1 else []),
    ]


def em_paralelo(desempenho: dict) -> tuple[int, int]:
    """Processos e abas de cada um, sem passar dos processadores: o Remotion recusa abas demais."""
    processadores = getattr(os, "process_cpu_count", os.cpu_count)() or 1
    processos = max(1, min(int(desempenho["processos"]), processadores))
    return processos, max(1, min(int(desempenho["abas"]), processadores // processos))


def faixas(quadros: list[int]) -> str:
    """[0, 1, 2, 7] -> '0-2,7-7'. Escrito assim até quando é um quadro só, para o Remotion não reclamar."""
    pares = []
    for numero in quadros:
        if pares and numero == pares[-1][1] + 1:
            pares[-1][1] = numero
        else:
            pares.append([numero, numero])
    return ",".join(f"{de}-{ate}" for de, ate in pares)


def dividir(quadros: list[int], por_lote: int, processos: int) -> list[list[int]]:
    """Lotes do mesmo tamanho, em número que mantém todos os processos ocupados até o fim."""
    quantos = math.ceil(math.ceil(len(quadros) / por_lote) / processos) * processos
    quantos = min(quantos, max(1, len(quadros) // MINIMO_DO_LOTE))
    cortes = [len(quadros) * i // quantos for i in range(quantos + 1)]
    return [quadros[de:ate] for de, ate in zip(cortes, cortes[1:])]


def empacotar(video: Video, limite: float | None) -> None:
    """Junta o projeto uma vez só, para todos os processos usarem o mesmo pacote."""
    marca = video.saida / "pacote.json"
    chave = resumo([fontes(video), soma(video.narrado), soma(video.desempenho)])
    if marca.is_file() and ler_json(marca).get("chave") == chave and (video.saida / "pacote" / "index.html").is_file():
        return
    marca.unlink(missing_ok=True)
    shutil.rmtree(video.saida / "pacote", ignore_errors=True)
    print("Empacotando o projeto...")
    registro = video.saida / "pacote.txt"
    codigo = Processo(comando_do_pacote(video), registro, video.projeto).esperar(limite)
    if codigo is None:
        raise Erro("O tempo acabou antes de o projeto ser empacotado. Rode de novo.", CONTINUA)
    if codigo or not (video.saida / "pacote" / "index.html").is_file():
        raise Erro("O projeto não pôde ser empacotado. Corrija e rode de novo. O Remotion disse:\n"
                   f"{fim_do_registro(registro)}", DEFEITO)
    gravar_json(marca, {"chave": chave})


class Lote:
    """Um Remotion desenhando alguns quadros numa pasta provisória."""

    def __init__(self, video: Video, quadros: list[int], destinos: dict[int, Path], desempenho: dict, escala: float,
                 tentativa: int):
        self.quadros, self.tentativa = quadros, tentativa
        lotes = video.saida / "lotes"
        lotes.mkdir(parents=True, exist_ok=True)
        self.pasta = Path(tempfile.mkdtemp(prefix="lote-", dir=lotes))
        # Se tudo for interrompido, a próxima execução sabe para onde vai cada quadro.
        gravar_json(self.pasta / "destinos.json",
                    {str(n): destinos[n].relative_to(video.saida).as_posix() for n in quadros})
        self.processo = Processo(
            comando_do_lote(video, quadros, self.pasta / "quadros", desempenho, escala),
            self.pasta / "registro.txt", video.projeto)

    def desenhados(self) -> int:
        return sum(1 for _ in (self.pasta / "quadros").glob("element-*.jpeg"))


def recolher(video: Video, pasta: Path) -> None:
    """Guarda os quadros inteiros de um lote, terminado ou não, e apaga a pasta provisória dele."""
    try:
        destinos = json.loads((pasta / "destinos.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        destinos = {}
    for imagem in (pasta / "quadros").glob("element-*.jpeg"):
        numero = re.fullmatch(r"element-(\d+)\.jpeg", imagem.name)
        destino = numero and destinos.get(str(int(numero[1])))
        if destino and inteiro(imagem):
            (video.saida / destino).parent.mkdir(parents=True, exist_ok=True)
            trocar(imagem, video.saida / destino)
    shutil.rmtree(pasta, ignore_errors=True)


def gerar_quadros(video: Video, destinos: dict[int, Path], desempenho: dict, escala: float, limite: float | None,
                  repetir: str) -> None:
    """Desenha o que falta em `destinos`. Só volta com tudo pronto; se parar antes, guarda o que deu tempo."""
    for sobra in (video.saida / "lotes").glob("lote-*"):  # de uma execução que foi morta
        recolher(video, sobra)
    faltam = sorted(n for n, arquivo in destinos.items() if not inteiro(arquivo))
    aproveitados = len(destinos) - len(faltam)
    print(f"{len(destinos)} quadros: {aproveitados} já prontos, {len(faltam)} para desenhar.")
    if not faltam:
        return
    empacotar(video, limite)

    processos, _ = em_paralelo(desempenho)
    fila = [(quadros, 1) for quadros in dividir(faltam, int(desempenho["quadrosPorLote"]), processos)]
    ativos: list[Lote] = []
    avisos: list[str] = []
    comeco = avisado = time.monotonic()
    feitos, parou = 0, None
    try:
        while (fila or ativos) and not parou:
            while fila and len(ativos) < processos:
                quadros, tentativa = fila.pop(0)
                ativos.append(Lote(video, quadros, destinos, desempenho, escala, tentativa))
            time.sleep(PAUSA)
            for lote in [lote for lote in ativos if lote.processo.codigo() is not None]:
                registro = fim_do_registro(lote.processo.registro, 200)
                avisos += re.findall(r"^\[Tab \d+[^\]]*\] *(.+)$", registro, re.MULTILINE)
                recolher(video, lote.pasta)
                ativos.remove(lote)
                restam = [n for n in lote.quadros if not destinos[n].is_file()]
                feitos += len(lote.quadros) - len(restam)
                if restam and lote.tentativa == TENTATIVAS:
                    gravar(video.saida / "erro.txt", registro + "\n")
                    fim = "\n".join(registro.splitlines()[-25:]) or "(nada)"
                    raise Erro(f"O Remotion falhou {TENTATIVAS} vezes nos quadros {faixas(restam)}. O que ele disse, "
                               f"também em {mostrar(video.saida / 'erro.txt')}:\n{fim}", DEFEITO)
                if restam:
                    fila.append((restam, lote.tentativa + 1))
            agora = time.monotonic()
            if limite is not None and agora >= limite:
                parou = "O tempo acabou"
            elif agora - avisado >= AVISAR_A_CADA:
                avisado = agora
                _mostrar_andamento(feitos + sum(lote.desenhados() for lote in ativos), len(faltam), agora - comeco)
    except KeyboardInterrupt:
        parou = "Interrompido"
    finally:
        encerrar([lote.processo for lote in ativos])
        for lote in ativos:
            recolher(video, lote.pasta)

    for aviso in list(dict.fromkeys(avisos))[:12]:
        print(f"Aviso da cena: {aviso}")
    if parou:
        prontos = sum(arquivo.is_file() for arquivo in destinos.values())
        raise Erro(f"{parou}: {prontos} de {len(destinos)} quadros estão prontos e guardados. "
                   f"Para continuar, rode: {repetir}", CONTINUA)
    print(f"{len(faltam)} quadros desenhados em {relogio(time.monotonic() - comeco)}.")


def _mostrar_andamento(feitos: int, total: int, passou: float) -> None:
    if not feitos:
        print("Abrindo os navegadores...")
        return
    falta = (total - feitos) * passou / feitos
    print(f"{feitos} de {total} quadros ({feitos * 100 // total}%), {com_virgula(feitos / passou)} por segundo, "
          f"faltam uns {max(1, round(falta / 60))} min.")


# ---------------------------------------------------------------------------
# MP4
# ---------------------------------------------------------------------------

def argumentos_do_mp4(desempenho: dict, som: Path | None, saida: str, taxa: int | None = None,
                      passada: int = 0) -> list[str]:
    """Os JPEG chegam pela entrada padrão. Sem `taxa`, vale a qualidade fixa; com ela, são duas passadas."""
    qualidade = ["-crf", str(desempenho["crf"])]
    if taxa:
        qualidade = ["-b:v", str(taxa), "-pass", str(passada), "-passlogfile", "passadas"]
    imagem = [
        "-c:v", "libx264", "-preset", "slow", *qualidade, "-vf", CONVERTER_COR,
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
    ]
    entrada = ["-hide_banner", "-loglevel", "error", "-y", "-f", "image2pipe", "-c:v", "mjpeg",
               "-framerate", str(desempenho["fps"]), "-i", "-"]
    if passada == 1:
        return [*entrada, *imagem, "-an", "-f", "null", "-"]
    audio = ["-af", "loudnorm=I=-16:TP=-1.5", "-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
    return [*entrada, *(["-i", str(som)] if som else []), *imagem, *(audio if som else []),
            "-movflags", "+faststart", "-f", "mp4", saida]


def rodar_ffmpeg(opcoes: list[str], quadros: list[Path], pasta: Path, limite: float | None) -> None:
    processo = Processo([*achar_ffmpeg(), *opcoes], pasta / "ffmpeg.txt", pasta, com_entrada=True)
    falhas = []

    def alimentar():
        try:
            with processo.popen.stdin as entrada:
                for arquivo in quadros:
                    entrada.write(arquivo.read_bytes())
        except OSError as erro:
            falhas.append(erro)

    fio = threading.Thread(target=alimentar, daemon=True)
    fio.start()
    codigo = processo.esperar(limite)
    fio.join()
    if codigo is None:
        raise Erro("O tempo acabou durante a montagem do MP4. Os quadros estão prontos e guardados: rode de novo.",
                   CONTINUA)
    if codigo or falhas:
        disse = fim_do_registro(processo.registro) or "\n".join(map(str, falhas))
        raise Erro(f"O ffmpeg não conseguiu montar o MP4. O que ele disse:\n{disse}", DEFEITO)


def montar_mp4(video: Video, narrado: dict, desempenho: dict, quadros: list[Path], limite: float | None) -> None:
    som = video.publico / narrado["audio"] if narrado["audio"] else None
    if som and not som.is_file():
        raise Erro(f'Falta o som da aula em "{mostrar(som)}". Rode: narrar.py {video}')
    maximo = int(desempenho["mp4MaximoMB"] * 1_000_000)
    marca = video.saida / "montagem.json"
    chave = resumo([[arquivo.parent.name for arquivo in quadros], soma(som) if som else None, desempenho["fps"],
                    desempenho["crf"], maximo, CONVERTER_COR])
    if marca.is_file() and video.mp4.is_file() and ler_json(marca) == {"chave": chave, "mp4": soma(video.mp4)}:
        print(f"O MP4 já está em dia: {mostrar(video.mp4)}")
        return

    pasta = video.saida / "montagem"
    provisorio = pasta / "aula.mp4"
    print("Montando o MP4...")
    rodar_ffmpeg(argumentos_do_mp4(desempenho, som, provisorio.name), quadros, pasta, limite)
    if provisorio.stat().st_size > maximo:
        print(f"Ficou com {em_mb(provisorio)}, e o máximo é {com_virgula(maximo / 1e6, 0)} MB. "
              "Montando em duas passadas...")
        taxa = int(maximo * 8 * FOLGA_DO_MP4 / narrado["duracao"]) - (192_000 if som else 0)
        for passada in (1, 2):
            opcoes = argumentos_do_mp4(desempenho, som, provisorio.name, max(taxa, 100_000), passada)
            rodar_ffmpeg(opcoes, quadros, pasta, limite)
    trocar(provisorio, video.mp4)
    gravar_json(marca, {"chave": chave, "mp4": soma(video.mp4)})
    print(f"Vídeo pronto: {mostrar(video.mp4)}, com {relogio(narrado['duracao'])} e {em_mb(video.mp4)}.")
    print(f"Próximo passo: conferir.py {video}")


def em_mb(arquivo: Path) -> str:
    return f"{com_virgula(arquivo.stat().st_size / 1e6)} MB"


# ---------------------------------------------------------------------------
# Comandos
# ---------------------------------------------------------------------------

def previa(video: Video, narrado: dict, desempenho: dict, partes: list[str]) -> tuple[dict[int, Path], list]:
    """Os quadros da prévia (número -> arquivo) e as legendas da folha."""
    pastas = pastas_dos_quadros(video, narrado, desempenho, desempenho["escalaPrevia"])
    escolhidos = [m for m in momentos(narrado, desempenho["fps"]) if m.parte in partes]
    destinos = {m.quadro: video.saida / "previa" / pastas[m.parte] / f"{m.quadro:05d}.jpeg" for m in escolhidos}
    folhas = [(destinos[m.quadro], f"{relogio(m.quadro / desempenho['fps'])}  {m.parte}, frase {m.frase}", m.texto)
              for m in escolhidos]
    return destinos, folhas


def limpar_versoes_antigas(pasta: Path, em_uso: set[str]) -> None:
    for antiga in pasta.glob("*"):
        if antiga.name not in em_uso:
            shutil.rmtree(antiga, ignore_errors=True)


def mostrar_simulacao(video: Video, destinos: dict[int, Path], desempenho: dict, escala: float, narrado: dict,
                      com_mp4: bool) -> None:
    faltam = sorted(n for n, arquivo in destinos.items() if not inteiro(arquivo))
    processos, _ = em_paralelo(desempenho)
    print("Simulação: nada é aberto nem gravado.")
    print(f"{len(destinos)} quadros: {len(destinos) - len(faltam)} já prontos, {len(faltam)} para desenhar.")
    if faltam:
        print(f"\nPacote:\n  {subprocess.list2cmdline(comando_do_pacote(video, True))}")
        lotes = dividir(faltam, int(desempenho["quadrosPorLote"]), processos)
        print(f"\n{len(lotes)} lotes, {min(processos, len(lotes))} por vez:")
        for i, quadros in enumerate(lotes, 1):
            comando = comando_do_lote(video, quadros, video.saida / "lotes" / f"lote-{i}" / "quadros", desempenho,
                                      escala, True)
            print(f"  {subprocess.list2cmdline(comando)}")
    if com_mp4:
        som = video.publico / narrado["audio"] if narrado["audio"] else None
        print(f"\nMP4:\n  {subprocess.list2cmdline(['ffmpeg', *argumentos_do_mp4(desempenho, som, 'aula.mp4')])}")


def principal() -> int | None:
    leitor = argumentos("Gera as imagens de prévia e o MP4 do vídeo.")
    leitor.add_argument("pasta", metavar="<pasta>", help="videos/<tema>, já narrado")
    leitor.add_argument("--previa", action="store_true", help="só dois quadros por frase, em folhas para olhar")
    leitor.add_argument("--partes", metavar="a,b", help="só estas partes, pelo id: gancho,bloco-2")
    leitor.add_argument("--tudo", action="store_true", help="desenha de novo até o que já estava pronto")
    leitor.add_argument("--tempo-maximo", type=int, metavar="S",
                        help=f"para depois de S segundos, guarda o que fez e sai com 3 (na nuvem, {TEMPO_NA_NUVEM})")
    leitor.add_argument("--simular", action="store_true", help="mostra os lotes e os comandos, sem abrir nada")
    opcoes = leitor.parse_args()

    comeco = time.monotonic()
    video = abrir_video(opcoes.pasta, com_projeto=True)
    narrado = ler_narrado(video, ler_roteiro(video))
    desempenho = ler_desempenho(video)
    ids = [parte["id"] for parte in narrado["partes"]]
    partes = [parte.strip() for parte in opcoes.partes.split(",")] if opcoes.partes else ids
    if estranhas := [parte for parte in partes if parte not in ids]:
        raise Erro(f"A aula não tem a parte {', '.join(estranhas)}. As que existem: {', '.join(ids)}.")

    if opcoes.previa:
        escala = desempenho["escalaPrevia"]
        destinos, folhas = previa(video, narrado, desempenho, partes)
    else:
        escala = 1
        aula = quadros_da_aula(video, narrado, desempenho)
        destinos = {n: arquivo for parte in ids if parte in partes for n, arquivo in aula[parte].items()}
    if opcoes.simular:
        com_mp4 = not opcoes.previa and len(set(partes)) == len(ids)
        return mostrar_simulacao(video, destinos, desempenho, escala, narrado, com_mp4)

    usar_venv()
    segundos = opcoes.tempo_maximo
    if segundos is None and os.environ.get("CLAUDE_CODE_REMOTE") == "true":
        segundos = TEMPO_NA_NUVEM
    limite = comeco + segundos if segundos is not None else None
    repetir = f"renderizar.py {video}{' --previa' if opcoes.previa else ''}"
    repetir += f" --partes {','.join(partes)}" if opcoes.partes else ""

    with trava(video.saida / "renderizar.trava", "Este vídeo já está sendo gerado. Espere terminar e rode de novo."):
        if opcoes.tudo:
            for pasta in {arquivo.parent for arquivo in destinos.values()}:
                shutil.rmtree(pasta, ignore_errors=True)
            (video.saida / "pacote.json").unlink(missing_ok=True)
        gerar_quadros(video, destinos, desempenho, escala, limite, repetir)
        em_uso = {arquivo.parent.name for arquivo in destinos.values()}
        if opcoes.previa:
            for folha in montar_folhas(folhas, video.conferencia, "previa", video.projeto):
                print(f"Folha pronta: {mostrar(folha)}")
            if partes == ids:
                limpar_versoes_antigas(video.saida / "previa", em_uso)
            return None
        todos = {n: arquivo for quadros in aula.values() for n, arquivo in quadros.items()}
        faltam = [parte for parte in ids if not all(map(inteiro, aula[parte].values()))]
        if faltam:
            print(f"Partes prontas: {', '.join(partes)}. O MP4 sai quando não faltar nenhuma; "
                  f"ainda faltam {', '.join(faltam)}. Rode: renderizar.py {video}")
            return None
        try:
            montar_mp4(video, narrado, desempenho, [todos[n] for n in sorted(todos)], limite)
        except KeyboardInterrupt:
            raise Erro("Interrompido durante a montagem do MP4. Os quadros estão guardados: rode de novo.",
                       CONTINUA) from None
        limpar_versoes_antigas(video.saida / "quadros", {arquivo.parent.name for arquivo in todos.values()})
    return None


if __name__ == "__main__":
    iniciar(principal)
