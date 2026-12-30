import importlib
import copy
import unittest

from apoio import SKILL, Teste, frase, roteiro_pequeno

import comum


class Roteiro(Teste):
    def conferir(self, **mudancas):
        roteiro = roteiro_pequeno()
        for campo, valor in mudancas.items():
            if valor is ...:
                del roteiro[campo]
            else:
                roteiro[campo] = valor
        return comum.conferir_roteiro(roteiro)

    def com_frase(self, **mudancas):
        roteiro = roteiro_pequeno()
        roteiro["partes"][1]["frases"][1].update(mudancas)
        return comum.conferir_roteiro(roteiro)

    def test_roteiro_certo(self):
        erros, avisos = self.conferir()
        self.assertEqual(erros, [])
        self.assertEqual(avisos, ["`duracao_alvo` é 10; o formato foi pensado para 45 a 180 segundos."])

    def test_campo_faltando_ou_de_outro_tipo(self):
        self.assertEqual(self.conferir(tema=...)[0], ["falta o campo `tema`."])
        self.assertEqual(self.conferir(duracao_alvo=...)[0], ["falta o campo `duracao_alvo`."])
        self.assertIn("número inteiro", self.conferir(duracao_alvo="90")[0][0])
        self.assertIn("número inteiro", self.conferir(duracao_alvo=True)[0][0])
        self.assertEqual(self.conferir(tema="  ")[0], ["`tema` está vazio."])
        self.assertEqual(self.conferir(partes=[])[0], ["`partes` está vazio."])
        self.assertIn("lista", self.conferir(partes={"tipo": "gancho"})[0][0])
        self.assertIn("objeto", comum.conferir_roteiro([])[0][0])

    def test_valores_que_nao_existem(self):
        self.assertIn("Prontos: escuro.", self.conferir(estilo="bancada")[0][0])
        self.assertIn("9:16", self.conferir(formato="16:9")[0][0])
        roteiro = roteiro_pequeno()
        roteiro["partes"][0]["tipo"] = "abertura"
        self.assertIn('parte 1: `tipo` "abertura" não existe', comum.conferir_roteiro(roteiro)[0][0])

    def test_lista_todos_os_problemas_com_o_lugar(self):
        roteiro = roteiro_pequeno()
        del roteiro["voz"]
        del roteiro["partes"][1]["titulo"]
        roteiro["partes"][1]["frases"][1]["destaque"] = "gravidade"
        del roteiro["partes"][2]["frases"][0]["texto"]
        roteiro["partes"].append("fim")
        erros, _ = comum.conferir_roteiro(roteiro)
        self.assertEqual(erros, [
            "falta o campo `voz`.",
            "parte 2: falta o campo `titulo`.",
            'parte 2, frase 2: `destaque` "gravidade" não aparece no texto.',
            "parte 3, frase 1: falta o campo `texto`.",
            "parte 4: deveria ser um objeto, entre chaves.",
        ])

    def test_destaque(self):
        self.assertEqual(self.com_frase(destaque=None)[0], [])
        self.assertEqual(self.com_frase(texto="O melhor, a “busca binária”, corta.", destaque="busca binária")[0], [])
        self.assertIn("aparece 2 vezes", self.com_frase(texto="A caixa vira caixa.", destaque="caixa")[0][0])
        self.assertIn("aparece 2 vezes", self.com_frase(texto="Caixa vira caixa.", destaque="caixa")[0][0])
        self.assertIn("mais de duas", self.com_frase(texto="Uma a uma demora.", destaque="Uma a uma")[0][0])
        self.assertIn("não aparece", self.com_frase(texto="As caixas caem.", destaque="caixa")[0][0])

    def test_avisos(self):
        self.assertIn("`fala` tem 4 palavras e `texto`, 5", self.com_frase(fala="Essa força é reação.")[1][-1])
        self.assertIn("cabem 23", self.conferir(tema="Um tema comprido demais da conta")[1][0])
        self.assertIn("fora dos 15%", self.conferir(duracao_alvo=60)[1][-1])
        roteiro = roteiro_pequeno()
        roteiro["partes"][0]["titulo"] = "Um título que passa das letras"
        self.assertIn("parte 1: `titulo` tem 30 letras; cabem 28.", comum.conferir_roteiro(roteiro)[1])

    def test_nao_altera_o_que_foi_aprovado(self):
        roteiro = roteiro_pequeno()
        original = copy.deepcopy(roteiro)
        comum.conferir_roteiro(roteiro)
        self.assertEqual(roteiro, original)


