import os
import unittest
import wave

from apoio import Teste, frase, ler, roteiro_pequeno

import comum
import narrar
import preparar


def fonemas(texto: str, cada: float = 0.05, comeco: float = 0.0) -> list:
    """Um som a cada `cada` segundos, para cada letra de `texto`. O espaço também dura."""
    return [(letra, round(comeco + i * cada, 3), round(comeco + (i + 1) * cada, 3)) for i, letra in enumerate(texto)]


class VozFalsa:
    """Um leitor em que cada letra é um som de 50 ms, e hífen vira espaço, como no de verdade."""

    def __init__(self):
        self.pedidos = []
        self.trocas = {}  # como certas palavras soam dentro da frase

    def __call__(self, fala, voz, velocidade):
        self.pedidos.append((fala, voz, velocidade))
        lida = " ".join(self.trocas.get(palavra, palavra) for palavra in fala.split()).replace("-", " ")
        som = b"\x01\x02" * round(len(lida) * 0.05 * narrar.TAXA + 7)  # não cai num milissegundo inteiro
        return narrar.Gravacao(som, narrar.TAXA, fonemas(lida), [len(p.split("-")) for p in fala.split()])


class SemAudio(Teste):
    def test_tempos_colados_e_no_formato_combinado(self):
        video = self.criar_video(narrado=False)
        texto = self.rodar_script("narrar.py", video.pasta, "--sem-audio", AULA_VIDEO_NO_VENV="")
        self.assertIn("Tempos estimados: 0:10,4 para uma meta de 10 s. 22 palavras", texto)
        narrado = ler(video.narrado)
        self.assertEqual(list(narrado), ["tema", "estilo", "formato", "voz", "velocidade", "duracao_alvo", "audio",
                                         "duracao", "partes"])
        self.assertIsNone(narrado["audio"])
        self.assertEqual(narrado["duracao"], 10.43)
        self.assertEqual([(p["id"], p["inicio"], p["fim"]) for p in narrado["partes"]],
                         [("gancho", 0.0, 2.25), ("bloco", 2.25, 7.13), ("recapitulacao", 7.13, 10.43)])
        primeira, segunda = narrado["partes"][1]["frases"]
        self.assertEqual((primeira["inicio"], primeira["duracao"]), (2.65, 2.38))
        self.assertEqual(segunda["inicio"], 5.28)  # 2.65 + 2.38 + 0.25 de pausa
        self.assertEqual(primeira["palavras"][1], {"texto": "chão", "inicio": 2.99, "fim": 3.33})
        self.assertEqual(list(primeira), ["texto", "fala", "destaque", "audio", "inicio", "duracao", "palavras"])
        self.assertFalse(video.publico.exists())
        self.assertTrue(comum.mesmo_roteiro(ler(video.roteiro), narrado))

    def test_sigla_vale_por_duas(self):
        def tempos(texto, fala=None):
            return [fim - inicio for inicio, fim in narrar.sem_voz(frase(texto, fala=fala), 0.85).palavras]

        self.assertEqual(tempos("A API, os SSDs e o E."), [340, 680, 340, 680, 340, 340, 340])
        self.assertEqual(tempos("A RAM apaga.", "A rã apaga."), [340, 340, 340])
        self.assertEqual(tempos("A RAM apaga.", "A rã apaga tudo."), [340, 680, 340])

    def test_estimativa_segue_a_velocidade(self):
        roteiro = roteiro_pequeno()
        lenta = narrar.duracao_estimada(roteiro)
        roteiro["velocidade"] = 1.0
        self.assertLess(narrar.duracao_estimada(roteiro), lenta)


class TempoDasPalavras(unittest.TestCase):
    def test_uma_palavra_por_grupo(self):
        tempos = narrar.pelos_fonemas(3, fonemas("ab cde, f."), [1, 1, 1])
        self.assertEqual(tempos, [(0, 100), (150, 300), (400, 450)])  # a pontuação fica de fora

    def test_hifen_rende_dois_grupos(self):
        tempos = narrar.pelos_fonemas(3, fonemas("o gi rab bom"), [1, 2, 1])
        self.assertEqual(tempos, [(0, 50), (100, 400), (450, 600)])

    def test_contagem_diferente(self):
        self.assertIsNone(narrar.pelos_fonemas(3, fonemas("ab cd"), [1, 1, 1]))
        self.assertIsNone(narrar.pelos_fonemas(2, fonemas("ab cd ef"), [1, 1, 1]))  # `fala` com palavra a mais
        self.assertIsNone(narrar.pelos_fonemas(2, fonemas("ab"), [1, 0]))
        self.assertIsNone(narrar.pelos_fonemas(1, [], [1]))  # modelo que não informa os tempos

    def test_nasal_faz_parte_do_som(self):
        self.assertEqual(narrar.pelos_fonemas(1, fonemas("pɐ\u0303ʊ\u0303."), [1]), [(0, 250)])

    def test_pelo_tamanho(self):
        self.assertEqual(narrar.pelo_tamanho(["um", "dois", "três"], 1000), [(0, 200), (200, 600), (600, 1000)])


