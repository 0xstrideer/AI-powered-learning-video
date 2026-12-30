import json
import os
import subprocess
import sys
import time
import unittest

from apoio import CASA, FALSOS, WINDOWS, Teste, ler

import comum
import sessao

SESSAO = "session_01AbCdEfGhIjKlMnOpQrStUv"
ENDERECO = f"https://claude.ai/code/{SESSAO}"
FALSO = [sys.executable, str(FALSOS / "claude.py")]


class Leitura(Teste):
    def test_endereco(self):
        for texto in (f"View: {ENDERECO}?from=cli&m=0   Resume with: claude --teleport {SESSAO}", SESSAO, ENDERECO,
                      f"  View: {ENDERECO}"):
            self.assertEqual(sessao.achar_endereco(texto), ENDERECO)
        self.assertEqual(sessao.achar_endereco("cse_0123456789"), "https://claude.ai/code/cse_0123456789")
        self.assertIsNone(sessao.achar_endereco("Error: missing session_id"))

    def test_limpar_tela(self):
        bruto = ("\x1b[0m\x1b[0K\x1b]0;claude\x07\x1b[?25l\r\n\x1b[0;33mTrust\x1b[1Cthis folder?\x1b[0m\x1b[0K\r\n"
                 "\x1b]8;;https://exemplo\x1b\\link\x1b]8;;\x1b\\\x1b[12ACreated cloud session: teste\x1b(B\x1b[0K")
        self.assertEqual(sessao.limpar_tela(bruto), "\nTrust this folder?\nlinkCreated cloud session: teste")

    def test_anotar_guarda_as_anteriores(self):
        anotacao = self.trabalho / "nuvem.json"
        for n in (1, 2, 2, 3):
            sessao.anotar(anotacao, f"https://claude.ai/code/session_{n}", "aula-video-x")
        dados = ler(anotacao)
        self.assertEqual(dados["sessao"], "session_3")
        self.assertEqual(dados["anteriores"], [f"https://claude.ai/code/session_{n}" for n in (2, 1)])


class AcharClaude(Teste):
    def setUp(self):
        super().setUp()
        self.programa = "claude.exe" if WINDOWS else "claude"
        self.trocar(sessao.shutil, "which", lambda _: None)
        self.addCleanup(os.environ.pop, "CLAUDE_CODE_EXECPATH", None)

    def criar(self, pasta, nome=None):
        programa = pasta / (nome or self.programa)
        comum.gravar(programa, "")
        return str(programa)

    def test_ordem(self):
        with self.assertRaisesRegex(comum.Erro, "Não achei o Claude Code"):
            sessao.achar_claude()
        extensoes = CASA / ".vscode" / "extensions"
        self.criar(extensoes / "anthropic.claude-code-2.1.99-x64" / "resources" / "native-binary")
        nova = self.criar(extensoes / "anthropic.claude-code-2.1.358-x64" / "resources" / "native-binary")
        self.addCleanup(sessao.shutil.rmtree, extensoes)
        self.assertEqual(sessao.achar_claude(), [nova])
        do_sistema = self.criar(self.trabalho / "bin")
        self.trocar(sessao.shutil, "which", lambda _: do_sistema)
        self.assertEqual(sessao.achar_claude(), [do_sistema])
        os.environ["CLAUDE_CODE_EXECPATH"] = self.criar(self.trabalho / "sessão")
        self.assertEqual(sessao.achar_claude(), [os.environ["CLAUDE_CODE_EXECPATH"]])

    def test_atalho_do_npm_vai_direto_ao_programa(self):
        atalho = self.criar(self.trabalho / "npm", "claude.cmd")
        self.trocar(sessao.shutil, "which", lambda nome: atalho if nome == "claude" else "/bin/node")
        with self.assertRaises(comum.Erro):
            sessao.achar_claude()
        pacote = self.trabalho / "npm" / "node_modules" / "@anthropic-ai" / "claude-code"
        script = self.criar(pacote, "cli.js")
        self.assertEqual(sessao.achar_claude(), ["/bin/node", script])
        programa = self.criar(pacote / "bin")
        self.assertEqual(sessao.achar_claude(), [programa])


class ComClaudeFalso(Teste):
    def setUp(self):
        super().setUp()
        self.trocar(sessao, "achar_claude", lambda: FALSO)
        self.pacote = self.trabalho / "pacote é"
        self.pacote.mkdir()
        self.anotacao = self.trabalho / "nuvem.json"
        self.recebido = self.trabalho / "recebido.json"
        os.environ.update(CLAUDE_FALSO_ANOTA=str(self.recebido), CLAUDE_FALSO="criar")
        self.addCleanup(os.environ.pop, "CLAUDE_FALSO")
        self.addCleanup(os.environ.pop, "CLAUDE_FALSO_ANOTA")

    def abrir(self, modo="criar"):
        os.environ["CLAUDE_FALSO"] = modo
        return sessao.abrir_sessao(self.pacote, 'Gere "ação" & 100% do vídeo', "aula-video-teste", self.anotacao)


