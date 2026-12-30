import json
import os
import re
import shutil
import sys
import time
import unittest
from pathlib import Path

from apoio import DESEMPENHO, FALSOS, TEM_PILLOW, NaHora, Teste, ler, roteiro_pequeno

import comum
import narrar
import processos
import renderizar


FPS = 5  # poucos arquivos, testes rápidos


class ComVideo(Teste):
    """Um vídeo narrado, com o Remotion e o ffmpeg de mentira."""

    def setUp(self):
        super().setUp()
        self.trocar(renderizar, "Processo", NaHora)
        self.trocar(renderizar, "PAUSA", 0)
        self.trocar(renderizar, "achar_node", lambda: [sys.executable])
        self.trocar(renderizar, "achar_ffmpeg", lambda: [sys.executable, str(FALSOS / "ffmpeg.py")])
        self.video = self.criar_video()
        comum.gravar_json(self.video.desempenho, {**DESEMPENHO, "fps": FPS})
        cli = self.video.projeto / "node_modules" / "@remotion" / "cli" / "remotion-cli.js"
        cli.parent.mkdir(parents=True)
        shutil.copy(FALSOS / "remotion.py", cli)
        self.fontes(**{"src/cenas/bloco.tsx": "// bloco", "src/cenas/gancho.tsx": "// gancho"})
        comum.gravar_json(comum.cache() / "ambiente.json",
                          {"navegador": sys.executable, "modo": "headless-shell", "gl": "swangle"})
        self.addCleanup(os.environ.pop, "FFMPEG_FALSO", None)

    def processos_de_verdade(self):
        self.trocar(renderizar, "Processo", processos.Processo)
        self.trocar(renderizar, "PAUSA", 0.05)

    def fontes(self, **arquivos):
        for caminho, texto in arquivos.items():
            comum.gravar(self.video.projeto / caminho, texto)

    def modo(self, **modo):
        comum.gravar_json(self.video.projeto / "modo.json", modo)

    def renderizar(self, *argumentos, codigo=0):
        return self.rodar(renderizar, self.video.pasta, *argumentos, codigo=codigo)

    def chamadas(self, pasta="") -> list:
        """As chamadas desde a última consulta."""
        arquivo = self.video.projeto / pasta / "chamadas.jsonl"
        if not arquivo.exists():
            return []
        linhas = [json.loads(linha) for linha in arquivo.read_text(encoding="utf-8").splitlines()]
        arquivo.unlink()
        return linhas

    def desenhados(self) -> list[int]:
        """Os quadros pedidos ao Remotion desde a última consulta."""
        quadros = []
        for chamada in self.chamadas():
            for opcao in chamada:
                if opcao.startswith("--frames="):
                    for faixa in opcao[9:].split(","):
                        de, ate = map(int, faixa.split("-"))
                        quadros += range(de, ate + 1)
        return sorted(quadros)

    def partes(self):
        narrado = ler(self.video.narrado)
        return {p["id"]: range(comum.quadro(p["inicio"], FPS), comum.quadro(p["fim"], FPS)) for p in narrado["partes"]}

    def pastas(self) -> dict[str, str]:
        return renderizar.pastas_dos_quadros(self.video, ler(self.video.narrado), ler(self.video.desempenho))


