"""Mede o aula.mp4 e tira quadros dele para alguém olhar.

    conferir.py videos/docker [--a-cada 5]

Grava em conferencia/ as folhas, os quadros e o relatorio.json. Sai com 1 se achar defeito. O que uma conta não
pega, como rótulo em cima da peça ou cena que não explica a frase, só aparece olhando as folhas.
"""
from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from comum import (DEFEITO, MARGEM, Erro, Momento, Video, abrir_video, achar_ffmpeg, argumentos, com_virgula,
                   gravar_json, iniciar, ler_narrado, ler_roteiro, momentos, montar_folhas, mostrar, quadro, relogio,
                   usar_venv)
from renderizar import inteiro, ler_desempenho, quadros_da_aula

TAMANHO = (1080, 1920)
PARADO = 2  # segundos sem nada mudar na tela
SOM_BAIXO = -40  # dB de volume médio; a aula pronta fica perto de -18
COR_DIFERENTE = 3  # níveis, de 0 a 255, na média do quadro
SOBRA = 0.2  # segundos que o MP4 pode ter a mais ou a menos que a narração

# O fundo do estilo escuro quase é preto: só conta como preto o quadro em que nada mais aparece.
PROCURAR = f"blackdetect=d=0.03:pix_th=0.05,freezedetect=n=0.0003:d={PARADO}"
# De volta para RGB com a mesma matriz usada ao montar o MP4.
PARA_RGB = "scale=in_range=tv:in_color_matrix=bt709:out_range=full,format=rgb24"


