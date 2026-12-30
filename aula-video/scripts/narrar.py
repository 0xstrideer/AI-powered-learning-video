"""Gera a voz e os tempos de um vídeo: lê o roteiro.json e grava o projeto/src/narrado.json.

    narrar.py videos/docker [--refazer]      voz do Kokoro, com o tempo de cada palavra
    narrar.py videos/docker --sem-audio      só os tempos, estimados; não precisa instalar nada
    narrar.py --amostras destino/            um WAV de cada voz, para a pessoa escolher
"""
from __future__ import annotations

import functools
import hashlib
import io
import json
import re
import unicodedata
import wave
from dataclasses import dataclass
from pathlib import Path

from comum import (AMBIENTE, ARQUIVO_DE_VOZES, DEFEITO, MARGEM, MODELO_DE_VOZ, VOZES, Erro, Video, abrir_video,
                   argumentos, com_virgula, gravar, gravar_json, iniciar, ler_roteiro, modelos, mostrar, nomear_partes,
                   relogio, usar_venv)

# O ritmo da aula, em segundos. Para mudar, mexa só aqui. A velocidade da voz fica no roteiro.json.
ANTES = 0.40  # silêncio antes da primeira fala de cada parte
ENTRE = 0.25  # entre uma frase e outra
DEPOIS = 0.15  # depois da última fala da parte
NO_FINAL = 1.20  # depois da última fala do vídeo
POR_PALAVRA = 0.34  # sem áudio: cada palavra, na velocidade 0.85; sigla vale por duas
VELOCIDADES = (0.8, 1.05)  # entre estas, a voz continua natural

TAXA = 24000  # amostras por segundo, 16 bits, um canal
BYTES_POR_MS = TAXA * 2 // 1000
FRASE_DA_AMOSTRA = "O programa roda no seu computador e quebra no do colega. Vamos ver por que isso acontece."


@dataclass(frozen=True)
class Gravacao:
    """O que o leitor devolve para uma frase."""

    som: bytes  # 16 bits, um canal
    taxa: int
    fonemas: list  # (símbolo, início, fim), em segundos; espaço separa as palavras
    grupos: list[int]  # em quantos pedaços o leitor divide cada palavra da fala


@dataclass(frozen=True)
class Fala:
    """Uma frase falada. Tempos em milissegundos, contados do começo dela."""

    duracao: int
    palavras: list[tuple[int, int]]  # uma para cada palavra do `texto`
    som: bytes = b""


def ms(segundos: float) -> int:
    return round(segundos * 1000)


# ---------------------------------------------------------------------------
# Voz
# ---------------------------------------------------------------------------

@functools.lru_cache(maxsize=1)
def _kokoro():
    modelo, vozes = modelos() / MODELO_DE_VOZ, modelos() / ARQUIVO_DE_VOZES
    if not (modelo.is_file() and vozes.is_file()):
        raise Erro("Falta o modelo de voz. Rode: ambiente.py --instalar", AMBIENTE)
    try:
        from kokoro_onnx import Kokoro
    except ImportError as erro:
        raise Erro(f"A voz não está instalada direito ({erro}). Rode: ambiente.py --instalar", AMBIENTE) from None
    return Kokoro(str(modelo), str(vozes))


def gerar_voz(fala: str, voz: str, velocidade: float) -> Gravacao:
    """Só esta função conhece o Kokoro. Para usar outra voz sintética, troque só ela."""
    kokoro = _kokoro()
    try:
        amostras, taxa, tempos = kokoro.create_timed(fala, voice=voz, speed=velocidade, lang="pt-br")
    except ValueError as erro:
        raise Erro(f'A voz "{voz}" não conseguiu ler "{fala}": {erro}', DEFEITO) from None
    fonemas = [(tempo.phoneme, float(tempo.start), float(tempo.end)) for tempo in tempos]
    grupos = []
    for palavra in fala.split():
        sozinha = [(simbolo, 0, 0) for simbolo in kokoro.tokenizer.phonemize(palavra, "pt-br")]
        grupos.append(len(separar_em_grupos(sozinha)))
    return Gravacao((amostras.clip(-1, 1) * 32767).astype("<i2").tobytes(), taxa, fonemas, grupos)


