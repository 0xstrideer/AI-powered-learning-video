# Guia do roteiro

Este arquivo é o guia: não ponha nele o roteiro de um vídeo. O de cada vídeo vai em `videos/<tema>/roteiro.md` e, só depois de aprovado, em `videos/<tema>/roteiro.json`. Antes da aprovação, nada de áudio nem vídeo.

## Partes e tempos

| Parte | `tipo` | 1 min | 1 min e meio | 2 min | O que acontece |
|---|---|---|---|---|---|
| Gancho | `gancho` | 5 s, 13 palavras | 8 s, 21 | 11 s, 29 | Um problema ou uma promessa, numa frase. Se sobrar tempo, outra diz o que vem. |
| Mapa da aula | `mapa` | 5 s, 13 | 7 s, 19 | 9 s, 24 | As peças aparecem juntas, ainda sem nome. Diga quantas são. |
| Blocos | `bloco` | 30 s, 80 (3 blocos) | 45 s, 120 (4 blocos) | 60 s, 160 (5 blocos) | Em cada um: dor, peça, nome. |
| O que a maioria erra | `erro` | 10 s, 28 | 15 s, 40 | 20 s, 54 | O errado, o que ele causa e o certo. |
| Detalhe a mais | `detalhe` | 5 s, 13 | 8 s, 21 | 11 s, 29 | O que pouca gente sabe. |
| Recapitulação | `recapitulacao` | 5 s, 13 | 7 s, 19 | 9 s, 24 | Todas as peças juntas, agora com nome, e o próximo passo. |
| **Total** | | **60 s, 160** | **90 s, 240** | **120 s, 320** | |

- A conta é de 160 palavras por minuto, na velocidade 0.85, já com as pausas. Se o áudio medido vier em outro ritmo, corrija esta tabela.
- O total falado fica a até 10% da meta. O vídeo pode variar 15%; a diferença é folga para a voz.
- Cada bloco tem umas 30 palavras, nunca menos de 24. Dentro disso, podem ser de 3 a 5. Não coube? Tire uma peça, não a explicação.
- Outra duração: 160 palavras por minuto, divididas em 9% gancho, 8% mapa, 50% blocos, 16% erro, 9% detalhe e 8% recapitulação.
- Conte frase por frase e some. Sigla soletrada (API, SSD) vale por duas.

## Como a aula avança

1. **A pessoa constrói.** "Você" faz, e cada bloco acrescenta uma peça ao que já estava lá.
2. **A solução de um bloco abre o problema do próximo.** Embalou o programa? Falta levar o pacote até a outra máquina.
3. **Dentro do bloco:** dor, peça, nome. Se sobrar tempo, o resultado: como era e como ficou.
4. **O erro tem consequência:** o que a pessoa faz, o que acontece, o jeito certo.
5. **O fim aponta para a frente:** algo para fazer hoje ou a pergunta da próxima aula. Não peça curtida nem inscrição.

## Escrita

É texto para ser ouvido.

| Regra | Assim não | Assim sim |
|---|---|---|
| Comece pelo problema, sem saudação | Olá! Hoje vamos falar de Docker. | O programa roda no seu computador e quebra no do colega. |
| O nome vem por último | A imagem é um pacote com as dependências. | Você embala o programa com tudo o que ele usa. Esse pacote é a imagem. |
| Uma ideia por frase | O contêiner, criado a partir da imagem, roda isolado, o que evita conflitos. | O contêiner nasce da imagem. Ele roda separado dos outros. |
| Fale como numa conversa | Deve-se verificar a compatibilidade. | Veja antes se as peças combinam. |
| Diga o que dá para ver | Isso melhora a performance. | A página abre na hora. |
| Explique o termo na mesma frase | Crie um volume. | Crie um volume, uma pasta que fica fora do contêiner. |
| O erro mostra o estrago | Cuidado com os dados. | Errado: guardar o banco dentro do contêiner. Apagou, perdeu tudo. |
| Fato no lugar de suspense | Você não vai acreditar neste segredo! | O contêiner usa o núcleo da máquina onde roda. |
| A imagem mostra, a fala explica | Como você pode ver aqui na tela... | O segundo quebra. A versão dele é outra. |

- De 5 a 14 palavras por linha do roteiro. Cada linha vira um áudio, e a voz piora em trecho muito curto: junte frases pequenas na mesma linha.
- Corte "basicamente", "simplesmente", "vale lembrar" e "é importante destacar".
- Use só ponto, vírgula, dois-pontos e interrogação. Parêntese, barra e símbolo atrapalham a voz e a legenda.
- Número vai por extenso na frase ("sete mil") e em algarismo no cartão da tela ("7.000"). Sem fonte, sem número.

