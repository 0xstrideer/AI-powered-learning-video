# aula-video

Uma skill do Claude Code que transforma um tema em videoaula curta: narrada em português do Brasil, em animação 3D e em pé (1080x1920), pronta para o celular.

```
/aula-video Docker
```

O Claude faz três perguntas (nível, duração e tom), pesquisa o assunto, escreve o roteiro e mostra para você. Depois do seu sim, gera a voz e o vídeo na nuvem da Anthropic e deixa o MP4 na sua pasta Downloads.

Toda aula ensina o básico, mostra um erro comum com o jeito certo e traz um detalhe que pouca gente conhece.

## O que é preciso

- Claude Code com login do claude.ai e acesso às sessões na nuvem
- Python 3.10 ou mais novo
- Git

Voz, navegador e render ficam na nuvem. Nada disso é instalado no seu computador.

## Instalação

Copie a pasta `aula-video/` e os agentes:

| Para usar em | Skill | Agentes |
|---|---|---|
| Todos os projetos | `~/.claude/skills/aula-video/` | `~/.claude/agents/` |
| Um projeto só | `.claude/skills/aula-video/` | `.claude/agents/` |

Os agentes são os arquivos de `aula-video/agentes/`. Depois de copiar, abra uma sessão nova do Claude Code.

## Primeiro uso

Na primeira vez, abre uma janela de terminal do Claude Code com duas perguntas: se você confia na pasta `~/.cache/aula-video/nuvem` e se pode enviá-la à Anthropic. Sem o "sim", nada sai do seu computador, e a nuvem não tem como gerar o vídeo.

Cada envio leva o código da skill, o roteiro e o projeto daquele vídeo. O MP4 volta por uma página privada da sua conta, que só você abre. Em cada vídeo, a sessão da nuvem pede **um clique seu** no primeiro minuto, para poder pôr arquivos nessa página. Depois dele, o resto segue sozinho.

## Os agentes

| Agente | Função |
|---|---|
| `aula-pesquisador` | Levanta e confere os fatos, com fontes |
| `aula-roteirista` | Escreve o roteiro |
| `aula-animador` | Cria as cenas, a câmera e as peças 3D |
| `aula-verificador` | Procura defeitos no vídeo e no código, sem mexer em nada |
| `aula-arquiteto` | Decide a estrutura, o desempenho e a qualidade |
| `aula-programador` | Programa os scripts e o template |

## Arquivos de cada vídeo

```
videos/<tema>/
├── roteiro.md        o que você aprovou, com as fontes
├── roteiro.json      o mesmo, para o código
├── projeto/          as cenas, que dá para editar
├── conferencia/      folhas com os quadros do vídeo
└── aula.mp4          também copiado para Downloads
```

## Limites

- Só o estilo escuro está pronto. Os estilos claro e bancada ainda não existem.
- O formato é 9:16.
- Formas orgânicas, como corpo humano e plantas, saem como esquema simplificado quando não há modelo 3D de licença aberta.
- A voz é sintética e pode errar termos em inglês. O roteiro tem um campo para corrigir a pronúncia.
- O uso da nuvem conta nos limites do seu plano do Claude.

## Licenças

O código deste repositório é MIT (veja `LICENSE`). As peças usadas têm licença própria:

| Peça | Licença |
|---|---|
| [Remotion](https://www.remotion.dev/docs/license) | Gratuito para pessoas, organizações sem fins lucrativos e empresas com até 3 funcionários. **Empresas maiores precisam de licença paga.** |
| `@remotion/three`, three.js, React, React Three Fiber | MIT |
| Archivo e IBM Plex Mono (fontes) | SIL Open Font License 1.1 |
| Kokoro, modelo e vozes | Apache 2.0 |
| kokoro-onnx | MIT |
| espeak-ng e phonemizer, usados pela voz | GPL 3.0 |

Nenhuma delas vem dentro deste repositório: são baixadas na hora de gerar o vídeo.

Como as partes se encaixam: [ESTRUTURA.md](ESTRUTURA.md).
