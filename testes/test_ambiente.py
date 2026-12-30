import hashlib
import json
import os
import sys
import unittest
import zipfile

from apoio import WINDOWS, Teste, ler

import ambiente
import comum


class ProcessoFalso:
    """Anota o que seria aberto e termina na hora, com o código combinado."""

    codigos: dict = {}
    abertos: list = []

    def __init__(self, comando, registro, pasta=None):
        self.item, self.registro = comando[comando.index("--so") + 1], registro
        self.abertos.append(comando)
        comum.gravar(registro, f"instalando {self.item}\n")
        if self.item == "navegador" and not self.codigo():
            comum.gravar_json(comum.cache() / "ambiente.json", {"navegador": sys.executable, "modo": "x", "gl": "swangle"})

    def codigo(self):
        return self.codigos.get(self.item, 0)


class Comando(Teste):
    def setUp(self):
        super().setUp()
        self.trocar(ambiente, "conferir_node", lambda: "v22.24.0")
        self.trocar(ambiente, "Processo", ProcessoFalso)
        self.trocar(ambiente, "encerrar", lambda _: None)
        self.trocar(ProcessoFalso, "codigos", {})
        self.trocar(ProcessoFalso, "abertos", [])

    def test_so_confere(self):
        texto = self.rodar(ambiente, codigo=4)
        self.assertIn("falta   Modelo de voz", texto)
        self.assertNotIn("Pacotes do projeto", texto)
        self.assertIn("Para instalar: ambiente.py --instalar", texto)
        self.assertEqual(ProcessoFalso.abertos, [])
        self.assertFalse(comum.cache().exists())

    def test_instala_so_o_que_falta(self):
        video = self.criar_video(narrado=False)
        comum.gravar(comum.venv() / "requirements.txt", (comum.SCRIPTS / "requirements.txt").read_bytes())
        texto = self.rodar(ambiente, "--instalar", video.pasta)
        self.assertIn("ok      Programas de voz", texto)
        self.assertIn("Tudo pronto. Navegador:", texto)
        self.assertEqual([comando[3:] for comando in ProcessoFalso.abertos],
                         [[item, str(video.pasta)] for item in ("modelo", "navegador", "pacotes")])

    def test_falha_diz_o_que_faltou(self):
        self.trocar(ProcessoFalso, "codigos", {"modelo": 1})
        texto = self.rodar(ambiente, "--instalar", codigo=4)
        self.assertIn("falhou  Modelo de voz. O que apareceu:\ninstalando modelo", texto)
        self.assertIn("pronto  Navegador", texto)
        self.assertIn("Não deu para instalar: Modelo de voz.", texto)

    def test_sem_espaco(self):
        self.trocar(ambiente, "ESPACO", 1 << 62)
        self.assertIn("Falta espaço", self.rodar(ambiente, "--instalar", codigo=4))
        self.assertEqual(ProcessoFalso.abertos, [])


class Node(Teste):
    def test_versao(self):
        for versao, passa in (("v22.24.0", True), ("v24.1.0", True), ("v20.11.1", False), ("", False)):
            with self.subTest(versao):
                self.trocar(ambiente, "achar_node", lambda versao=versao: [sys.executable, "-c", f"print({versao!r})"])
                if passa:
                    self.assertEqual(ambiente.conferir_node(), versao)
                else:
                    with self.assertRaisesRegex(comum.Erro, "precisa do 22"):
                        ambiente.conferir_node()

    def test_sem_node(self):
        self.trocar(comum.shutil, "which", lambda _: None)
        self.assertIn("Falta o Node 22", self.rodar(ambiente, codigo=4))