class Video(ComVideo):
    def test_do_comeco_ao_fim(self):
        self.processos_de_verdade()
        texto = self.renderizar()
        total = comum.quadro(ler(self.video.narrado)["duracao"], FPS)
        self.assertEqual(self.desenhados(), list(range(total)))
        montagem, = self.chamadas("saida/montagem")
        self.assertEqual(montagem["quadros"], list(range(total)))
        self.assertNotIn("-i som", " ".join(montagem["argumentos"]))
        self.assertTrue(self.video.mp4.is_file())
        self.assertIn("Vídeo pronto: videos/ação e reação/aula.mp4", texto)
        self.assertIn('conferir.py "videos/ação e reação"', texto)
        self.assertEqual(list((self.video.saida / "lotes").iterdir()), [])

        self.assertIn("já está em dia", self.renderizar())
        self.assertEqual((self.desenhados(), self.chamadas("saida/montagem")), ([], []))

    def test_comando_do_remotion(self):
        self.renderizar()
        pacote, *lotes = self.chamadas()
        self.assertEqual(pacote[:2], ["bundle", "src/index.ts"])
        self.assertEqual(len(lotes), 4)
        for lote in lotes:
            self.assertEqual(lote[:3], ["render", str(self.video.saida / "pacote"), "Aula"])
            self.assertLessEqual({"--sequence", "--image-format=jpeg", "--jpeg-quality=92", "--concurrency=1",
                                  "--gl=swangle", "--chrome-mode=headless-shell",
                                  f"--browser-executable={sys.executable}"}, set(lote))
            self.assertFalse([opcao for opcao in lote if opcao.startswith("--scale")])

    def test_quadro_faltando_e_jpeg_cortado_sao_refeitos(self):
        self.modo(cortar=[5, 33], pular=[7])
        self.renderizar()
        desenhados = self.desenhados()
        self.assertEqual(sorted(n for n in set(desenhados) if desenhados.count(n) == 2), [5, 7, 33])
        montagem, = self.chamadas("saida/montagem")
        self.assertEqual(montagem["quadros"], sorted(set(desenhados)))

    def test_quadro_estragado_depois_de_guardado(self):
        self.renderizar("--partes", "gancho")
        self.desenhados()
        pasta = self.video.saida / "quadros" / self.pastas()["gancho"]
        (pasta / "00003.jpeg").write_bytes(b"\xff\xd8 cortado")
        (pasta / "00004.jpeg").write_bytes(b"")
        self.renderizar("--partes", "gancho")
        self.assertEqual(self.desenhados(), [3, 4])

    def test_cena_quebrada_mostra_o_erro_e_guarda_o_resto(self):
        self.modo(quebrar=[40])
        texto = self.renderizar(codigo=1)
        self.assertIn("a cena quebrou no quadro 40", texto)
        self.assertIn("quebrou", (self.video.saida / "erro.txt").read_text(encoding="utf-8"))
        self.assertFalse(self.video.mp4.exists())
        self.modo()
        self.desenhados()
        self.renderizar()
        self.assertNotIn(0, self.desenhados())

    def test_tempo_esgotado_encerra_tudo_e_continua_depois(self):
        self.processos_de_verdade()
        self.modo(travar=[20])
        comeco = time.monotonic()
        texto = self.renderizar("--tempo-maximo", "3", codigo=3)
        self.assertLess(time.monotonic() - comeco, 12)
        self.assertRegex(texto, r"O tempo acabou: \d+ de \d+ quadros")
        self.assertIn('rode: renderizar.py "videos/ação e reação"', texto)
        self.assertNotIn("Erro:", texto)

        vivo = self.video.projeto / "vivo.txt"
        self.assertTrue(vivo.exists(), "o navegador de mentira nem chegou a abrir")
        antes = vivo.stat().st_size
        time.sleep(0.4)
        self.assertEqual(vivo.stat().st_size, antes, "o navegador de mentira continuou rodando")

        self.modo()
        self.desenhados()
        self.renderizar()
        continuou = self.desenhados()
        self.assertNotIn(0, continuou)
        self.assertNotIn(20, continuou)
        self.assertIn(21, continuou)
        self.assertTrue(self.video.mp4.is_file())

    def test_aproveita_o_que_sobrou_de_uma_execucao_morta(self):
        self.renderizar("--partes", "gancho")
        guardada = self.video.saida / "quadros" / self.pastas()["gancho"]
        lote = self.video.saida / "lotes" / "lote-antigo"
        (lote / "quadros").mkdir(parents=True)
        (guardada / "00002.jpeg").rename(lote / "quadros" / "element-002.jpeg")
        (guardada / "00003.jpeg").rename(lote / "quadros" / "element-003.jpeg")
        inteiro = (lote / "quadros" / "element-003.jpeg").read_bytes()
        (lote / "quadros" / "element-003.jpeg").write_bytes(inteiro[:-9])
        comum.gravar_json(lote / "destinos.json",
                          {str(n): f"quadros/{guardada.name}/{n:05d}.jpeg" for n in (2, 3)})
        self.desenhados()
        self.renderizar("--partes", "gancho")
        self.assertEqual(self.desenhados(), [3])
        self.assertFalse(lote.exists())

    def test_partes(self):
        texto = self.renderizar("--partes", "bloco")
        self.assertEqual(self.desenhados(), list(self.partes()["bloco"]))
        self.assertIn("ainda faltam gancho, recapitulacao", texto)
        self.assertFalse(self.video.mp4.exists())
        self.renderizar()
        self.assertFalse(set(self.partes()["bloco"]) & set(self.desenhados()))
        self.assertTrue(self.video.mp4.is_file())

        self.fontes(**{"src/cenas/gancho.tsx": "// gancho novo"})
        texto = self.renderizar("--partes", "gancho")  # a mudança também mexe no começo da parte seguinte
        self.assertIn("ainda faltam bloco", texto)
        self.assertIn("As que existem: gancho, bloco, recapitulacao.",
                      self.renderizar("--partes", "gancho,bloco-9", codigo=2))

    def test_tudo_desenha_de_novo(self):
        self.renderizar("--partes", "gancho")
        self.desenhados()
        self.renderizar("--partes", "gancho", "--tudo")
        self.assertEqual(self.desenhados(), list(self.partes()["gancho"]))

    def test_apaga_quadros_antigos_so_depois_do_mp4(self):
        self.renderizar()
        antigas = self.pastas()
        self.fontes(**{"src/cenas/objeto.tsx": "// outro objeto"})
        self.renderizar("--partes", "gancho")
        guardadas = {pasta.name for pasta in (self.video.saida / "quadros").iterdir()}
        self.assertLessEqual(set(antigas.values()), guardadas)
        self.renderizar()
        guardadas = {pasta.name for pasta in (self.video.saida / "quadros").iterdir()}
        self.assertEqual(guardadas, set(self.pastas().values()))

    def test_duas_execucoes_ao_mesmo_tempo(self):
        with comum.trava(self.video.saida / "renderizar.trava", ""):
            self.assertIn("já está sendo gerado", self.renderizar(codigo=3))

    def test_narrado_de_outro_roteiro(self):
        roteiro = roteiro_pequeno()
        roteiro["partes"][0]["frases"][0]["texto"] = "A caixa quebra na mesa."
        comum.gravar_json(self.video.roteiro, roteiro)
        self.assertIn("mudou depois da narração", self.renderizar(codigo=2))
        self.video.narrado.unlink()
        self.assertIn('Rode: narrar.py "videos/ação e reação"', self.renderizar(codigo=2))

    def test_ambiente_incompleto(self):
        shutil.rmtree(self.video.projeto / "node_modules")
        self.assertIn("ambiente.py --instalar", self.renderizar(codigo=4))
        self.setUp()
        (comum.cache() / "ambiente.json").unlink()
        self.assertIn("navegador", self.renderizar(codigo=4))

    def test_simular_nao_abre_nem_grava_nada(self):
        shutil.rmtree(self.video.projeto / "node_modules")
        (comum.cache() / "ambiente.json").unlink()
        texto = self.rodar_script("renderizar.py", self.video.pasta, "--simular", AULA_VIDEO_NO_VENV="")
        self.assertIn("lotes, 4 por vez", texto)
        self.assertIn("--frames=0-", texto)
        self.assertIn("image2pipe", texto)
        self.assertFalse(self.video.saida.exists())
        self.assertNotIn("image2pipe", self.rodar_script("renderizar.py", self.video.pasta, "--simular", "--previa"))


