# Construir a skill `aula-video`

> **Como usar:** coloque este arquivo numa pasta vazia chamada `aula-video-skill`, abra o Claude Code nela e diga:
> `Leia o CONSTRUIR-AULA-VIDEO.md e execute.`

## Sua missão

Construa a skill descrita aqui, teste com um vídeo real de ponta a ponta e instale. Este arquivo é a especificação completa. Se houver README.md, ESTRUTURA.md ou estilo.md na pasta, são apoio; em caso de diferença, vale este arquivo.

## Regras

- Trabalhe nas fases da seção 8, em ordem, com uma lista de tarefas. Só avance quando a verificação da fase passar.
- Nos pontos marcados **PARE**, mostre o resultado e espere a resposta.
- Detecte o sistema (Windows, Linux ou macOS). Escreva os scripts em Python ou Node, sem depender de bash.
- Se faltar Node, Python ou outra coisa no sistema, diga o que é e peça autorização antes de instalar.
- Não publique nada nem faça push sem pedido.
- Os vídeos não copiam marca, nome de série, arroba ou arte de outros criadores.
- Só diga que algo funciona depois de rodar. Para vídeo, olhe os quadros.

## 1. O produto

A pessoa pede um assunto ("quero aprender Docker") e recebe uma videoaula curta, narrada em português do Brasil, em animação 3D, em pé (9:16). A aula ensina o básico, mostra o que muita gente erra e traz um detalhe pouco conhecido.

## 2. Arquivos

```
aula-video-skill/
├── README.md
├── LICENSE                  <- pergunte qual antes de criar (sugira MIT)
├── .gitignore               <- node_modules, videos/, áudios, modelos de voz
└── aula-video/              <- a skill, é esta pasta que se instala
    ├── SKILL.md
    ├── referencias/
    │   ├── formulario.md
    │   ├── roteiro.md
    │   └── estilo.md
    ├── scripts/
    │   ├── requirements.txt
    │   ├── preparar.py      <- cria a pasta do vídeo a partir do template
    │   ├── narrar.py        <- gera os áudios e os tempos
    │   ├── renderizar.py    <- gera o MP4
    │   └── conferir.py      <- extrai quadros para revisão
    └── template/
        ├── package.json
        ├── remotion.config.ts
        └── src/
            ├── index.ts
            ├── Root.tsx
            ├── Aula.tsx
            ├── cenas/       <- uma por parte do roteiro
            ├── tres-d/      <- câmera, luz e peças 3D
            ├── componentes/ <- Cabecalho, Legenda, Rotulo, CartaoDado, CertoErrado
            └── temas/       <- escuro primeiro; claro e bancada depois
```

Cada vídeo gera, na pasta onde a pessoa está trabalhando:

```
videos/<tema>/
├── roteiro.md               <- o que foi aprovado
├── roteiro.json             <- o mesmo, para o código
├── projeto/                 <- cópia do template; áudios em public/audio/
└── aula.mp4
```

## 3. SKILL.md

Frontmatter:

```yaml
---
name: aula-video
description: Cria videoaulas curtas, narradas e em animação 3D sobre qualquer assunto. Use quando a pessoa pedir um vídeo ou uma aula em vídeo sobre um tema, ou quiser aprender um assunto em vídeo.
argument-hint: "[tema]"
---
```

Use `$ARGUMENTS` para o tema e `${CLAUDE_SKILL_DIR}` para chamar os scripts. Deixe o SKILL.md curto, com os detalhes em `referencias/`.

Passo a passo que ele deve mandar seguir:

1. Pegar o tema. Se não veio, perguntar.
2. Fazer o formulário com a ferramenta `AskUserQuestion`, numa rodada só. O que já veio no pedido não é perguntado de novo.
3. Conferir os fatos (com busca na web, se houver) e anotar as fontes no `roteiro.md`.
4. Escrever o roteiro, mostrar e perguntar se a pessoa quer mudar algo. Repetir até ela aprovar. **Antes da aprovação, não gerar áudio nem vídeo.**
5. Criar o `roteiro.json`, narrar, montar as cenas e renderizar.
6. Rodar `conferir.py`, olhar os quadros, corrigir o que estiver errado e informar onde ficou o MP4.

### Formulário

| Pergunta | Opções |
|---|---|
| Seu nível no assunto | Do zero / Já conheço um pouco / Avançado |
| Duração | 1 min / 1 min e meio / 2 min |
| Estilo | Escuro / Claro / Bancada |
| Tom | Direto / Descontraído / Formal |

O formato é 9:16; use 16:9 só se pedirem. Enquanto um estilo não estiver pronto, não o ofereça.

## 4. Roteiro

Exemplo para 1 min e meio (ajuste na mesma proporção):

| Parte | Tempo | O que acontece |
|---|---|---|
| Gancho | 8 s | Uma promessa ou um problema, em uma frase |
| Mapa da aula | 7 s | As peças do assunto aparecem juntas |
| Blocos (3 a 5) | 45 s | Em cada um: problema, solução e nome |
| O que a maioria erra | 15 s | Errado (X vermelho) e certo (marca verde) |
| Detalhe a mais | 8 s | O que pouca gente sabe |
| Recapitulação | 7 s | Visão geral e próximo passo |

