import unittest
from pathlib import Path

from apoio import CASA, DOWNLOADS, DOWNLOADS_DE_VERDADE, WINDOWS, Teste

import comum
import entregar


class Entregar(Teste):
    def setUp(self):
        super().setUp()
        self.video = comum.Video(self.trabalho / "videos" / "docker")
        self.video.pasta.mkdir(parents=True)

    def gravar(self, conteudo):
        self.video.mp4.write_bytes(conteudo)
        return self.rodar(entregar, self.video.pasta)

    def test_nunca_escreve_por_cima(self):
        self.assertIn("aula-docker.mp4", self.gravar(b"um"))
        self.assertIn("aula-docker-2.mp4", self.gravar(b"dois"))
        self.assertIn("aula-docker-3.mp4", self.gravar(b"3"))
        self.assertEqual({p.name: p.read_bytes() for p in DOWNLOADS.iterdir()},
                         {"aula-docker.mp4": b"um", "aula-docker-2.mp4": b"dois", "aula-docker-3.mp4": b"3"})

    def test_o_mesmo_video_nao_duplica(self):
        self.gravar(b"um")
        self.gravar(b"dois")
        self.assertIn("já estava em Downloads", self.gravar(b"dois"))
        self.assertEqual(len(list(DOWNLOADS.iterdir())), 2)

    def test_copia_interrompida_nao_deixa_resto(self):
        def falhar(*_):
            raise OSError(28, "No space left on device")

        self.trocar(entregar.shutil, "copyfileobj", falhar)
        self.video.mp4.write_bytes(b"um")
        self.assertIn("o sistema recusou", self.rodar(entregar, self.video.pasta, codigo=1))
        self.assertEqual(list(DOWNLOADS.iterdir()), [])

    def test_sem_mp4(self):
        self.assertIn("ainda não tem aula.mp4", self.rodar(entregar, self.video.pasta, codigo=2))


class PastaDeDownloads(Teste):
    def test_a_do_sistema(self):
        pasta = DOWNLOADS_DE_VERDADE()
        self.assertIsInstance(pasta, Path)
        self.assertTrue(pasta.is_absolute())
        if WINDOWS:
            self.assertEqual(entregar._do_windows(), pasta)

    def test_a_do_linux(self):
        self.assertIsNone(entregar._do_linux())
        for texto, esperada in (('XDG_DESKTOP_DIR="$HOME/Mesa"\nXDG_DOWNLOAD_DIR="$HOME/Transferências"\n',
                                 CASA / "Transferências"),
                                ('XDG_DOWNLOAD_DIR="/dados/baixados"\n', Path("/dados/baixados")),
                                ('XDG_DOWNLOAD_DIR="$HOME/"\n', None),
                                ("# vazio\n", None)):
            with self.subTest(texto):
                comum.gravar(CASA / ".config" / "user-dirs.dirs", texto)
                self.assertEqual(entregar._do_linux(), esperada)
        (CASA / ".config" / "user-dirs.dirs").unlink()


if __name__ == "__main__":
    unittest.main()
