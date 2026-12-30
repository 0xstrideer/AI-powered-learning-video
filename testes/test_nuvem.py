import json
import os
import shutil
import subprocess
import unittest

from apoio import CASA, DOWNLOADS, SKILL, Teste, escrever, ler

import comum
import nuvem
from preparar import MANIFESTO

ENDERECO = "https://claude.ai/code/session_01AbCdEfGhIjKlMnOpQrStUv"
MP4 = b"\0\0\0\x18ftypisom" + bytes(range(256)) * 40
FOLHA = b"\xff\xd8\xff folha"
CENA = "src/cenas/gancho.tsx"


class ComVideo(Teste):
    def setUp(self):
        super().setUp()
        self.video = self.criar_video()
        self.pacote = comum.cache() / "nuvem"
        self.anotacao = self.video.pasta / "nuvem.json"
        # Nenhum teste chega perto do Claude Code de verdade.
        self.abertas, self.mensagens = [], []

        def abrir_sessao(pacote, pedido, nome, anotacao):
            self.abertas.append((pacote, pedido, nome))
            nuvem.anotar(anotacao, ENDERECO, nome)
            return ENDERECO

        self.trocar(nuvem, "abrir_sessao", abrir_sessao)
        self.trocar(nuvem, "mandar_mensagem", lambda *argumentos: self.mensagens.append(argumentos))

    def git(self, *opcoes):
        return subprocess.run(["git", *opcoes], cwd=self.pacote, capture_output=True, encoding="utf-8",
                              check=True).stdout.strip()


@unittest.skipUnless(shutil.which("git"), "falta o git")
class Enviar(ComVideo):
    def montar(self, **opcoes):
        return self.rodar(nuvem, "enviar", self.video.pasta, "--so-montar", **opcoes)

    def test_so_vai_o_permitido(self):
        lixo = {".env": "SENHA=x", "anotacoes.txt": "x", "audio/00-00.wav": "x", "conferencia/folha-01.jpg": "x",
                "aula.mp4": "x", "nuvem.json": "{}", "projeto/.env": "x", "projeto/node_modules/a.js": "x",
                "projeto/public/audio/a.wav": "x", "projeto/saida/x.txt": "x", "projeto/build/x.js": "x",
                "projeto/src/.oculto": "x"}
        escrever(self.video.pasta, lixo)
        escrever(self.video.pasta, {CENA: "", f"projeto/{CENA}": "// cena é\n"})
        escrever(SKILL, {"scripts/__pycache__/x.pyc": "x", "SKILL.md": "# skill\n", "agentes/aula-animador.md": "a\n"})
        for sobra in ("SKILL.md", "agentes", "scripts/__pycache__"):
            alvo = SKILL / sobra
            self.addCleanup(shutil.rmtree if alvo.is_dir() else os.remove, alvo)
        texto = self.montar()
        self.assertIn("Nada foi enviado", texto)
        self.assertEqual(self.abertas, [])

        foram = set(self.git("ls-tree", "-r", "-z", "--name-only", "HEAD").split("\0")) - {""}
        no_video = f"videos/{self.video.nome}"
        for caminho in lixo:
            self.assertNotIn(f"{no_video}/{caminho}", foram)
        self.assertFalse([c for c in foram if "npmrc" in c or "node_modules" in c or "__pycache__" in c])
        self.assertLessEqual({f"{no_video}/roteiro.json", f"{no_video}/projeto/{CENA}", "aula-video/SKILL.md",
                              "aula-video/scripts/nuvem.py", "aula-video/template/package.json",
                              ".claude/agents/aula-animador.md", ".claude/settings.json"}, foram)
        no_disco = {a.relative_to(self.pacote).as_posix() for a in self.pacote.rglob("*")
                    if a.is_file() and ".git" not in a.parts}
        self.assertEqual(no_disco - foram, {nuvem.MARCA})
        self.assertEqual(ler(self.pacote / ".claude" / "settings.json"), nuvem.PERMISSOES)

    def test_atalho_para_fora_nao_vai(self):
        segredo = self.trabalho / "segredo"
        escrever(segredo, {"senha.ts": "x"})
        try:
            (self.video.projeto / "src" / "atalho").symlink_to(segredo, target_is_directory=True)
        except OSError:
            self.skipTest("este usuário não pode criar atalhos")
        self.assertFalse([c for c in nuvem.conteudo_do_pacote(self.video) if "senha" in c])

    def test_refaz_com_um_commit_neutro(self):
        comum.gravar(CASA / ".gitconfig", "[user]\nname = Pessoa\nemail = pessoa@exemplo\n[commit]\ngpgsign = true\n")
        self.addCleanup((CASA / ".gitconfig").unlink)
        self.montar()
        primeiro = self.git("rev-parse", "HEAD")
        comum.gravar(self.pacote / ".git" / "da-pessoa", "x")
        comum.gravar(self.pacote / "velho.txt", "x")
        comum.gravar(self.video.projeto / CENA, "// nova\n")
        self.montar()
        self.assertFalse((self.pacote / "velho.txt").exists())
        self.assertTrue((self.pacote / ".git" / "da-pessoa").exists())
        unico, = self.git("log", "--format=%H|%an %ae|%cn %ce|%D").splitlines()
        commit, *pessoas, ramo = unico.split("|")
        self.assertNotEqual(commit, primeiro)
        self.assertEqual((pessoas, ramo), (["aula-video aula-video@localhost"] * 2, "HEAD -> main"))

    def test_pasta_sem_marca_fica_como_esta(self):
        escrever(self.pacote, {"da pessoa.txt": "importante"})
        self.assertIn("não mexi em nada", self.montar(codigo=1))
        self.assertEqual([a.name for a in self.pacote.iterdir()], ["da pessoa.txt"])

    def test_pacote_grande_demais(self):
        self.trocar(nuvem, "LIMITE_DO_PACOTE", 1000)
        self.assertIn("Os maiores", self.montar(codigo=2))
        self.assertFalse(self.pacote.exists())

    def test_abre_a_sessao(self):
        self.trocar(nuvem, "registrar", lambda *_: None)  # o commit já tem o teste dele
        texto = self.rodar(nuvem, "enviar", self.video.pasta)
        (pacote, pedido, nome), = self.abertas
        self.assertEqual((pacote, nome), (self.pacote, f"aula-video-{self.video.nome}"))
        self.assertIn(f"videos/{self.video.nome}", pedido)
        self.assertIn(ENDERECO, texto)
        self.rodar(nuvem, "enviar", self.video.pasta, "--pedido", "outro")
        self.assertEqual(self.abertas[-1][1], "outro")