class Mp4(ComVideo):
    def test_passou_do_tamanho_monta_em_duas_passadas(self):
        os.environ["FFMPEG_FALSO"] = '{"tamanho": 16000001}'
        self.assertIn("duas passadas", self.renderizar())
        fixa, primeira, segunda = self.chamadas("saida/montagem")
        duracao = ler(self.video.narrado)["duracao"]
        taxa = int(16_000_000 * 8 * 0.96 / duracao)
        self.assertIn("-crf 18", " ".join(fixa["argumentos"]))
        self.assertIn(f"-b:v {taxa} -pass 1", " ".join(primeira["argumentos"]))
        self.assertEqual(primeira["argumentos"][-4:], ["-an", "-f", "null", "-"])
        self.assertIn(f"-b:v {taxa} -pass 2", " ".join(segunda["argumentos"]))
        self.assertEqual(self.video.mp4.stat().st_size, 1000)

    def test_som_entra_pelo_ffmpeg(self):
        narrado = ler(self.video.narrado)
        narrado["audio"] = "audio/aula.wav"
        comum.gravar_json(self.video.narrado, narrado)
        self.assertIn("Rode: narrar.py", self.renderizar(codigo=2))
        comum.gravar(self.video.publico / "audio" / "aula.wav", narrar.em_wav(b"\0\0" * 100))
        self.renderizar()
        self.assertEqual(self.desenhados().count(0), 1)
        opcoes = " ".join(self.chamadas("saida/montagem")[0]["argumentos"])
        self.assertIn(str(self.video.publico / "audio" / "aula.wav"), opcoes)
        for trecho in (f"-framerate {FPS} -i -", "loudnorm=I=-16:TP=-1.5", "-c:a aac -b:a 192k -ar 48000",
                       "in_color_matrix=bt601:out_range=tv:out_color_matrix=bt709", "-movflags +faststart"):
            self.assertIn(trecho, opcoes)

    def test_ffmpeg_com_defeito_nao_troca_o_mp4(self):
        self.video.mp4.write_bytes(b"o anterior")
        os.environ["FFMPEG_FALSO"] = '{"quebrar": true}'
        self.assertIn("Conversion failed!", self.renderizar(codigo=1))
        self.assertEqual(self.video.mp4.read_bytes(), b"o anterior")

    def test_tempo_esgotado_na_montagem(self):
        self.renderizar()
        self.desenhados()
        self.video.mp4.unlink()
        self.processos_de_verdade()
        os.environ["FFMPEG_FALSO"] = '{"travar": true}'
        self.assertIn("rode de novo", self.renderizar("--tempo-maximo", "1", codigo=3))
        os.environ["FFMPEG_FALSO"] = "{}"
        self.renderizar()
        self.assertEqual(self.desenhados(), [])