## Quando o assunto não é uma cadeia de problemas

Troque a dor pela pergunta que a pessoa faria ali ("e agora, para onde vai?"). O `tipo` continua `bloco`, e as outras partes não mudam.

| Assunto | Siga | Em cada bloco |
|---|---|---|
| Algo que circula: sangue, digestão, um pedido na internet | O caminho, do começo ao fim | Onde chegou, o que muda ali, como se chama |
| Algo que se faz: receita, montagem, instalação | O passo a passo | O que fazer, como saber que deu certo, nome da peça |
| Partes de um todo: corpo, motor, empresa | De fora para dentro ou da maior para a menor | Onde fica, o que faz, como se chama |
| Algo que mudou: história, uma invenção | A linha do tempo | Como era, o que mudou, nome ou data |
| Dois parecidos: RAM e SSD | Uma situação por bloco | Qual se sai melhor nela e por quê |

- Nesses casos o mapa já pode mostrar os nomes: são as paradas do caminho.
- Não há erro de prática? Desfaça uma crença. Errado: o sangue das veias é azul. Certo: ele é sempre vermelho.

## O que escrever em "Na tela"

- Uma ação por linha: o que entra, encaixa, muda de cor ou quebra. "A caixa se fecha", não "cena dinâmica".
- O mesmo objeto do começo ao fim. Errado em vermelho com X; certo em verde com marca.
- Texto de rótulo e de cartão entre aspas, na forma final.
- Prefira formas simples, como caixa, cabo e chip. Corpo, planta e bicho pedem um modelo 3D de licença aberta; se não houver, viram esquema simplificado. Avise a pessoa ao mostrar o roteiro.

## Modelo do `roteiro.md` do vídeo

Cada linha da tabela é um áudio e um momento da cena.

````markdown
# Docker

- Nível: Do zero. Duração: 1 min e meio. Estilo: escuro. Tom: Direto.
- Falado: 238 palavras, cerca de 1 min 29 s.

## 1. Gancho: Funciona na minha máquina (18 palavras)

| Falado | Na tela |
|---|---|
| O programa roda no seu computador e quebra no do colega. | Dois computadores. O da direita fica vermelho, com X. |
| O Docker resolve isso com quatro peças. | Quatro formas apagadas descem entre os dois. |

(2. Mapa, no mesmo formato)

## 3. Bloco 1: Cada máquina é diferente (33 palavras)

| Falado | Na tela |
|---|---|
| Seu programa depende de versões certas de tudo em volta. | Cubos coloridos se encaixam no programa. |
| Na outra máquina, elas são diferentes. | Cubos de outro tamanho não encaixam. |
| Então você embala o programa com tudo o que ele usa. | Uma caixa se fecha com o programa e os cubos certos. |
| Esse pacote fechado é a imagem. | A caixa acende. Rótulo: "Imagem: o programa embalado". |

(demais partes, no mesmo formato)

## Fontes

| O que o vídeo afirma | Fonte | Consulta |
|---|---|---|
| Apagar o contêiner apaga os dados dele | https://docs.docker.com/engine/storage/ | 29/12/2026 |
````

Toda afirmação tem uma linha em Fontes, inclusive a que só aparece na tela. Sem fonte, ela sai do vídeo.

## Modelo do `roteiro.json`

```json
{
  "tema": "Docker",
  "duracao_alvo": 90,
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
        },
        {
          "texto": "O Docker resolve isso com quatro peças.",
          "fala": "O dóquer resolve isso com quatro peças.",
          "destaque": "quatro"
        }
      ],
      "cena": "1: dois computadores; o da direita fica vermelho, com X. 2: quatro formas apagadas descem entre os dois."
    }
  ]
}
```