class ComAudio(Teste):
    def setUp(self):
        super().setUp()
        self.voz = VozFalsa()
        self.trocar(narrar, "gerar_voz", self.voz)

    def narrar(self, *argumentos, **outros):
        return self.rodar(narrar, self.video.pasta, *argumentos, **outros)

    def duracao(self, caminho):
        with wave.open(str(caminho), "rb") as som:
            self.assertEqual((som.getnchannels(), som.getsampwidth(), som.getframerate()), (1, 2, 24000))
            return som.getnframes() / 24000, som.readframes(som.getnframes())

    def test_som_e_tempos_batem(self):
        roteiro = roteiro_pequeno()
        roteiro["partes"][0]["frases"][0]["fala"] = "A cai-xa quebra no chão."
        self.video = self.criar_video(roteiro, narrado=False)
        texto = self.narrar()
        self.assertIn("Narração pronta", texto)
        self.assertNotIn("Aviso: o tempo das palavras", texto)
        narrado = ler(self.video.narrado)
        audio = self.video.publico / "audio"
        self.assertEqual({p.name for p in audio.iterdir()},
                         {"aula.wav", "p01-f01.wav", "p02-f01.wav", "p02-f02.wav", "p03-f01.wav"})
        self.assertEqual((narrado["audio"], narrado["partes"][1]["frases"][1]["audio"]),
                         ("audio/aula.wav", "audio/p02-f02.wav"))

        duracao, aula = self.duracao(audio / "aula.wav")
        self.assertEqual(duracao, narrado["duracao"])
        for parte in narrado["partes"]:
            for dita in parte["frases"]:
                segundos, som = self.duracao(self.video.publico / dita["audio"])
                self.assertEqual(segundos, dita["duracao"])
                comeco = round(dita["inicio"] * 24000) * 2
                self.assertEqual(aula[comeco:comeco + len(som)], som)
                self.assertEqual(aula[comeco - 200:comeco], b"\0" * 200)
                self.assertEqual([p["texto"] for p in dita["palavras"]], dita["texto"].split())
        primeira = narrado["partes"][0]["frases"][0]
        self.assertEqual(primeira["palavras"][1], {"texto": "caixa", "inicio": 0.5, "fim": 0.8})

    def test_aproveita_frases_ja_faladas(self):
        self.video = self.criar_video(narrado=False)
        self.narrar()
        self.assertEqual(len(self.voz.pedidos), 4)
        roteiro = roteiro_pequeno()
        roteiro["partes"][2]["frases"][0]["fala"] = "Toda ação tem sua reação."
        comum.gravar_json(self.video.roteiro, roteiro)
        primeiro = self.video.narrado.read_bytes()
        self.narrar()
        self.assertEqual(self.voz.pedidos[4:], [("Toda ação tem sua reação.", "pm_alex", 0.85)])
        self.assertNotEqual(self.video.narrado.read_bytes(), primeiro)
        self.narrar("--refazer")
        self.assertEqual(len(self.voz.pedidos), 9)

    def test_roteiro_menor_nao_deixa_audio_velho(self):
        self.video = self.criar_video(narrado=False)
        self.narrar()
        roteiro = roteiro_pequeno()
        del roteiro["partes"][1]["frases"][1]
        comum.gravar_json(self.video.roteiro, roteiro)
        (self.video.publico / "audio" / "vinheta.wav").write_bytes(b"da pessoa")
        self.narrar()
        self.assertEqual({p.name for p in (self.video.publico / "audio").iterdir()},
                         {"aula.wav", "vinheta.wav", "p01-f01.wav", "p02-f01.wav", "p03-f01.wav"})

    def test_contagem_que_nao_bate_estima_e_avisa(self):
        self.video = self.criar_video(narrado=False)
        self.voz.trocas = {"força": "for ça"}
        self.assertIn("foi estimado em parte 2, frase 2:", self.narrar())
        dita = ler(self.video.narrado)["partes"][1]["frases"][1]
        self.assertEqual(len(dita["palavras"]), 5)
        self.assertAlmostEqual(dita["palavras"][-1]["fim"], dita["inicio"] + dita["duracao"])

    def test_fora_da_meta_sugere_velocidade(self):
        roteiro = roteiro_pequeno()
        roteiro["duracao_alvo"] = 7
        self.video = self.criar_video(roteiro, narrado=False)
        texto = self.narrar()
        self.assertRegex(texto, r"a duração ficou \d+% acima da meta")
        self.assertRegex(texto, r"Troque `velocidade` no roteiro\.json para (0\.9\d?|1\.0\d?) ")
        roteiro["duracao_alvo"] = 60
        comum.gravar_json(self.video.roteiro, roteiro)
        self.assertIn("pede nova aprovação", self.narrar())

    def test_amostras(self):
        texto = self.rodar(narrar, "--amostras", "vozes", "--frase", "Um teste.")
        self.assertEqual(sorted(p.name for p in (self.trabalho / "vozes").iterdir()),
                         ["pf_dora.wav", "pm_alex.wav", "pm_santa.wav"])
        self.assertEqual(self.voz.pedidos[0], ("Um teste.", "pf_dora", 0.85))
        self.assertIn("vozes/pm_santa.wav", texto)


class Ambiente(Teste):
    def test_sem_voz_instalada(self):
        video = self.criar_video(narrado=False)
        os.environ.pop("AULA_VIDEO_NO_VENV")
        self.addCleanup(os.environ.__setitem__, "AULA_VIDEO_NO_VENV", "1")
        self.assertIn("ambiente.py --instalar", self.rodar(narrar, video.pasta, codigo=4))
        os.environ["AULA_VIDEO_NO_VENV"] = "1"
        self.assertIn("Falta o modelo de voz", self.rodar(narrar, video.pasta, codigo=4))
        self.assertFalse(video.narrado.exists())

    def test_sem_projeto(self):
        pasta = self.trabalho / "videos" / "x"
        comum.gravar_json(pasta / "roteiro.json", roteiro_pequeno())
        self.assertIn("Rode antes: preparar.py videos/x", self.rodar(narrar, pasta, "--sem-audio", codigo=2))
        self.assertEqual(preparar.nome_da_pasta("x"), "x")


if __name__ == "__main__":
    unittest.main()