class Chaves(ComVideo):
    def mudaram(self, antes) -> list[str]:
        depois = self.pastas()
        return [parte for parte in depois if depois[parte] != antes[parte]]

    def test_so_muda_onde_a_imagem_muda(self):
        antes = self.pastas()
        self.assertEqual(self.mudaram(antes), [])
        self.assertTrue(all(re.fullmatch(r"[a-z0-9-]+-[0-9a-f]{12}", pasta) for pasta in antes.values()))

        self.fontes(**{"src/cenas/bloco.tsx": "// outra cena"})
        self.assertEqual(self.mudaram(antes), ["bloco", "recapitulacao"])  # a câmera parte de onde a anterior parou
        self.fontes(**{"src/cenas/bloco.tsx": "// bloco"})
        self.assertEqual(self.mudaram(antes), [])

        for caminho in ("src/cenas/objeto.tsx", "src/Aula.tsx", "public/textura.png", "package-lock.json"):
            with self.subTest(caminho):
                antes = self.pastas()
                self.fontes(**{caminho: "// mudou"})
                self.assertEqual(self.mudaram(antes), ["gancho", "bloco", "recapitulacao"])

    def test_dados_do_roteiro(self):
        def com(mudar):
            narrado = ler(self.video.narrado)
            mudar(narrado)
            depois = renderizar.pastas_dos_quadros(self.video, narrado, desempenho)
            return [parte for parte in depois if depois[parte] != antes[parte]]

        desempenho, antes = ler(self.video.desempenho), self.pastas()
        todas = ["gancho", "bloco", "recapitulacao"]
        self.assertEqual(com(lambda n: n.update(tema="Outro")), todas)
        self.assertEqual(com(lambda n: n.update(voz="pf_dora", velocidade=1)), [])
        self.assertEqual(com(lambda n: n["partes"][0].update(titulo="Outro")), ["gancho", "bloco"])
        self.assertEqual(com(lambda n: n["partes"][2].update(cena="outra descrição")), [])
        self.assertEqual(com(lambda n: n["partes"][2]["frases"][0].update(fala="outra leitura")), [])
        self.assertEqual(com(lambda n: n["partes"][2]["frases"][0].update(destaque=None)), ["recapitulacao"])
        self.assertEqual(com(lambda n: n["partes"][0]["frases"][0]["palavras"][0].update(fim=0.5)), todas)

    def test_desempenho(self):
        for campo, valor, esperado in (("fps", 25, 3), ("dpr3d", 0.8, 3), ("jpeg", 90, 3), ("sombras", True, 3),
                                       ("processos", 1, 0), ("quadrosPorLote", 30, 0), ("crf", 20, 0)):
            with self.subTest(campo):
                antes = self.pastas()
                comum.gravar_json(self.video.desempenho, {**ler(self.video.desempenho), campo: valor})
                self.assertEqual(len(self.mudaram(antes)), esperado)
        comum.gravar_json(self.video.desempenho, {"fps": 0})
        self.assertIn("precisa de um número maior que zero em: fps, processos", self.renderizar(codigo=2))