| Campo | O que vai nele |
|---|---|
| `tema` | O assunto, como deve aparecer na tela. |
| `duracao_alvo` | A duração escolhida no formulário, em segundos: `60`, `90` ou `120`. O vídeo pronto é medido por ela. |
| `estilo` | `escuro`, `claro` ou `bancada`. Só os prontos, listados em `formulario.md`. |
| `formato` | `9:16`. `16:9` só se a pessoa pediu. |
| `voz` | A do modelo acima é a padrão. As vozes são `pf_dora` (feminina), `pm_alex` e `pm_santa` (masculinas). |
| `velocidade` | `0.85`. Passou do tempo? Corte palavras, não acelere a voz. |
| `partes` | As partes na ordem do vídeo. Cada uma é uma cena. |
| `tipo` | `gancho`, `mapa`, `bloco`, `erro`, `detalhe` ou `recapitulacao`. Um `bloco` para cada peça. |
| `titulo` | O cabeçalho da cena, com até 4 palavras. No bloco é a dor ou a pergunta, não o nome: o nome aparece no rótulo, quando for dito. |
| `frases` | As linhas da tabela, na mesma ordem. Cada uma vira um áudio. |
| `texto` | O que vai na legenda, com a grafia correta. |
| `fala` | A frase inteira como a voz deve ler, ou `null`. Tem o mesmo número de palavras do `texto`, para a legenda não se perder. |
| `destaque` | A palavra mais importante do `texto`, copiada igual. Escolha uma que apareça só uma vez na frase. Pode ser um nome de duas palavras seguidas, como "busca binária". |
| `cena` | A coluna "Na tela", com o número da linha antes de cada trecho. |

O `narrar.py` grava os áudios e os tempos em outro arquivo, o `narrado.json`. O `roteiro.json` fica como a pessoa aprovou.

## Pronúncia

Antes da voz, um leitor (o espeak-ng) transforma o texto em sons, com as regras do português. Quando ele errar um termo, copie a frase inteira em `fala` e troque só o termo. Preencha `fala` quando houver:

- termo em inglês que não esteja na lista de "não precisa";
- sigla que se lê como palavra (RAM, JSON) ou só com letras de número romano (CI sai "cento e um"; escreva `cê-i`);
- número colado em nome (IPv4: `i-pê-vê-quatro`);
- palavra portuguesa de dois sons, se a voz escolher o errado (a sede da empresa: `séde`).

Não precisa:

- sigla em maiúsculas de até três letras (API, SSD, GPU) ou sem vogal (HTML): o leitor soletra sozinho;
- backup, download, upload, software, hardware, login, mouse, token, driver, link, chip, site, web, e-mail, Google, Linux e Windows: o leitor já sabe. O plural "sites" ele erra: `sáitis`.

| Termo | Na `fala` | Termo | Na `fala` | Termo | Na `fala` |
|---|---|---|---|---|---|
| back-end | béque-ende | deploy | diplói | Kubernetes | cubernétis |
| browser | bráuzer | Docker | dóquer | machine learning | machine lârnim |
| bug | bâgue | firewall | fáier-uóu | prompt | prômpte |
| byte | baite | framework | freime-uorque | Python | páiton |
| cache | quéche | front-end | fronte-ende | RAM | rã |
| cloud | claude | Git | guite | React | riécte |
| cluster | clâster | GitHub | guite-râbe | streaming | istrímim |
| commit | comite | JavaScript | djava-iscripte | switch | suítche |
| cookie | cuque | JSON | djeisson | Wi-Fi | uai-fai |

Para um termo novo, escreva como se fosse português: acento na sílaba forte, `e` no fim quando o som é um "i" fraco, `r` no começo para o som do "h" inglês (host: `rouste`) e hífen entre os pedaços, para continuar valendo por uma palavra.

**Nenhuma grafia foi ouvida ainda.** Elas seguem as regras escritas do leitor, mas só o ouvido confirma. No primeiro áudio com a voz escolhida, peça à pessoa que ouça os termos do vídeo; depois, corrija esta tabela.

## Antes de mostrar à pessoa

- [ ] O total está a até 10% da meta, e nenhum bloco tem menos de 24 palavras.
- [ ] A primeira frase prende sozinha, sem saudação.
- [ ] Em cada bloco, o nome só aparece depois da dor e da peça, inclusive no título e na tela.
- [ ] Há um errado com consequência, o certo ao lado e um detalhe que pouca gente sabe.
- [ ] Toda afirmação e todo número têm fonte.
- [ ] Cada linha tem de 5 a 14 palavras e uma ação na tela.
- [ ] O nível e o tom são os escolhidos. No Do zero, nenhum termo ficou sem explicação.
- [ ] Lido em voz alta, nada trava nem soa a texto escrito.
- [ ] Português correto, sem nome de canal, de série ou arroba de ninguém.

Mostre as tabelas na conversa, não só o caminho do arquivo. Diga a duração estimada e as dúvidas que sobraram, e pergunte o que a pessoa quer mudar.