class Instalar(Teste):
    def setUp(self):
        super().setUp()
        self.origem = self.trabalho / "origem"
        self.origem.mkdir()
        self.trocar(ambiente.shutil, "which", lambda nome: f"/programas/{nome}" if nome == "npm" else None)
        self.chamadas = []

    def fingir_chamar(self, falham=()):
        def chamar(comando, pasta=None):
            self.chamadas.append([str(parte) for parte in comando])
            return not any(parte in falham for parte in self.chamadas[-1])

        self.trocar(ambiente, "chamar", chamar)

    def test_modelo_conferido_pelo_sha(self):
        certo = b"modelo"
        self.trocar(ambiente, "ORIGEM_DOS_MODELOS", self.origem.as_uri())
        self.trocar(ambiente, "MODELOS", {"a.onnx": (len(certo), hashlib.sha256(certo).hexdigest())})
        (self.origem / "a.onnx").write_bytes(b"errado")
        with self.assertRaisesRegex(comum.Erro, "diferente do esperado"):
            ambiente.instalar_modelos(None)
        self.assertEqual(list(comum.modelos().iterdir()), [])
        self.assertFalse(ambiente.modelos_prontos(None))
        (self.origem / "a.onnx").write_bytes(certo)
        ambiente.instalar_modelos(None)
        self.assertTrue(ambiente.modelos_prontos(None))
        (self.origem / "a.onnx").unlink()
        ambiente.instalar_modelos(None)  # já está lá: não baixa de novo
        with self.assertRaisesRegex(comum.Erro, "Confira a internet"):
            ambiente.baixar((self.origem / "outro").as_uri(), self.trabalho / "outro")

    def empacotar_navegador(self):
        nome = f"chrome-headless-shell-{ambiente.plataforma()}"
        pasta = self.origem / "1.2.3" / ambiente.plataforma()
        pasta.mkdir(parents=True)
        programa = zipfile.ZipInfo(f"{nome}/chrome-headless-shell{'.exe' if WINDOWS else ''}")
        programa.external_attr = 0o755 << 16
        with zipfile.ZipFile(pasta / f"{nome}.zip", "w") as pacote:
            pacote.writestr(programa, "#!/bin/sh\necho versao\n")
            pacote.writestr(f"{nome}/LICENSE", "x")
        self.trocar(ambiente, "ORIGEM_DO_NAVEGADOR", f"{self.origem.as_uri()}/1.2.3")

    def test_navegador_vem_da_origem(self):
        self.empacotar_navegador()
        if WINDOWS:  # aqui o programa de mentira não roda
            self.trocar(ambiente, "abre", lambda *_: True)
        ambiente.instalar_navegador(None)
        anotado = ler(comum.cache() / "ambiente.json")
        self.assertEqual(anotado["modo"], "headless-shell")
        self.assertIn(anotado["gl"], ("swangle", "angle"))
        self.assertTrue(ambiente.navegador_pronto(None))
        self.assertTrue(WINDOWS or os.access(anotado["navegador"], os.X_OK))
        self.assertEqual(list((comum.cache() / "navegador").rglob("*.zip")), [])

    def test_navegador_reserva(self):
        self.trocar(ambiente, "ORIGEM_DO_NAVEGADOR", f"{self.origem.as_uri()}/não-existe")
        self.trocar(ambiente, "CHROMES", {sys.platform: ["chrome-do-sistema"], "linux": []})
        self.trocar(ambiente.shutil, "which", lambda nome: str(self.trabalho / nome) if "sistema" in nome else None)
        self.trocar(ambiente, "abre", lambda programa, modo: modo == "chrome-for-testing")
        ambiente.instalar_navegador(None)
        self.assertEqual(ler(comum.cache() / "ambiente.json")["modo"], "chrome-for-testing")
        self.trocar(ambiente, "abre", lambda *_: False)
        with self.assertRaisesRegex(comum.Erro, "Nenhum navegador abriu"):
            ambiente.instalar_navegador(None)

    def test_pacotes_do_projeto(self):
        video = self.criar_video(narrado=False)
        cli = video.projeto / "node_modules" / "@remotion" / "cli" / "remotion-cli.js"
        self.assertFalse(ambiente.pacotes_prontos(video))
        comum.gravar(cli, "")
        self.assertTrue(ambiente.pacotes_prontos(video))  # instalados à mão
        self.fingir_chamar()
        ambiente.instalar_pacotes(video)
        self.assertEqual(self.chamadas, [["/programas/npm", "ci", "--no-audit", "--no-fund"]])
        self.assertTrue(ambiente.pacotes_prontos(video))
        comum.gravar(video.projeto / "package-lock.json", '{"mudou": 1}')
        self.assertFalse(ambiente.pacotes_prontos(video))

        self.fingir_chamar(falham=("ci",))
        ambiente.instalar_pacotes(video)
        self.assertEqual(self.chamadas[-1][1], "install")
        self.fingir_chamar(falham=("ci", "install"))
        with self.assertRaisesRegex(comum.Erro, "O npm não conseguiu"):
            ambiente.instalar_pacotes(video)

    def test_programas_de_voz_so_valem_depois_do_teste(self):
        self.fingir_chamar(falham=("-c",))
        with self.assertRaisesRegex(comum.Erro, "não abrem"):
            ambiente.instalar_programas_de_voz(None)
        self.assertFalse(comum.venv_pronto())
        self.fingir_chamar(falham=("venv",))
        with self.assertRaisesRegex(comum.Erro, "python3-venv"):
            ambiente.instalar_programas_de_voz(None)
        self.fingir_chamar()
        ambiente.instalar_programas_de_voz(None)
        self.assertTrue(comum.venv_pronto())
        self.assertIn(str(comum.SCRIPTS / "requirements.txt"), self.chamadas[-2])


class Lista(unittest.TestCase):
    def test_versoes_do_requirements(self):
        texto = (comum.SCRIPTS / "requirements.txt").read_text(encoding="utf-8")
        self.assertEqual(texto.split(), ["kokoro-onnx==0.7.0", "imageio-ffmpeg==0.8.2", "pillow>=11,<14"])
        self.assertEqual(set(ambiente.MODELOS), {comum.MODELO_DE_VOZ, comum.ARQUIVO_DE_VOZES})
        json.dumps(ambiente.MODELOS)


if __name__ == "__main__":
    unittest.main()