- Conte cerca de 160 palavras por minuto.
- Frases curtas. Primeiro a dor, depois a peça que resolve, por último o termo técnico.
- Se o assunto não for uma cadeia de problemas (anatomia, por exemplo), siga um caminho ou passo a passo.
- Número em destaque só se o fato foi conferido.
- O `roteiro.md` mostra, para cada parte, o que é falado e o que aparece na tela.

## 5. `roteiro.json`

```json
{
  "tema": "Docker",
  "estilo": "escuro",
  "formato": "9:16",
  "voz": "pm_alex",
  "velocidade": 0.85,
  "partes": [
    {
      "tipo": "gancho",
      "titulo": "Funciona na minha máquina",
      "frases": [
        {
          "texto": "O programa roda no seu computador e quebra no do colega.",
          "fala": null,
          "destaque": "quebra"
        }
      ],
      "cena": "Dois computadores; o segundo mostra um erro"
    }
  ]
}
```

`texto` é o que vai na legenda. `fala` é opcional e serve para corrigir pronúncia de termo em inglês (por exemplo, `texto` com "Docker" e `fala` com "dóquer"). O `narrar.py` acrescenta o arquivo de áudio e a duração de cada frase.

## 6. Narração e legenda

- Voz: [kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx), gratuita e local, com `lang="pt-br"`. Vozes: `pf_dora` (feminina), `pm_alex` e `pm_santa` (masculinas).
- Modelos: baixe `kokoro-v1.0.onnx` (cerca de 325 MB) e `voices-v1.0.bin` de `https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/` para `~/.cache/aula-video/`, fora do repositório.
- Velocidade: comece em 0.85. Em 1.0 a fala saiu com cerca de 200 palavras por minuto, rápida demais para aula.
- Um WAV por frase. A soma das frases define a duração de cada cena.
- Legenda: 2 a 4 palavras por vez, com a palavra importante destacada. Na primeira versão, divida o tempo da frase pelo tamanho das palavras. Se desencontrar, use `faster-whisper` com `word_timestamps=True`.
- Deixe a geração de voz numa função só, para poder trocar de ferramenta.

## 7. Vídeo

Remotion com `@remotion/three`. Combinação testada (Node 22), com 3D renderizando em 1080x1920:

| Pacote | Versão |
|---|---|
| `remotion`, `@remotion/cli`, `@remotion/three` | 4.0.552 (sempre iguais entre si) |
| `three` | 0.188.0 |
| `@react-three/fiber` | 9.8.2 |
| `react`, `react-dom` | 19.3.1 |

A voz foi testada com Python 3.13 e `kokoro-onnx` 0.7.0.

- Anime com `useCurrentFrame()`, nunca com `useFrame()`.
- `<Sequence>` dentro de `<ThreeCanvas>` precisa de `layout="none"`.
- Em `remotion.config.ts`: `Config.setChromiumOpenGlRenderer('angle')`. Sem placa de vídeo, use `swangle`.
- Áudios em `public/audio/`, carregados com `staticFile()`.
- Cabeçalho, legenda, rótulos e cartões são HTML por cima do 3D. O rótulo acompanha a peça projetando o ponto 3D com a mesma câmera.
- Área segura: nada importante nos 10% do topo nem nos 18% de baixo.
- A câmera se move até a peça de que se está falando.

### Temas (cores de partida)

| Tema | Visual | Cores |
|---|---|---|
| Escuro (fazer primeiro) | Peças isométricas em fundo preto | fundo `#0b0b0d`, destaque `#e8825a`, texto branco |
| Claro | Cenário limpo e corporativo | creme `#eeeae2`, azul-marinho `#17324d`, dourado `#c8a45c` |
| Bancada | Desenho com contornos, mesa de oficina | madeira `#c9965f`, tapete `#2f6fb5` |

Crie por código as peças simples (rack, cabo, chip, contêiner). Para formas orgânicas, use modelos 3D com licença aberta e registre autor e licença em `CREDITOS.md`. Se não houver, avise e proponha um esquema simplificado.

## 8. Fases

1. **Ambiente.** Conferir Node, Python e o que mais for preciso.
2. **Esqueleto.** Pastas, `SKILL.md` e os três arquivos de `referencias/`.
3. **Template.** Tema escuro e componentes. Renderizar uma demonstração de 10 segundos. **PARE** para eu ver.
4. **Voz.** Gerar a mesma frase nas três vozes. **PARE** para eu escolher, e guarde a escolha como padrão.
5. **Primeiro vídeo.** Seguir a própria skill, com formulário e aprovação do roteiro. **PARE** com o MP4 pronto para eu avaliar.
6. **Instalação.** Perguntar se vai para `~/.claude/skills/aula-video/` (todos os projetos) ou `.claude/skills/aula-video/` (só um) e copiar. Testar `/aula-video` numa sessão nova.
7. **Publicação.** README com instalação, uso, limites e licenças (o Remotion é pago para empresas com mais de 3 pessoas). Os temas claro e bancada e o envio ao GitHub ficam para quando eu pedir.

## Pronto quando

- [ ] `/aula-video <tema>` faz o formulário e mostra o roteiro antes de gerar
- [ ] O MP4 sai em 1080x1920, com duração até 15% acima ou abaixo da escolhida
- [ ] Voz, legenda e cena andam juntas
- [ ] Há pelo menos um certo/errado e um detalhe pouco conhecido
- [ ] Nenhum texto cortado, sobreposto ou fora da área segura
- [ ] O repositório não tem `node_modules`, vídeos nem modelos de voz