class SessaoAnotada(ComVideo):
    def test_sessao_e_pedir(self):
        self.assertIn("ainda não foi para a nuvem", self.rodar(nuvem, "pedir", self.video.pasta, "x", codigo=2))
        self.rodar(nuvem, "enviar", self.video.pasta, "--sessao", "qualquer coisa", codigo=2)
        self.rodar(nuvem, "enviar", self.video.pasta, "--sessao", ENDERECO + "?from=cli")
        self.assertEqual(ler(self.anotacao)["endereco"], ENDERECO)
        self.assertEqual(self.abertas, [])
        self.assertFalse(self.pacote.exists())
        self.rodar(nuvem, "pedir", self.video.pasta, "aumente a caixa")
        self.assertEqual(self.mensagens[0][:2], (ENDERECO.rpartition("/")[2], "aumente a caixa"))


class Volta(ComVideo):
    """O mesmo vídeo faz os dois papéis: devolve como se fosse a nuvem e recebe como se fosse o computador."""

    def devolver(self, codigo=0):
        return self.rodar(nuvem, "devolver", self.video.pasta, codigo=codigo)

    def gerar(self):
        comum.gravar(self.video.mp4, MP4)
        comum.gravar(self.video.conferencia / "folha-01.jpg", FOLHA)
        comum.gravar_json(self.video.conferencia / "relatorio.json", {"duracao": 10.4, "defeitos": []})
        escrever(self.video.projeto, {CENA: "// cena é nova\n", "package.json": '{"name": "mudou"}\n'})

    def baixar(self, tamanho=4000):
        """Os arquivos da entrega em pedaços com nomes que não dizem nada. Depois, apaga o que a nuvem fez."""
        entrega, partes = self.video.saida / "entrega", []
        for arquivo in sorted(entrega.glob("*.*")):
            dados = arquivo.read_bytes()
            for i in range(0, len(dados), tamanho):
                parte = self.trabalho / "baixados" / f"{len(partes):03}.bin"
                comum.gravar(parte, dados[i:i + tamanho])
                partes.append(parte)
        shutil.rmtree(entrega)
        shutil.rmtree(self.video.conferencia)
        self.video.mp4.unlink()
        return partes

    def trazer(self, *argumentos, codigo=0):
        return self.rodar(nuvem, "trazer", self.video.pasta, *argumentos, codigo=codigo)

    def nada_gravado(self):
        self.assertFalse(self.video.mp4.exists())
        self.assertFalse(DOWNLOADS.exists() and any(DOWNLOADS.iterdir()))

    def test_devolver_exige_video_e_conferencia(self):
        self.assertIn("renderizar.py", self.devolver(codigo=2))
        self.gerar()
        os.utime(self.video.conferencia / "relatorio.json", (1, 1))
        self.assertIn("conferir.py", self.devolver(codigo=2))

    def test_devolver(self):
        self.gerar()
        entrega = self.video.saida / "entrega"
        escrever(entrega, {"index.html": "página", "folha-09.jpg": "velha"})
        self.assertIn("package.json", self.devolver())
        self.assertEqual({a.name for a in entrega.iterdir()}, {"index.html", "aula.mp4", "entrega.json", "fontes.json",
                                                              "folha-01.jpg", "relatorio.json"})
        self.assertEqual(ler(entrega / "fontes.json"), {CENA: "// cena é nova\n"})
        lista = ler(entrega / "entrega.json")
        self.assertEqual(lista["arquivos"]["aula.mp4"], {"bytes": len(MP4), "sha256": comum.soma(self.video.mp4)})
        self.trocar(nuvem, "LIMITE_DO_ANEXO", 100)
        self.assertIn("mp4MaximoMB", self.devolver(codigo=1))

    def test_ida_e_volta(self):
        self.gerar()
        self.devolver()
        partes = self.baixar()
        self.assertGreater(len(partes), 6)
        comum.gravar(self.video.projeto / CENA, "// da pessoa\n")
        self.trazer("--partes", *partes)
        self.assertEqual(self.video.mp4.read_bytes(), MP4)
        self.assertEqual((self.video.projeto / CENA).read_text(encoding="utf-8"), "// cena é nova\n")
        guardada = self.video.saida / "antes-de-trazer" / CENA
        self.assertEqual(guardada.read_text(encoding="utf-8"), "// da pessoa\n")
        self.assertEqual((self.video.conferencia / "folha-01.jpg").read_bytes(), FOLHA)
        entregue, = DOWNLOADS.iterdir()
        self.assertEqual(entregue.read_bytes(), MP4)
        self.trazer("--partes", *partes)  # o mesmo vídeo não vira uma segunda cópia
        self.assertEqual(len(list(DOWNLOADS.iterdir())), 1)

    def test_partes_com_defeito(self):
        self.gerar()
        self.devolver()
        partes = self.baixar()
        self.assertIn("ainda não chegou", self.trazer(codigo=3))
        self.assertIn("Não achei a parte", self.trazer("--partes", "nao-existe", codigo=2))
        self.assertIn("Falta o entrega.json", self.trazer("--partes", *partes[:3], codigo=2))
        self.assertIn("Nada foi gravado", self.trazer("--partes", *reversed(partes), codigo=1))
        estragada = bytearray(partes[0].read_bytes())
        estragada[50] ^= 1
        partes[0].write_bytes(estragada)
        self.assertIn("Nada foi gravado", self.trazer("--partes", *partes, codigo=1))
        self.nada_gravado()

    def test_fontes_so_dentro_de_src(self):
        ruins = ["../fora.ts", "src/../../fora.ts", "/src/a.ts", "C:/a.ts", "src\\a.ts", "package.json", "src/a.sh",
                 "src/.oculto.ts", "src//a.ts", "src/a.ts\n", MANIFESTO, "remotion.config.ts"]
        antes = {a for a in self.trabalho.rglob("*")}
        dados = json.dumps({**dict.fromkeys(ruins, "x"), "src/cenas/a.ts": 3}).encode()
        nuvem.gravar_fontes(self.video, dados)
        self.assertEqual({a for a in self.trabalho.rglob("*")}, antes)
        nuvem.gravar_fontes(self.video, b"isto nao e json")
        nuvem.gravar_fontes(self.video, b'{"src/cenas/a.ts": "ok"}')
        self.assertEqual((self.video.projeto / "src/cenas/a.ts").read_text(), "ok")

    def test_arquivo_baixado_a_mao(self):
        baixado = self.trabalho / "aula (1).mp4"
        comum.gravar(baixado, "<html>entre na sua conta</html>")
        self.assertIn("não é um MP4", self.trazer("--arquivo", baixado, codigo=1))
        self.nada_gravado()
        comum.gravar(baixado, MP4)
        self.trazer("--arquivo", baixado)
        self.assertEqual(self.video.mp4.read_bytes(), MP4)


if __name__ == "__main__":
    unittest.main()
