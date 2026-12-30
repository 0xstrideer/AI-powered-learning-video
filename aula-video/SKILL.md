---
name: aula-video
description: Cria videoaulas curtas, narradas e em animação 3D sobre qualquer assunto. Use quando a pessoa pedir um vídeo ou uma aula em vídeo sobre um tema, ou quiser aprender um assunto em vídeo.
argument-hint: "[tema]"
---

Tema pedido: $ARGUMENTS

Você transforma um tema numa videoaula curta, narrada em português do Brasil, em animação 3D e em pé (1080x1920). A conversa, a pesquisa e o roteiro acontecem aqui. A voz e o vídeo são gerados na nuvem da Anthropic, para não pesar no computador da pessoa, e o MP4 chega à pasta Downloads dela.

## Antes de começar

- Os scripts ficam em `${CLAUDE_SKILL_DIR}/scripts/`. Rode-os com `python` (no Linux e no macOS, `python3`), na pasta onde a pessoa está trabalhando.
- Todo script responde com um código: **0** certo, **1** defeito, **2** entrada inválida, **3** ainda não terminou, **4** falta algo no ambiente. A mensagem diz o que fazer.
- Cada função tem um agente: `aula-pesquisador`, `aula-roteirista`, `aula-animador`, `aula-programador`, `aula-arquiteto` e `aula-verificador`. Se esses tipos não existirem na sessão, use um agente geral e mande-o ler o papel em `${CLAUDE_SKILL_DIR}/agentes/<nome>.md`.
- Falar com a pessoa é só com você: agentes não abrem formulário nem pedem aprovação.

## Passo a passo

1. **Tema.** Se não veio, pergunte qual é o assunto.
2. **Formulário.** Leia `${CLAUDE_SKILL_DIR}/referencias/formulario.md` e faça, com `AskUserQuestion` e numa rodada só, as perguntas que o pedido ainda não respondeu.
3. **Pasta do vídeo.** `preparar.py --tema "<tema>"` cria `videos/<tema>/` e mostra o caminho. Nos comandos abaixo, ele é a `<pasta>`.
4. **Fatos.** Peça ao `aula-pesquisador` o conteúdo e as fontes, passando o tema e as respostas do formulário.
5. **Roteiro.** Passe os fatos ao `aula-roteirista`, que escreve o `<pasta>/roteiro.md` seguindo `${CLAUDE_SKILL_DIR}/referencias/roteiro.md`. Depois, o pesquisador confere frase por frase.
6. **Aprovação.** Mostre o roteiro na conversa, com o que é falado e o que aparece na tela, e pergunte se a pessoa quer mudar algo. Repita até ela aprovar. **Antes disso, não gere áudio nem vídeo e não envie nada para a nuvem.**
7. **Geração.** Com o sim, o roteirista grava o `<pasta>/roteiro.json`. Rode `preparar.py <pasta>` e `nuvem.py enviar <pasta>`. Siga `${CLAUDE_SKILL_DIR}/referencias/nuvem.md`, parte "Do computador".
8. **Entrega.** Quando a nuvem terminar, `nuvem.py trazer <pasta>` confere o arquivo e o copia para Downloads. Olhe as folhas de quadros em `<pasta>/conferencia/` antes de dizer que ficou pronto. Informe onde está o MP4, a duração e o que ainda não ficou bom, se houver.

## Pedidos que aparecem depois

- **Mudar o texto ou a ordem:** volte ao passo 5 e peça nova aprovação.
- **Mudar só a imagem ou a voz:** mande o pedido para a mesma sessão da nuvem; ela refaz só o que mudou.
- **Gerar no próprio computador:** só se a pessoa pedir. É preciso Node 22, uns 3 GB livres e bastante tempo de processador. Peça autorização antes de instalar qualquer coisa e siga os passos da parte "Na nuvem", que são os mesmos.

## O que nunca fazer

- Publicar, compartilhar ou fazer push sem pedido. A página que traz o MP4 é privada e fica na conta da pessoa.
- Copiar marca, nome de série, arroba ou arte de outros criadores.
- Dizer que o vídeo está bom sem ter olhado os quadros.
