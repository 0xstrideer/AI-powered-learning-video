"""Faz de conta que é o Claude Code. A variável CLAUDE_FALSO diz o que acontece:
    criar       cria a sessão, como quem já respondeu às perguntas
    recusar     a pessoa disse não
    perguntar   mostra a primeira pergunta e espera uma resposta
    falhar      não aceita a mensagem
Com -p, anota os argumentos em `mensagem.json` e responde em JSON.
"""
import json
import os
import sys
from pathlib import Path

PERGUNTA = ("\x1b[0m\x1b[0K\x1b]0;claude\x07\x1b[?25l\n\x1b[0;33mTrust\x1b[1Cthis folder?\x1b[0m\x1b[0K\n\n"
            "  > No, exit\x1b[0K\n    Yes, I trust this folder\x1b[0K\n\n  enter to confirm · esc to cancel\x1b[0K")
SESSAO = "session_01AbCdEfGhIjKlMnOpQrStUv"
CRIADA = (f"\x1b[0m\x1b[0K\x1b]0;claude\x07\x1b]0;\x07Created cloud session: aula-video-teste\x1b[0K\x1b[?25l\n"
          f"View: https://claude.ai/code/{SESSAO}?from=cli&m=0\x1b[0K\nResume with: claude --teleport {SESSAO}\x1b[0K\n")


def main() -> None:
    modo = os.environ.get("CLAUDE_FALSO", "criar")
    if "-p" in sys.argv:
        Path("mensagem.json").write_text(json.dumps(sys.argv[1:]), encoding="utf-8")
        if modo == "falhar":
            print(json.dumps({"ok": False, "session_id": "x", "error": "session is archived"}))
            sys.exit(1)
        print(json.dumps({"ok": True, "session_id": SESSAO, "url": f"https://claude.ai/code/{SESSAO}"}))
        return

    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        sys.exit("Error: --cloud requires an interactive terminal")
    Path(os.environ["CLAUDE_FALSO_ANOTA"]).write_text(json.dumps([os.getcwd(), *sys.argv[1:]]), encoding="utf-8")
    texto = {"criar": CRIADA, "recusar": "Nothing was uploaded and no cloud session was started.\n",
             "perguntar": PERGUNTA, "falhar": "Error: you are not signed in\n"}[modo]
    if sys.platform == "win32":
        import re

        texto = re.sub(r"\x1b\][^\x07]*\x07|\x1b\[[0-9;?]*[A-Za-z]", "", texto)
    sys.stdout.write(texto)
    sys.stdout.flush()
    if modo == "perguntar":
        sys.stdin.readline()


main()