def separar_em_grupos(fonemas) -> list[tuple[float, float]]:
    """Junta os sons entre um espaço e outro: (início, fim) de cada grupo. Pontuação não é som."""
    grupos, atual = [], []
    for simbolo, inicio, fim in [*fonemas, (" ", 0, 0)]:
        if not simbolo.isspace():
            if not unicodedata.category(simbolo[0]).startswith("P"):
                atual.append((inicio, fim))
        elif atual:
            grupos.append((atual[0][0], atual[-1][1]))
            atual = []
    return grupos


def pelos_fonemas(quantas: int, fonemas, grupos: list[int]) -> list[tuple[int, int]] | None:
    """O tempo de cada palavra, ou None se a contagem não bater."""
    achados = separar_em_grupos(fonemas)
    if len(grupos) != quantas or not all(grupos) or sum(grupos) != len(achados):
        return None
    tempos, i = [], 0
    for quantos in grupos:
        tempos.append((ms(achados[i][0]), ms(achados[i + quantos - 1][1])))
        i += quantos
    return tempos


def pelo_tamanho(palavras: list[str], duracao: int) -> list[tuple[int, int]]:
    """Divide a duração pela quantidade de letras."""
    total, passou, tempos = sum(map(len, palavras)), 0, []
    for palavra in palavras:
        inicio = duracao * passou // total
        passou += len(palavra)
        tempos.append((inicio, duracao * passou // total))
    return tempos


def falar(frase: dict, voz: str, velocidade: float, guardadas: Path, refazer: bool) -> tuple[Fala, bool]:
    """A frase falada e se os tempos vieram dos sons. Frase já gravada vem de `guardadas`."""
    fala = frase.get("fala") or frase["texto"]
    chave = hashlib.sha256(json.dumps([MODELO_DE_VOZ, modelos().name, fala, voz, velocidade]).encode()).hexdigest()[:16]
    arquivo, tempos = guardadas / f"{chave}.wav", guardadas / f"{chave}.json"
    if not refazer and arquivo.is_file() and tempos.is_file():
        with wave.open(str(arquivo), "rb") as aberto:
            som, taxa = aberto.readframes(aberto.getnframes()), aberto.getframerate()
        gravacao = Gravacao(som, taxa, **json.loads(tempos.read_text(encoding="utf-8")))
    else:
        gravacao = gerar_voz(fala, voz, velocidade)
        if gravacao.taxa != TAXA:
            raise Erro(f"A voz veio com {gravacao.taxa} amostras por segundo, e o vídeo usa {TAXA}.", DEFEITO)
        gravar(arquivo, em_wav(gravacao.som))
        gravar_json(tempos, {"fonemas": gravacao.fonemas, "grupos": gravacao.grupos})

    # Duração em milissegundos inteiros, com o som completado, para nada escorregar ao juntar tudo.
    duracao = -(-len(gravacao.som) // BYTES_POR_MS)
    som = gravacao.som.ljust(duracao * BYTES_POR_MS, b"\0")
    palavras = frase["texto"].split()
    medidas = pelos_fonemas(len(palavras), gravacao.fonemas, gravacao.grupos)
    if medidas is None:
        return Fala(duracao, pelo_tamanho(palavras, duracao), som), False
    return Fala(duracao, [(min(a, duracao), min(b, duracao)) for a, b in medidas], som), True


def em_wav(som: bytes) -> bytes:
    arquivo = io.BytesIO()
    with wave.open(arquivo, "wb") as aberto:
        aberto.setnchannels(1)
        aberto.setsampwidth(2)
        aberto.setframerate(TAXA)
        aberto.writeframes(som)
    return arquivo.getvalue()


# ---------------------------------------------------------------------------
# Tempos
# ---------------------------------------------------------------------------

def sem_voz(frase: dict, velocidade: float) -> Fala:
    """Tempos estimados. Sigla soletrada vale por duas palavras."""
    palavras = frase["texto"].split()
    lidas = (frase.get("fala") or "").split()
    if len(lidas) != len(palavras):
        lidas = palavras
    agora, tempos = 0, []
    for lida in lidas:
        sigla = re.fullmatch(r"[A-ZÀ-Ý]{2,}s?", re.sub(r"\W", "", lida))
        inicio, agora = agora, agora + ms(POR_PALAVRA * 0.85 / velocidade) * (2 if sigla else 1)
        tempos.append((inicio, agora))
    return Fala(agora, tempos)


def montar_narrado(roteiro: dict, falas: list[Fala], com_som: bool) -> dict:
    """O roteiro com o tempo de tudo. As partes são coladas, de 0 até o fim."""
    def em_segundos(milissegundos: int) -> float:
        return milissegundos / 1000

    agora, partes, fila = 0, [], iter(falas)
    for i, (nome, parte) in enumerate(zip(nomear_partes(roteiro["partes"]), roteiro["partes"]), 1):
        inicio, frases = agora, []
        agora += ms(ANTES)
        for j, frase in enumerate(parte["frases"], 1):
            fala = next(fila)
            agora += ms(ENTRE) if j > 1 else 0
            frases.append({
                "texto": frase["texto"],
                "fala": frase.get("fala"),
                "destaque": frase["destaque"],
                "audio": f"audio/p{i:02d}-f{j:02d}.wav" if com_som else None,
                "inicio": em_segundos(agora),
                "duracao": em_segundos(fala.duracao),
                "palavras": [
                    {"texto": palavra, "inicio": em_segundos(agora + de), "fim": em_segundos(agora + ate)}
                    for palavra, (de, ate) in zip(frase["texto"].split(), fala.palavras)
                ],
            })
            agora += fala.duracao
        agora += ms(NO_FINAL if i == len(roteiro["partes"]) else DEPOIS)
        partes.append({
            "id": nome,
            **{campo: parte[campo] for campo in ("tipo", "titulo", "cena")},
            "inicio": em_segundos(inicio),
            "fim": em_segundos(agora),
            "frases": frases,
        })
    return {
        **{campo: roteiro[campo] for campo in ("tema", "estilo", "formato", "voz", "velocidade", "duracao_alvo")},
        "audio": "audio/aula.wav" if com_som else None,
        "duracao": em_segundos(agora),
        "partes": partes,
    }


def todas_as_frases(roteiro: dict) -> list[dict]:
    return [frase for parte in roteiro["partes"] for frase in parte["frases"]]


def duracao_estimada(roteiro: dict) -> float:
    falas = [sem_voz(frase, roteiro["velocidade"]) for frase in todas_as_frases(roteiro)]
    return montar_narrado(roteiro, falas, com_som=False)["duracao"]


# ---------------------------------------------------------------------------
# Comandos
# ---------------------------------------------------------------------------

def narrar(video: Video, sem_audio: bool, refazer: bool) -> None:
    roteiro = ler_roteiro(video)
    falas, pelo_olho = [], []
    for i, parte in enumerate(roteiro["partes"], 1):
        for j, frase in enumerate(parte["frases"], 1):
            if sem_audio:
                falas.append(sem_voz(frase, roteiro["velocidade"]))
                continue
            fala, medida = falar(frase, roteiro["voz"], roteiro["velocidade"], video.saida / "voz", refazer)
            falas.append(fala)
            if not medida:
                pelo_olho.append(f"parte {i}, frase {j}")
        if not sem_audio:
            print(f"Parte {i} de {len(roteiro['partes'])} falada.")

    narrado = montar_narrado(roteiro, falas, com_som=not sem_audio)
    if not sem_audio:
        gravar_sons(video.publico, narrado, falas)
    gravar_json(video.narrado, narrado)
    if pelo_olho:
        print(f"Aviso: o tempo das palavras foi estimado em {'; '.join(pelo_olho)}: os sons não bateram com o texto. "
              "Confira a legenda ali.")
    resumir(video, narrado, falas, sem_audio)


def gravar_sons(publico: Path, narrado: dict, falas: list[Fala]) -> None:
    aula = bytearray(ms(narrado["duracao"]) * BYTES_POR_MS)
    frases = [frase for parte in narrado["partes"] for frase in parte["frases"]]
    for frase, fala in zip(frases, falas):
        gravar(publico / frase["audio"], em_wav(fala.som))
        comeco = ms(frase["inicio"]) * BYTES_POR_MS
        aula[comeco:comeco + len(fala.som)] = fala.som
    gravar(publico / narrado["audio"], em_wav(bytes(aula)))
    usados = {frase["audio"] for frase in frases}
    for sobra in (publico / "audio").glob("p[0-9][0-9]-f[0-9][0-9].wav"):  # de um roteiro mais comprido
        if f"audio/{sobra.name}" not in usados:
            sobra.unlink()


def resumir(video: Video, narrado: dict, falas: list[Fala], sem_audio: bool) -> None:
    duracao, alvo, velocidade = narrado["duracao"], narrado["duracao_alvo"], narrado["velocidade"]
    palavras = sum(len(fala.palavras) for fala in falas)
    print(f"{'Tempos estimados' if sem_audio else 'Narração pronta'}: {relogio(duracao)} para uma meta de {alvo} s. "
          f"{palavras} palavras, {round(palavras / duracao * 60)} por minuto. Gravado em {mostrar(video.narrado)}")
    if abs(duracao - alvo) <= alvo * MARGEM or sem_audio:
        return
    # A pausa não muda com a velocidade; só a fala muda.
    falado = sum(fala.duracao for fala in falas) / 1000
    pausas = duracao - falado
    ideal = velocidade * falado / max(alvo - pausas, 0.1)
    escolhida = round(min(max(ideal, VELOCIDADES[0]), VELOCIDADES[1]), 2)
    prevista = pausas + falado * velocidade / escolhida
    print(f"Aviso: a duração ficou {com_virgula(abs(duracao / alvo - 1) * 100, 0)}% "
          f"{'acima' if duracao > alvo else 'abaixo'} da meta, e o limite é 15%.")
    if abs(prevista - alvo) <= alvo * MARGEM and escolhida != velocidade:
        print(f"Troque `velocidade` no roteiro.json para {escolhida} (daria uns {com_virgula(prevista, 0)} s) "
              "e rode de novo.")
    else:
        print("Só a velocidade não resolve: o texto precisa mudar, e isso pede nova aprovação da pessoa.")


def gravar_amostras(destino: Path, frase: str) -> None:
    for voz in VOZES:
        gravar(destino / f"{voz}.wav", em_wav(gerar_voz(frase, voz, 0.85).som))
        print(f"Amostra pronta: {mostrar(destino / f'{voz}.wav')}")


def principal() -> int | None:
    leitor = argumentos("Gera a voz e os tempos do vídeo.")
    leitor.add_argument("pasta", nargs="?", metavar="<pasta>", help="videos/<tema>, já com projeto/")
    leitor.add_argument("--sem-audio", action="store_true", help="só os tempos, estimados, sem gerar voz")
    leitor.add_argument("--refazer", action="store_true", help="gera de novo até as frases que não mudaram")
    leitor.add_argument("--amostras", metavar="<destino>", help="grava um WAV de cada voz nessa pasta")
    leitor.add_argument("--frase", default=FRASE_DA_AMOSTRA, help="com --amostras: o que as vozes dizem")
    opcoes = leitor.parse_args()
    if bool(opcoes.pasta) == bool(opcoes.amostras):
        leitor.error("informe a <pasta> do vídeo ou --amostras <destino>")

    if opcoes.amostras:
        usar_venv()
        return gravar_amostras(Path(opcoes.amostras).expanduser().resolve(), opcoes.frase)
    video = abrir_video(opcoes.pasta, com_projeto=True)
    if not opcoes.sem_audio:
        usar_venv()
    return narrar(video, opcoes.sem_audio, opcoes.refazer)


if __name__ == "__main__":
    iniciar(principal)