@unittest.skipUnless(TEM_PILLOW, "precisa do Pillow")
class Previa(ComVideo):
    def test_folhas(self):
        self.modo(dizer="300 desenhos neste quadro; o limite é 250")
        texto = self.renderizar("--previa")
        self.assertIn("Aviso da cena: 300 desenhos neste quadro; o limite é 250", texto)
        self.assertEqual(texto.count("300 desenhos"), 1)
        self.assertEqual(sorted(p.name for p in self.video.conferencia.iterdir()), ["previa-01.jpg"])
        chamadas = [chamada for chamada in self.chamadas() if chamada[0] == "render"]
        self.assertTrue(all("--scale=0.5" in chamada for chamada in chamadas))
        self.assertFalse(self.video.mp4.exists())

        self.renderizar("--previa")
        self.assertEqual(self.desenhados(), [])
        self.fontes(**{"src/cenas/recapitulacao.tsx": "// nova"})
        self.renderizar("--previa")
        self.assertTrue(set(self.desenhados()) <= set(self.partes()["recapitulacao"]))

    def test_previa_nao_se_mistura_com_o_video(self):
        self.renderizar("--previa")
        previa = self.desenhados()
        self.assertEqual(previa, sorted({m.quadro for m in comum.momentos(ler(self.video.narrado), FPS)}))
        self.renderizar()
        self.assertLessEqual(set(previa), set(self.desenhados()))


class Contas(unittest.TestCase):
    def test_faixas(self):
        self.assertEqual(renderizar.faixas([0, 1, 2, 7, 9, 10]), "0-2,7-7,9-10")

    def test_lotes(self):
        lotes = renderizar.dividir(list(range(2700)), 150, 4)
        self.assertEqual((len(lotes), sum(lotes, [])), (20, list(range(2700))))
        self.assertEqual({len(lote) for lote in lotes}, {135})
        self.assertEqual(len(renderizar.dividir(list(range(25)), 150, 4)), 2)
        self.assertEqual(renderizar.dividir([3], 150, 4), [[3]])

    def test_jpeg_inteiro(self):
        pasta = Path(__file__).parent
        self.assertFalse(renderizar.inteiro(pasta / "não existe.jpeg"))
        self.assertFalse(renderizar.inteiro(Path(__file__)))


if __name__ == "__main__":
    unittest.main()
