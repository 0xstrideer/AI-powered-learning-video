import json
import os
import sys
import unittest

from apoio import FALSOS, TEM_PILLOW, Teste, ler

import comum
import conferir
import renderizar

FICHA = """Input #0, mov,mp4,m4a,3gp,3g2,mj2, from 'aula.mp4':
  Metadata:
    major_brand     : isom
  Duration: 00:01:29.53, start: 0.000000, bitrate: 1099 kb/s
  Stream #0:0[0x1](und): Video: h264 (High) (avc1 / 0x31637661), yuv420p(tv, bt709, progressive), 1080x1920, 962 kb/s, 30 fps, 30 tbr, 15360 tbn (default)
  Stream #0:1[0x2](und): Audio: aac (LC) (mp4a / 0x6134706D), 48000 Hz, mono, fltp, 129 kb/s (default)
At least one output file must be specified
"""

MEDIDAS = """[blackdetect @ 000001] black_start:0 black_end:0.0333333 black_duration:0.0333333
[freezedetect @ 000002] lavfi.freezedetect.freeze_start: 12.5
[freezedetect @ 000002] lavfi.freezedetect.freeze_duration: 3.1
[freezedetect @ 000002] lavfi.freezedetect.freeze_end: 15.6
[freezedetect @ 000002] lavfi.freezedetect.freeze_start: 87.2
[Parsed_volumedetect_0 @ 000003] n_samples: 4297440
[Parsed_volumedetect_0 @ 000003] mean_volume: -18.4 dB
[Parsed_volumedetect_0 @ 000003] max_volume: -1.5 dB
"""


class Leitura(unittest.TestCase):
    def test_ficha(self):
        self.assertEqual(conferir.ler_ficha(FICHA),
                         {"duracao": 89.53, "largura": 1080, "altura": 1920, "tem_som": True})
        with self.assertRaises(comum.Erro):
            conferir.ler_ficha("aula.mp4: Invalid data found when processing input")

    def test_medidas(self):
        self.assertEqual(conferir.ler_medidas(MEDIDAS, 89.53), {
            "quadros_pretos": [[0.0, 0.0333333]],
            "imagem_parada": [[12.5, 15.6], [87.2, 89.53]],  # a última vai até o fim, e o ffmpeg não diz
            "som": {"medio": -18.4, "maximo": -1.5},
        })
        self.assertEqual(conferir.ler_medidas("", 10), {"quadros_pretos": [], "imagem_parada": [], "som": None})


class Defeitos(unittest.TestCase):
    NARRADO = {"duracao": 89.5, "duracao_alvo": 90, "audio": "audio/aula.wav",
               "partes": [{"id": "gancho", "inicio": 0.0}, {"id": "bloco-1", "inicio": 8.0}]}
    BOAS = {"duracao": 89.53, "largura": 1080, "altura": 1920, "quadros_pretos": [], "imagem_parada": [],
            "som": {"medio": -18.4, "maximo": -1.5}, "diferenca_de_cor": 0.9}

    def achar(self, narrado=None, **medidas):
        return conferir.achar_defeitos({**self.BOAS, **medidas}, {**self.NARRADO, **(narrado or {})})

    def test_video_bom(self):
        self.assertEqual(self.achar(), [])
        self.assertEqual(self.achar(diferenca_de_cor=None), [])
        self.assertEqual(self.achar({"audio": None}, som=None), [])

    def test_cada_defeito(self):
        for texto, defeitos in {
            "540x960": self.achar(largura=540, altura=960),
            "versão antiga": self.achar(duracao=88.9),
            "fora dos 15%": self.achar({"duracao": 104}, duracao=104),
            "sem som": self.achar(som=None),
            "baixo demais": self.achar(som={"medio": -91.0, "maximo": -91.0}),
            "Tela preta de 0:00,0 a 0:00,1 (gancho)": self.achar(quadros_pretos=[[0.0, 0.1]]),
            "Imagem parada de 0:12,5 a 0:15,6 (bloco-1)": self.achar(imagem_parada=[[12.5, 15.6]]),
            "cores do MP4": self.achar(diferenca_de_cor=3.4),
        }.items():
            with self.subTest(texto):
                self.assertEqual(len(defeitos), 1)
                self.assertIn(texto, defeitos[0])


@unittest.skipUnless(TEM_PILLOW, "precisa do Pillow")
class Completo(Teste):
    def setUp(self):
        super().setUp()
        self.trocar(conferir, "achar_ffmpeg", lambda: [sys.executable, str(FALSOS / "ffmpeg.py")])
        self.addCleanup(os.environ.pop, "FFMPEG_FALSO", None)
        self.video = self.criar_video()
        self.video.mp4.write_bytes(b"0" * 1234)
        narrado = ler(self.video.narrado)
        quadros = renderizar.quadros_da_aula(self.video, narrado, ler(self.video.desempenho))
        self.momentos = comum.momentos(narrado, 30)
        for momento in self.momentos:
            self.guardar(quadros[momento.parte][momento.quadro], (60, 60, 60))

    def guardar(self, arquivo, cor):
        from PIL import Image

        arquivo.parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGB", (8, 8), cor).save(arquivo, "JPEG")

    def conferir(self, *argumentos, codigo=0, **modo):
        ficha = FICHA.replace("00:01:29.53", "00:00:10.43").replace("Audio: ", "Data: ")
        os.environ["FFMPEG_FALSO"] = json.dumps({"ficha": ficha, **modo})
        return self.rodar(conferir, self.video.pasta, *argumentos, codigo=codigo)

    def test_sem_defeito(self):
        texto = self.conferir()
        self.assertIn("Nenhum defeito nas medidas. Falta olhar cada folha.", texto)
        self.assertIn("videos/ação e reação/conferencia/folha-01.jpg", texto)
        relatorio = ler(self.video.conferencia / "relatorio.json")
        self.assertEqual((relatorio["bytes"], relatorio["duracao_alvo"], relatorio["defeitos"], relatorio["folhas"]),
                         (1234, 10, [], ["folha-01.jpg"]))
        self.assertLess(relatorio["diferenca_de_cor"], 1.5)
        self.assertEqual([p.name for p in sorted((self.video.conferencia / "quadros").iterdir())],
                         [f"{momento.quadro:05d}.jpg" for momento in self.momentos])
        self.assertEqual([p.name for p in self.video.saida.iterdir()], ["quadros"])

    def test_com_defeito(self):
        texto = self.conferir(medidas=MEDIDAS.replace("87.2", "7.2"), cor=[80, 60, 60], codigo=1)
        self.assertIn("Tela preta de 0:00,0 a 0:00,0 (gancho)", texto)
        self.assertIn("As cores do MP4 não batem", texto)
        self.assertEqual(len(ler(self.video.conferencia / "relatorio.json")["defeitos"]), 4)

    def test_quadros_a_mais(self):
        self.conferir("--a-cada", "2.5")
        nomes = {p.stem for p in (self.video.conferencia / "quadros").iterdir()}
        self.assertEqual(nomes, {"00000", "00075", "00150", "00225", "00300"} | {f"{m.quadro:05d}" for m in self.momentos})
        self.assertIn("maior que zero", self.conferir("--a-cada", "0", codigo=2))

    def test_sem_mp4(self):
        self.video.mp4.unlink()
        self.assertIn('Rode antes: renderizar.py "videos/ação e reação"', self.conferir(codigo=2))


if __name__ == "__main__":
    unittest.main()
