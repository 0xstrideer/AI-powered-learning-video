import json
import shutil
import unittest

from apoio import DESEMPENHO, SKILL, Teste, escrever, ler, roteiro_pequeno

import comum
import preparar


class Pasta(Teste):
    def test_nome_da_pasta(self):
        for tema, nome in {
            "Docker": "docker",
            "Ação & Reação": "acao-e-reacao",
            "  C++ e C#? ": "c-mais-mais-e-c-sharp",
            "O que é a lei de Ohm?": "o-que-e-a-lei-de-ohm",
            "../../fora": "fora",
            "Con": "aula-con",
            "日本": "aula",
            "a" * 80: "a" * 60,
        }.items():
            with self.subTest(tema):
                self.assertEqual(preparar.nome_da_pasta(tema), nome)

    def test_cria_e_nunca_mexe_na_que_existe(self):
        texto = self.rodar_script("preparar.py", "--tema", "Ação & Reação", PYTHONIOENCODING="cp1252")
        self.assertIn("Pasta criada: videos/acao-e-reacao", texto)
        pasta = self.trabalho / "videos" / "acao-e-reacao"
        (pasta / "roteiro.md").write_text("aprovado", encoding="utf-8")
        self.assertIn("já existe e não mudou: videos/acao-e-reacao", self.rodar(preparar, "--tema", "Ação e reação"))
        self.assertEqual([p.name for p in pasta.iterdir()], ["roteiro.md"])
        self.assertIn("videos/acao-e-reacao-2", self.rodar(preparar, "--tema", "Ação e reação", "--novo"))
        self.assertIn("videos/acao-e-reacao-3", self.rodar(preparar, "--tema", "Ação e reação", "--novo"))

    def test_uma_coisa_por_vez(self):
        for argumentos in ([], ["videos/x", "--demo"], ["--tema", "x", "--demo"], ["videos/x", "--novo"]):
            with self.subTest(argumentos):
                self.assertIn("Erro:", self.rodar(preparar, *argumentos, codigo=2))


class Projeto(Teste):
    def arquivos(self, pasta) -> set[str]:
        return {p.relative_to(pasta).as_posix() for p in pasta.rglob("*") if p.is_file()}

    def test_copia_so_o_que_deve(self):
        video = self.criar_video(narrado=False)
        self.assertEqual(self.arquivos(video.projeto), {
            "package.json", "package-lock.json", "tsconfig.json", "remotion.config.ts", "desempenho.json",
            "template.json", ".npmrc", "testes/verificar.ts", "src/index.ts", "src/Aula.tsx", "src/cenas/index.ts",
            "src/cenas/objeto.tsx", "src/temas/index.ts", "src/temas/escuro.ts",
        })
        self.assertEqual(ler(video.desempenho), DESEMPENHO)

    def test_rodar_de_novo_nao_perde_nada_do_video(self):
        video = self.criar_video()
        meus = {
            "src/cenas/index.ts": "// com as minhas cenas",
            "src/cenas/objeto.tsx": "// meu objeto",
            "src/cenas/bloco.tsx": "// minha cena",
            "src/Aula.tsx": "// aula ajustada só neste vídeo",
            "public/audio/aula.wav": "som",
            "public/modelo.glb": "modelo",
            "saida/quadros/a/00001.jpeg": "quadro",
        }
        escrever(video.projeto, meus)
        narrado = video.narrado.read_bytes()
        texto = self.rodar(preparar, video.pasta)
        self.assertIn("0 de 13 arquivos copiados", texto)
        self.assertNotIn("Aviso: o template mudou", texto)

        # O template ganhou uma versão nova: o que ninguém mexeu acompanha, o resto fica.
        escrever(SKILL / "template", {"src/index.ts": "// entrada nova", "src/Aula.tsx": "// aula nova",
                                      "src/novo.ts": "// arquivo novo"})
        (SKILL / "template" / "tsconfig.json").unlink()
        texto = self.rodar(preparar, video.pasta)
        self.assertIn("2 de 13 arquivos copiados", texto)
        self.assertIn("ficaram como estavam:\n  - src/Aula.tsx\n", texto)
        for caminho, conteudo in meus.items():
            self.assertEqual((video.projeto / caminho).read_text(encoding="utf-8"), conteudo, caminho)
        self.assertEqual(video.narrado.read_bytes(), narrado)
        self.assertEqual((video.projeto / "src/index.ts").read_text(encoding="utf-8"), "// entrada nova")
        self.assertFalse((video.projeto / "tsconfig.json").exists())
        self.assertNotIn("src/Aula.tsx", self.rodar(preparar, video.pasta))  # avisa uma vez só

    def test_projeto_sem_anotacao_nao_e_sobrescrito(self):
        video = self.criar_video(narrado=False)
        (video.projeto / "template.json").unlink()
        escrever(video.projeto, {"src/Aula.tsx": "// mexida"})
        self.assertIn("- src/Aula.tsx", self.rodar(preparar, video.pasta))
        self.assertEqual((video.projeto / "src/Aula.tsx").read_text(encoding="utf-8"), "// mexida")

    def test_roteiro_com_erro_nao_monta_nada(self):
        roteiro = roteiro_pequeno()
        del roteiro["duracao_alvo"]
        roteiro["estilo"] = "bancada"
        pasta = self.trabalho / "videos" / "x"
        comum.gravar_json(pasta / "roteiro.json", roteiro)
        texto = self.rodar(preparar, pasta, codigo=2)
        self.assertIn('"videos/x/roteiro.json" tem 2 problemas:', texto)
        self.assertIn("falta o campo `duracao_alvo`", texto)
        self.assertFalse((pasta / "projeto").exists())
        (pasta / "roteiro.json").unlink()
        self.assertIn("depois que o roteiro é aprovado", self.rodar(preparar, pasta, codigo=2))

    def test_skill_incompleta(self):
        shutil.rmtree(SKILL / "template" / "src" / "demo")
        self.assertIn("Copie de novo a pasta da skill", self.rodar(preparar, "--demo", codigo=4))


class Demonstracao(Teste):
    def test_vem_com_as_cenas_prontas(self):
        texto = self.rodar(preparar, "--demo")
        self.assertIn("nuvem.py enviar videos/demonstracao", texto)
        projeto = self.trabalho / "videos" / "demonstracao" / "projeto"
        self.assertEqual((projeto / "src/cenas/index.ts").read_text(encoding="utf-8"), "// cenas da demonstração\n")
        self.assertTrue((projeto / "src/cenas/gancho.tsx").is_file())
        self.assertFalse((projeto / "src/cenas/roteiro.json").exists())
        self.assertFalse((projeto / "src/demo").exists())
        self.assertEqual(json.loads((projeto.parent / "roteiro.json").read_text(encoding="utf-8")), roteiro_pequeno())

        # Tratada depois como um vídeo comum, não volta para as cenas vazias do template.
        self.rodar(preparar, "videos/demonstracao")
        self.assertEqual((projeto / "src/cenas/index.ts").read_text(encoding="utf-8"), "// cenas da demonstração\n")


if __name__ == "__main__":
    unittest.main()
