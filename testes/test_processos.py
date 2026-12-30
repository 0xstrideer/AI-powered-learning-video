import os
import subprocess
import sys
import textwrap
import time
import unittest

from apoio import WINDOWS, Teste

import processos

# Um processo que não cai com o pai, ignora o pedido educado de fechar e avisa, num arquivo, que continua vivo.
TEIMOSO = """
import signal, sys, time
signal.signal(signal.SIGTERM, signal.SIG_IGN)
while True:
    with open(sys.argv[1], "a") as arquivo:
        arquivo.write(".")
    time.sleep(0.05)
"""

PAI = f"""
import subprocess, sys, time
solto = dict(creationflags=0x200) if sys.platform == "win32" else dict(start_new_session=True)
subprocess.Popen([sys.executable, "-c", {TEIMOSO!r}, sys.argv[1]], **solto)
print("ação", flush=True)
time.sleep(60)
"""


class Processos(Teste):
    def setUp(self):
        super().setUp()
        self.registro = self.trabalho / "saída" / "registro.txt"
        self.vivo = self.trabalho / "vivo.txt"

    def abrir(self, codigo, *argumentos, **opcoes):
        comando = [sys.executable, "-c", textwrap.dedent(codigo), *map(str, argumentos)]
        return processos.Processo(comando, self.registro, self.trabalho, **opcoes)

    def esperar_nascer(self):
        limite = time.monotonic() + 15
        while not self.vivo.exists() and time.monotonic() < limite:
            time.sleep(0.05)
        self.assertTrue(self.vivo.exists(), "o neto nem chegou a abrir")

    def conferir_que_parou(self):
        time.sleep(0.2)
        antes = self.vivo.stat().st_size
        time.sleep(0.4)
        self.assertEqual(self.vivo.stat().st_size, antes, "o neto continuou rodando")

    def test_codigo_registro_pasta_e_ambiente(self):
        processo = self.abrir("import os, sys; print(os.getcwd() == sys.argv[1], os.environ['COR'], "
                              "os.environ['NO_COLOR']); sys.exit(7)", self.trabalho, ambiente={"COR": "azul"})
        self.assertEqual(processo.esperar(), 7)
        self.assertEqual(self.registro.read_text().split(), ["True", "azul", "1"])

    def test_entrada(self):
        processo = self.abrir("import sys; print(len(sys.stdin.buffer.read()))", com_entrada=True)
        with processo.popen.stdin as entrada:
            entrada.write(b"x" * 100_000)
        self.assertEqual(processo.esperar(), 0)
        self.assertEqual(self.registro.read_text().strip(), "100000")

    def test_limite_leva_o_neto_solto_e_teimoso(self):
        processo = self.abrir(PAI, self.vivo)
        self.esperar_nascer()
        self.assertIsNone(processo.esperar(time.monotonic()))
        self.assertIsNotNone(processo.popen.poll())
        self.conferir_que_parou()

    def test_encerra_varios_e_so_eles(self):
        alheio = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
        self.addCleanup(alheio.wait)
        self.addCleanup(alheio.kill)
        abertos = [self.abrir("import time; time.sleep(60)") for _ in range(3)]
        pronto = self.abrir("pass")
        pronto.esperar()
        processos.encerrar([*abertos, pronto])
        self.assertTrue(all(processo.popen.poll() is not None for processo in abertos))
        self.assertEqual(pronto.codigo(), 0)
        self.assertIsNone(alheio.poll())

    def test_ctrl_c_na_espera_fecha_o_programa(self):
        processo = self.abrir(PAI, self.vivo)
        self.esperar_nascer()

        dormir, interrompidos = time.sleep, []

        def dormir_mal(segundos):  # interrompe só a primeira espera
            if not interrompidos:
                interrompidos.append(segundos)
                raise KeyboardInterrupt
            dormir(segundos)

        self.trocar(processos.time, "sleep", dormir_mal)
        with self.assertRaises(KeyboardInterrupt):
            processo.esperar()
        self.assertIsNotNone(processo.popen.poll())
        self.conferir_que_parou()

    @unittest.skipUnless(WINDOWS, "o Job Object é do Windows")
    def test_se_o_script_morrer_os_programas_caem_junto(self):
        script = ("import sys, time; sys.path.insert(0, sys.argv[1]); from pathlib import Path; import processos; "
                  f"processos.Processo([sys.executable, '-c', {PAI!r}, sys.argv[2]], Path(sys.argv[3])); time.sleep(60)")
        morto = subprocess.Popen([sys.executable, "-c", script, os.path.dirname(processos.__file__), self.vivo,
                                  self.registro])
        self.esperar_nascer()
        morto.kill()
        morto.wait()
        self.conferir_que_parou()

    @unittest.skipUnless(WINDOWS, "o taskkill é do Windows")
    def test_sem_job_usa_o_taskkill(self):
        self.trocar(processos, "_criar_job", lambda _: None)
        processo = self.abrir("import time; time.sleep(60)")
        processos.encerrar([processo])
        self.assertIsNotNone(processo.popen.poll())


if __name__ == "__main__":
    unittest.main()