class Mensagem(ComClaudeFalso):
    def test_manda_e_confere_a_resposta(self):
        sessao.mandar_mensagem(SESSAO, 'aumente "Imagem" em 20% & pronto', self.pacote)
        self.assertEqual(ler(self.pacote / "mensagem.json"),
                         ["-p", 'aumente "Imagem" em 20% & pronto', "--cloud", SESSAO, "--output-format", "json"])
        sessao.mandar_mensagem(SESSAO, "- a\n- b", self.pacote)
        self.assertEqual(ler(self.pacote / "mensagem.json")[1], "Mudanças:\n- a\n- b")
        os.environ["CLAUDE_FALSO"] = "falhar"
        with self.assertRaisesRegex(comum.Erro, "session is archived"):
            sessao.mandar_mensagem(SESSAO, "oi", self.pacote)

    def test_erro_sem_json(self):
        self.trocar(sessao, "achar_claude", lambda: [sys.executable, "-c", "import sys; sys.exit('not signed in')"])
        with self.assertRaisesRegex(comum.Erro, "not signed in"):
            sessao.mandar_mensagem(SESSAO, "oi", self.pacote)


@unittest.skipUnless(WINDOWS, "a janela é do Windows")
class Janela(ComClaudeFalso):
    """Com a janela escondida, para não atrapalhar quem está usando o computador."""

    def setUp(self):
        super().setUp()
        de_verdade = sessao._numa_janela
        self.trocar(sessao, "_numa_janela", lambda *argumentos: de_verdade(*argumentos, visivel=False))
        self.janelas = []
        abrir_janela = sessao._nova_janela

        def anotar_janela(*argumentos):
            self.janelas.append(abrir_janela(*argumentos))
            return self.janelas[-1]

        self.trocar(sessao, "_nova_janela", anotar_janela)
        self.addCleanup(self.fechar_janelas)

    def fechar_janelas(self):
        """Só as que este teste abriu. Enquanto o Popen existe, o Windows não dá o mesmo número a outro processo."""
        for janela in self.janelas:
            if janela.poll() is None:
                subprocess.run(["taskkill", "/PID", str(janela.pid), "/T", "/F"], capture_output=True)
            janela.wait(20)

    def test_cria_a_sessao_e_anota(self):
        self.assertEqual(self.abrir(), ENDERECO)
        self.assertEqual(ler(self.recebido), [str(self.pacote), "-n", "aula-video-teste", "--cloud",
                                              'Gere "ação" & 100% do vídeo'])
        dados = ler(self.anotacao)
        self.assertEqual((dados["endereco"], dados["sessao"], dados["nome"]), (ENDERECO, SESSAO, "aula-video-teste"))

    def test_resposta_nao(self):
        with self.assertRaisesRegex(comum.Erro, "nada foi enviado") as erro:
            self.abrir("recusar")
        self.assertEqual(erro.exception.codigo, 1)
        self.assertFalse(self.anotacao.exists())

    def test_outro_erro_aparece(self):
        with self.assertRaisesRegex(comum.Erro, "not signed in"):
            self.abrir("falhar")

    def test_para_de_esperar_mas_a_janela_continua(self):
        self.trocar(sessao, "ESPERA", 1)
        with self.assertRaises(comum.Erro) as erro:
            self.abrir("perguntar")
        self.assertEqual(erro.exception.codigo, comum.CONTINUA)
        limite = time.monotonic() + 20
        while not self.recebido.exists() and time.monotonic() < limite:
            time.sleep(0.05)
        self.assertIsNone(self.janelas[0].poll())
        with self.assertRaisesRegex(comum.Erro, "Já há uma janela"):
            self.abrir()
        self.assertEqual(len(self.janelas), 1)

    def test_janela_fechada(self):
        abrir_janela = sessao._nova_janela

        def abrir_e_fechar(*argumentos):
            janela = abrir_janela(*argumentos)
            self.fechar_janelas()
            return janela

        self.trocar(sessao, "_nova_janela", abrir_e_fechar)
        with self.assertRaisesRegex(comum.Erro, "A janela foi fechada"):
            self.abrir("perguntar")


@unittest.skipIf(WINDOWS, "o pty é do Linux e do macOS")
class Terminal(ComClaudeFalso):
    def test_cria_a_sessao_e_anota(self):
        self.assertEqual(self.abrir(), ENDERECO)
        self.assertEqual(json.loads(self.recebido.read_text(encoding="utf-8"))[1:],
                         ["-n", "aula-video-teste", "--cloud", 'Gere "ação" & 100% do vídeo'])
        self.assertEqual(ler(self.anotacao)["endereco"], ENDERECO)

    def test_pergunta_para_e_mostra_o_comando(self):
        comeco = time.monotonic()
        with self.assertRaisesRegex(comum.Erro, "quem responde é a pessoa") as erro:
            self.abrir("perguntar")
        self.assertLess(time.monotonic() - comeco, 10)
        self.assertIn("--cloud 'Gere \"ação\" & 100% do vídeo'", str(erro.exception))
        self.assertFalse(self.anotacao.exists())

    def test_resposta_nao(self):
        with self.assertRaisesRegex(comum.Erro, "nada foi enviado"):
            self.abrir("recusar")


if __name__ == "__main__":
    unittest.main()