class Contas(unittest.TestCase):
    def test_quadro_arredonda_como_o_typescript(self):
        self.assertEqual([comum.quadro(s, 30) for s in (0, 0.016, 0.017, 0.05, 1.91, 10)], [0, 0, 1, 2, 57, 300])

    def test_nomes_das_partes(self):
        partes = [{"tipo": tipo} for tipo in ("gancho", "bloco", "bloco", "erro")]
        self.assertEqual(comum.nomear_partes(partes), ["gancho", "bloco-1", "bloco-2", "erro"])

    def test_momentos_no_destaque_e_no_fim(self):
        palavras = [{"texto": t, "inicio": i, "fim": i + 1.0} for i, t in enumerate(["Uma", "caixa", "cai."])]
        parte = {"id": "gancho", "frases": [
            {"texto": "Uma caixa cai.", "destaque": "caixa", "inicio": 0.0, "duracao": 3.0, "palavras": palavras},
            {"texto": "Uma caixa cai.", "destaque": None, "inicio": 0.0, "duracao": 3.0, "palavras": palavras},
        ]}
        achados = comum.momentos({"partes": [parte]}, 10)
        self.assertEqual([(m.quadro, m.frase) for m in achados], [(15, 1), (29, 1), (15, 2), (29, 2)])


class Arquivos(Teste):
    def test_json_quebrado_diz_a_linha(self):
        (self.trabalho / "roteiro.json").write_text('{\n  "tema": x\n}', encoding="utf-8")
        with self.assertRaisesRegex(comum.Erro, "linha 2"):
            comum.ler_json(self.trabalho / "roteiro.json")

    def test_gravar_nao_deixa_sobras(self):
        alvo = self.trabalho / "a" / "dados.json"
        comum.gravar_json(alvo, {"ação": 1})
        comum.gravar_json(alvo, {"ação": 2})
        self.assertEqual(alvo.read_bytes(), '{\n  "ação": 2\n}\n'.encode())
        self.assertEqual([p.name for p in alvo.parent.iterdir()], ["dados.json"])

    def test_trava_recusa_a_segunda_execucao(self):
        with comum.trava(self.trabalho / "x.trava", "Já está rodando."):
            with self.assertRaises(comum.Erro) as segunda, comum.trava(self.trabalho / "x.trava", "Já está rodando."):
                pass
        self.assertEqual(segunda.exception.codigo, comum.CONTINUA)
        with comum.trava(self.trabalho / "x.trava", "Já está rodando."):
            pass


class Linha(Teste):
    def test_ajuda_e_erros_em_portugues_e_utf8(self):
        for script in sorted((SKILL / "scripts").glob("*.py")):
            if script.stem not in ("comum", "processos", "sessao"):
                with self.subTest(script.name):
                    ajuda = self.rodar(importlib.import_module(script.stem), "--help")
                    self.assertIn("uso:", ajuda)
                    self.assertIn("mostra esta ajuda", ajuda)
                    self.assertNotIn("options:", ajuda)
        self.assertIn("opção desconhecida: --errada",
                      self.rodar_script("preparar.py", "--errada", codigo=2, PYTHONIOENCODING="cp1252"))

    def test_pasta_que_nao_existe(self):
        texto = self.rodar_script("preparar.py", "videos/não existe", codigo=2)
        self.assertIn('Erro: Não achei a pasta "videos/não existe".', texto)


class Folhas(Teste):
    def test_monta_e_troca_as_antigas(self):
        from apoio import TEM_PILLOW

        if not TEM_PILLOW:
            self.skipTest("precisa do Pillow")
        from PIL import Image

        imagem = self.trabalho / "a.png"
        Image.new("RGB", (1080, 1920), "#203040").save(imagem)
        velha = self.trabalho / "conferencia" / "previa-07.jpg"
        velha.parent.mkdir()
        velha.write_bytes(b"velha")
        textos = [(imagem, "0:01,0  gancho, frase 1", frase("Ação, coração e pão: é só isso, você vai ver.")["texto"])]
        folhas = comum.montar_folhas(textos * 9, velha.parent, "previa")
        self.assertEqual([f.name for f in folhas], ["previa-01.jpg", "previa-02.jpg"])
        self.assertFalse(velha.exists())
        with Image.open(folhas[0]) as folha:
            self.assertEqual(folha.size, (1520, 1480))


if __name__ == "__main__":
    unittest.main()