def ffmpeg(*opcoes: str, pasta: Path | None = None) -> tuple[int, str]:
    """Roda o ffmpeg e devolve o código e o que ele escreveu."""
    feito = subprocess.run([*achar_ffmpeg(), "-hide_banner", "-nostdin", "-nostats", *opcoes], cwd=pasta,
                           stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8", errors="replace")
    return feito.returncode, feito.stderr


# ---------------------------------------------------------------------------
# Medidas
# ---------------------------------------------------------------------------

def ler_ficha(texto: str) -> dict:
    """O que o `ffmpeg -i` conta de um arquivo."""
    tempo = re.search(r"Duration: (\d+):(\d+):([\d.]+)", texto)
    imagem = re.search(r"Video: .*?, (\d+)x(\d+)", texto)
    if not tempo or not imagem:
        raise Erro("O aula.mp4 está vazio ou estragado. Rode o renderizar.py de novo.", DEFEITO)
    horas, minutos, segundos = tempo.groups()
    return {
        "duracao": int(horas) * 3600 + int(minutos) * 60 + float(segundos),
        "largura": int(imagem[1]),
        "altura": int(imagem[2]),
        "tem_som": "Audio: " in texto,
    }


def ler_medidas(texto: str, duracao: float) -> dict:
    """Trechos pretos e parados, em segundos, e o volume, do que os filtros do ffmpeg escrevem."""
    pretos = [[float(de), float(ate)] for de, ate in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", texto)]
    parados = []
    for nome, valor in re.findall(r"freeze_(start|end): ([\d.]+)", texto):
        if nome == "start":
            parados.append([float(valor), duracao])  # se ficar parado até o fim, o ffmpeg não diz quando acabou
        elif parados:
            parados[-1][1] = float(valor)
    volumes = {nome: float(valor) for nome, valor in re.findall(r"(mean|max)_volume: (-?[\d.]+) dB", texto)}
    som = {"medio": volumes["mean"], "maximo": volumes["max"]} if len(volumes) == 2 else None
    return {"quadros_pretos": pretos, "imagem_parada": parados, "som": som}


def diferenca_de_cor(uma: Path, outra: Path) -> float:
    """A maior diferença média entre os três canais, de 0 a 255."""
    from PIL import Image, ImageChops, ImageStat

    with Image.open(uma) as a, Image.open(outra) as b:
        a, b = a.convert("RGB"), b.convert("RGB")
        if a.size != b.size:
            return 255.0
        return round(max(ImageStat.Stat(ImageChops.difference(a, b)).mean), 2)


def achar_defeitos(medidas: dict, narrado: dict) -> list[str]:
    def onde(trecho):
        parte = next((p["id"] for p in reversed(narrado["partes"]) if p["inicio"] <= trecho[0]), "")
        return f"de {relogio(trecho[0])} a {relogio(trecho[1])} ({parte})"

    defeitos = []
    duracao, alvo = medidas["duracao"], narrado["duracao_alvo"]
    if (medidas["largura"], medidas["altura"]) != TAMANHO:
        defeitos.append(f"A imagem tem {medidas['largura']}x{medidas['altura']}, e deveria ter 1080x1920.")
    if abs(duracao - narrado["duracao"]) > SOBRA:
        defeitos.append(f"O MP4 tem {com_virgula(duracao)} s, e a narração, {com_virgula(narrado['duracao'])} s. "
                        "Ele é de uma versão antiga ou faltou quadro: rode o renderizar.py de novo.")
    if abs(duracao - alvo) > alvo * MARGEM:
        defeitos.append(f"O vídeo tem {com_virgula(duracao)} s, fora dos 15% da duração escolhida ({alvo} s).")
    if narrado["audio"] and not medidas["som"]:
        defeitos.append("O vídeo está sem som.")
    elif narrado["audio"] and medidas["som"]["medio"] < SOM_BAIXO:
        defeitos.append(f"O som está baixo demais ou mudo: {com_virgula(medidas['som']['medio'])} dB em média.")
    defeitos += [f"Tela preta {onde(trecho)}." for trecho in medidas["quadros_pretos"]]
    defeitos += [f"Imagem parada {onde(trecho)}." for trecho in medidas["imagem_parada"]]
    if (medidas["diferenca_de_cor"] or 0) > COR_DIFERENTE:
        defeitos.append(f"As cores do MP4 não batem com as dos quadros: diferença média de "
                        f"{com_virgula(medidas['diferenca_de_cor'])} níveis, e o normal é até {COR_DIFERENTE}.")
    return defeitos


# ---------------------------------------------------------------------------
# Quadros
# ---------------------------------------------------------------------------

def escolher_quadros(narrado: dict, fps: float, a_cada: float | None) -> list[Momento]:
    """Os mesmos momentos da prévia e, se pedirem, mais um a cada tantos segundos."""
    escolhidos = {momento.quadro: momento for momento in momentos(narrado, fps)}
    frases = [(frase["inicio"], parte["id"], numero, frase["texto"])
              for parte in narrado["partes"] for numero, frase in enumerate(parte["frases"], 1)]
    vez = 0
    while a_cada and vez * a_cada < narrado["duracao"]:
        tempo = vez * a_cada
        _, parte, numero, texto = max((f for f in frases if f[0] <= tempo), default=frases[0])
        escolhidos.setdefault(quadro(tempo, fps), Momento(quadro(tempo, fps), parte, numero, texto))
        vez += 1
    total = quadro(narrado["duracao"], fps)
    return [escolhidos[numero] for numero in sorted(escolhidos) if numero < total]


def tirar_quadros(mp4: Path, numeros: list[int], pasta: Path) -> list[Path]:
    """Extrai os quadros pedidos, numa passada só. Se o vídeo acabar antes, vêm menos."""
    escolha = "+".join(f"eq(n,{numero})" for numero in numeros)
    codigo, disse = ffmpeg("-loglevel", "error", "-i", str(mp4), "-an", "-vf",
                           f"select='{escolha}',setpts=N/FRAME_RATE/TB,{PARA_RGB}", "%05d.png", pasta=pasta)
    if codigo:
        raise Erro(f"O ffmpeg não conseguiu tirar os quadros do MP4. O que ele disse:\n{disse.strip()}", DEFEITO)
    return sorted(pasta.glob("*.png"))


def guardar_quadros(tirados: list[Path], escolhidos: list[Momento], destino: Path) -> None:
    from PIL import Image

    shutil.rmtree(destino, ignore_errors=True)
    destino.mkdir(parents=True)
    for imagem, momento in zip(tirados, escolhidos):
        with Image.open(imagem) as aberta:
            aberta.convert("RGB").save(destino / f"{momento.quadro:05d}.jpg", quality=90)


# ---------------------------------------------------------------------------
# Comando
# ---------------------------------------------------------------------------

def conferir(video: Video, a_cada: float | None) -> int:
    narrado = ler_narrado(video, ler_roteiro(video))
    desempenho = ler_desempenho(video)
    fps = desempenho["fps"]
    if not video.mp4.is_file():
        raise Erro(f"Ainda não há aula.mp4 neste vídeo. Rode antes: renderizar.py {video}")

    medidas = ler_ficha(ffmpeg("-i", str(video.mp4))[1])
    print("Medindo o vídeo...")
    som = ["-af", "volumedetect"] if medidas.pop("tem_som") else []
    codigo, disse = ffmpeg("-i", str(video.mp4), "-vf", PROCURAR, *som, "-f", "null", "-")
    if codigo:
        raise Erro(f"O ffmpeg não conseguiu ler o MP4 até o fim. O que ele disse:\n{disse.strip()[-2000:]}", DEFEITO)
    medidas |= ler_medidas(disse, medidas["duracao"])

    escolhidos = escolher_quadros(narrado, fps, a_cada)
    jpegs = {n: arquivo for parte in quadros_da_aula(video, narrado, desempenho).values()
             for n, arquivo in parte.items()}
    video.saida.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="conferir-", dir=video.saida) as pasta:
        tirados = tirar_quadros(video.mp4, [momento.quadro for momento in escolhidos], Path(pasta))
        guardar_quadros(tirados, escolhidos, video.conferencia / "quadros")
        folhas = montar_folhas(
            [(imagem, f"{relogio(m.quadro / fps)}  {m.parte}, frase {m.frase}", m.texto)
             for imagem, m in zip(tirados, escolhidos)], video.conferencia, "folha", video.projeto)
        # Compara o do meio que ainda tiver o original.
        pares = [(imagem, jpegs[m.quadro]) for imagem, m in zip(tirados, escolhidos) if inteiro(jpegs[m.quadro])]
        medidas["diferenca_de_cor"] = diferenca_de_cor(*pares[len(pares) // 2]) if pares else None

    defeitos = achar_defeitos(medidas, narrado)
    if len(tirados) < len(escolhidos):
        defeitos.append(f"O MP4 acaba antes da hora: faltaram {len(escolhidos) - len(tirados)} quadros do final.")
    gravar_json(video.conferencia / "relatorio.json", {
        "bytes": video.mp4.stat().st_size,
        **medidas,
        "fps": fps,
        "duracao_alvo": narrado["duracao_alvo"],
        "defeitos": defeitos,
        "folhas": [folha.name for folha in folhas],
    })

    print(f"{relogio(medidas['duracao'])}, {medidas['largura']}x{medidas['altura']}, "
          f"{com_virgula(video.mp4.stat().st_size / 1e6)} MB. {len(escolhidos)} quadros em {len(folhas)} folhas:")
    for folha in folhas:
        print(f"  {mostrar(folha)}")
    if not defeitos:
        print("Nenhum defeito nas medidas. Falta olhar cada folha.")
        return 0
    print("Defeitos:" if len(defeitos) > 1 else "Defeito:")
    for defeito in defeitos:
        print(f"  - {defeito}")
    return DEFEITO


def principal() -> int:
    leitor = argumentos("Mede o aula.mp4 e tira quadros dele para revisão.")
    leitor.add_argument("pasta", metavar="<pasta>", help="videos/<tema>, com o aula.mp4 pronto")
    leitor.add_argument("--a-cada", type=float, metavar="S", help="tira também um quadro a cada S segundos")
    opcoes = leitor.parse_args()
    if opcoes.a_cada is not None and opcoes.a_cada <= 0:
        leitor.error("--a-cada precisa ser maior que zero")
    video = abrir_video(opcoes.pasta, com_projeto=True)
    usar_venv()
    return conferir(video, opcoes.a_cada)


if __name__ == "__main__":
    iniciar(principal)
