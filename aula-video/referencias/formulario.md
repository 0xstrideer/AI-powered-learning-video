# Formulário

Pergunte com `AskUserQuestion`, numa chamada só, antes de pesquisar ou escrever. Quem pergunta é a sessão principal: a ferramenta não existe em subagentes. Se ela não estiver disponível, faça as mesmas perguntas em texto, numa mensagem só.

## Antes de perguntar

Tire as perguntas que o pedido já respondeu:

| A pessoa disse | Já respondido |
|---|---|
| "nunca mexi", "para iniciante" | Nível: Do zero |
| "sei o básico" | Nível: Já conheço um pouco |
| "trabalho com isso todo dia" | Nível: Avançado |
| "de um minuto", "uns dois minutos" | Duração |
| "sem enrolação" | Tom: Direto |
| "bem-humorado" | Tom: Descontraído |
| "linguagem formal" | Tom: Formal |

- Vale só o que foi dito. "Quero aprender Docker" traz o tema, não o nível.
- Se já veio tudo, não abra o formulário: diga em uma linha o que entendeu e siga.
- Formato e voz não são perguntas. Use 9:16 e a voz do modelo em `referencias/roteiro.md`; mude só se a pessoa pedir.

## As perguntas

Troque `{tema}` pelo assunto e mande só as que faltam. Não crie a opção "Outro": a ferramenta já acrescenta. Se o vídeo é para outra pessoa, pergunte o nível de quem vai assistir.

```json
{
  "questions": [
    {
      "header": "Nível",
      "question": "Quanto você já sabe sobre {tema}?",
      "multiSelect": false,
      "options": [
        { "label": "Do zero", "description": "Cada palavra nova é explicada na hora, com exemplos do dia a dia." },
        { "label": "Já conheço um pouco", "description": "Pula a apresentação e mostra como as partes se ligam." },
        { "label": "Avançado", "description": "Vai direto ao que acontece por dentro e aos erros difíceis de notar." }
      ]
    },
    {
      "header": "Duração",
      "question": "Quanto tempo o vídeo deve ter?",
      "multiSelect": false,
      "options": [
        { "label": "1 min", "description": "Só o essencial, em 3 pontos." },
        { "label": "1 min e meio", "description": "O mais equilibrado: 4 pontos, com espaço para exemplo." },
        { "label": "2 min", "description": "Cobre mais: 5 pontos, com o erro comum bem explicado." }
      ]
    },
    {
      "header": "Tom",
      "question": "Como a narração deve falar?",
      "multiSelect": false,
      "options": [
        { "label": "Direto", "description": "Frases curtas, sem rodeio nem brincadeira." },
        { "label": "Descontraído", "description": "Como um colega explicando, com comparações leves." },
        { "label": "Formal", "description": "Linguagem de treinamento, com os nomes oficiais." }
      ]
    }
  ]
}
```

## Estilo

Estilos prontos: **escuro**

Com um estilo só, não pergunte nem cite os outros: use `"estilo": "escuro"`. Se a pessoa pedir claro ou bancada, diga que ainda não existe, que o vídeo sairá no escuro, e siga.

A pergunta volta quando houver dois estilos prontos. Um estilo está pronto quando o tema existe em `template/src/temas/` e a pessoa aprovou uma demonstração renderizada com ele. Aí acrescente o nome na linha acima e ponha esta pergunta entre Duração e Tom, só com as opções prontas:

```json
{
  "header": "Estilo",
  "question": "Qual visual você prefere?",
  "multiSelect": false,
  "options": [
    { "label": "Escuro", "description": "Peças 3D em fundo preto. Bom para tecnologia e para ver como algo é por dentro." },
    { "label": "Claro", "description": "Cenário limpo em creme e azul-marinho. Bom para empresa e para mostrar lugares." },
    { "label": "Bancada", "description": "Desenho com contornos numa mesa de oficina. Bom para montagem e passo a passo." }
  ]
}
```

## Se a resposta for "Outro"

Chega o texto que a pessoa digitou, no lugar da opção.

| Pergunta | O que fazer |
|---|---|
| Nível | Use o mais próximo dos três e aproveite o resto nos exemplos. "Programo, mas nunca usei Docker" é Do zero, com exemplos de quem programa. |
| Duração | De 1 a 3 min, aceite e siga a proporção de `referencias/roteiro.md`. Com menos, não cabem 3 blocos, o erro e o detalhe; com mais, o assunto pede dois vídeos. Nesses casos, explique e proponha a opção mais próxima. |
| Tom | Siga a descrição. Frase curta e fato conferido continuam valendo. |
| Estilo | Use o pronto mais parecido e diga o que não vai sair como pedido. |

- "Tanto faz", ou formulário fechado sem resposta: use Do zero, 1 min e meio e Direto, e avise.
- Resposta que deixa dúvida: não reabra o formulário. Escreva no topo do roteiro como entendeu; a pessoa corrige na aprovação.

## O que cada resposta muda

| Resposta | No roteiro | No vídeo |
|---|---|---|
| Do zero | No máximo um termo novo por bloco, explicado na mesma frase. O erro é de quem está começando. | Uma peça por vez, grande. Rótulo com nome e função. |
| Já conheço um pouco | Não explica o que é o assunto; mostra como as partes se ligam e por quê. O erro é um hábito ruim de quem já usa. | A câmera segue o caminho de uma peça à outra. |
| Avançado | Começa num problema que só aparece com o uso. O erro é do tipo que passa no teste e quebra depois. O detalhe surpreende quem já usa. | Peças abertas, para ver por dentro. Cartões com números. |
| 1 min, 1 min e meio, 2 min | 3, 4 ou 5 blocos, com as metas de palavras de `referencias/roteiro.md`. | Mais blocos são mais peças em cena e mais paradas da câmera. |
| Direto | Verbo na frente: "Embale o programa com tudo o que ele usa." | Só a peça e o que ela faz. |
| Descontraído | Uma comparação leve por bloco, sem gíria que envelhece: "Leve o programa com tudo junto, como uma marmita." | A comparação aparece em cena: falou em marmita, mostre a marmita. |
| Formal | Sem "a gente", com o nome oficial: "O programa é empacotado com suas dependências." | Rótulo com o termo oficial; norma no cartão, se houver. |
| Escuro | Fala de objetos: peça, placa, caixa. | Peças isométricas em fundo preto, destaque laranja. |
| Claro | Pode andar por um lugar: sala, escritório, prédio. | Cenário limpo, em creme e azul-marinho. |
| Bancada | Verbos de montagem: encaixe, gire, aperte. | Mesa de oficina, desenho com contornos. |

Anote as respostas no topo do `roteiro.md` do vídeo e passe as mesmas ao pesquisador e ao roteirista.
