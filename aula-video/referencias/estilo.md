# Estilo visual

Leia antes de montar as cenas de cada vídeo. A demonstração, em `template/src/demo/`, segue este guia e serve de exemplo. Os campos citados aqui, como `foco` e `tons`, estão em `src/tipos.ts`.

As medidas são do quadro de 1080x1920. Os tempos estão em quadros, a 30 por segundo; no código, escreva `seg(n / 30)`, para o ritmo não mudar se o `fps` mudar.

Só o tema **escuro** está definido. Claro e bancada ainda não existem; o que já se sabe deles está no fim.

As medidas foram testadas em esboço parado, ainda não em render. Depois da primeira demonstração, corrija aqui o que mudar.

## 1. A ideia: uma maquete

Todo assunto vira uma maquete sobre uma mesa escura, vista de cima e de canto. A aula monta, mexe ou conserta essa maquete, e ela é a mesma do começo ao fim.

- **A peça explica, o texto confirma.** Sem som, a imagem ainda conta a história.
- **Laranja quer dizer "olhe aqui".** Uma coisa laranja por vez na maquete, e é dela que a frase fala. O resto fica neutro.
- **Cor tem sentido fixo.** Laranja é atenção, verde é certo, vermelho é errado. Nenhuma delas entra como enfeite.
- **A cena mostra o que a frase diz.** Se a frase fala em seis cortes, seis peças acendem.

## 2. O quadro

| Zona | x | y | O que vai |
|---|---|---|---|
| Livre, em cima | 0 a 1080 | 0 a 192 | Só o fundo |
| Cabeçalho | 96 a 984 | 198 a 322 | Tema, trilha e título |
| Palco | 0 a 1080 | 330 a 1400 | O 3D. Centro em y=865 |
| Palco com cartão | 0 a 1080 | 330 a 1120 | O 3D. Centro em y=725 |
| Cartão | 96 a 984 | 1136 a 1392 | `CartaoDado` ou `CertoErrado`, nunca os dois |
| Legenda | 140 a 940 | 1440 a 1560 | Uma linha |
| Livre, embaixo | 0 a 1080 | 1574 a 1920 | Só o fundo |

- **O 3D nunca passa por trás de texto.** O palco é uma janela com máscara (`mask-image`): 70 px de degradê em cima e 70 px embaixo. Nas laterais a peça sai do quadro sem degradê. O rótulo é a exceção: fica sobre o palco, em caixa sólida.
- **Espaço livre** é o palco sem o degradê, com x de 96 a 984: y de 400 a 1330 ou, com cartão, de 400 a 1050. A peça em foco, o rótulo e o selo ficam inteiros dentro dele.
- O canvas 3D tem só o tamanho do palco (1080x1070, a partir de y=330). São 44% menos pixels para o render por software.
- Quando o cartão entra, o palco encolhe e a maquete sobe 140 px, em 15 quadros. Quando ele sai, volta. Se um cartão começa no quadro em que o outro termina, o palco não se mexe; e, se for o mesmo cartão, continuado na parte seguinte, ele também não sai nem entra de novo.
- Os aplicativos põem botões na borda direita, da metade da tela para baixo. Ali nenhum texto passa de x=960; só a borda das caixas chega a 984.
- Em 16:9 estas zonas não valem. Defina outras antes de montar.

### Quanto texto cabe

Conte as letras com os espaços. Se passar, encurte o texto; a fonte só encolhe até o limite indicado.

| Texto | Letras |
|---|---|
| Tema, no cabeçalho | 23 |
| Título da parte | 23 em 68 px; até 28 encolhendo a 56 px |
| Uma tela de legenda | 18 em 72 px; até 22 encolhendo a 60 px |
| Rótulo | 17 no título, 24 no apoio |
| Cartão | 33 no nome do dado, 13 na nota, 12 no número com a unidade |
| Certo/errado | 11 no nome; no valor, 10 em 58 px, 14 em 44 px ou duas linhas de 16 em 40 px |

## 3. Tema escuro

### Cores

| Nome | Cor | Uso |
|---|---|---|
| `fundo` | `#0b0b0d` | O quadro inteiro. Também é a cor do texto sobre laranja, verde e vermelho |
| `luz` | `#20242d` | Clarão no centro do palco (540, 800), sumindo em 760 px para os lados e 640 px na vertical |
| `superficie` | `#14161b` | Caixa do cartão e do rótulo |
| `contorno` | `#343a45` | Borda de 2 px das caixas |
| `texto` | `#f6f4f1` | Título, legenda, número |
| `apoio` | `#a9aeb9` | Texto secundário |
| `apagado` | `#5b616e` | Desenho desligado. Nunca texto |
| `destaque` | `#e8825a` | O assunto da frase |
| `acerto` | `#5ee0a4` | Certo, encontrado, resolvido |
| `erro` | `#e5304b` | Errado, quebrado, passou do limite |

Peças:

| Nome | Cor | Uso |
|---|---|---|
| `papel` | `#d3d9e3` | O que está em jogo: fichas, dados, itens |
| `aco` | `#8f98a8` | Metal, trilho, portão |
| `grafite` | `#4a5160` | Corpo de aparelho, bloco neutro |
| `base` | `#343a46` | Bandeja, placa, plataforma |
| `visto` | `#59606e` | Já passou, mas continua lá |
| `fora` | `#2a2f39` | Descartado |

Para separar grupos, use nesta ordem: azul `#497ef7`, amarelo `#f7d13f`, ciano `#45cae8`, lilás `#af7ac4`. No máximo quatro, sempre com nome escrito.

- As cores passaram por simulação de daltonismo. Laranja e vermelho são o par mais parecido, por isso **peça com erro sempre leva X**, e peça certa, a marca.
- Texto pequeno não vai em vermelho: fica branco, com o ícone vermelho ao lado.

### Fontes

`@fontsource/archivo` (500, 600, 700, 800). Para comando, código e nome de arquivo, e só para isso, `@fontsource/ibm-plex-mono` (600).

| Uso | Peso e tamanho |
|---|---|
| Número do cartão | 800, 112 px |
| Legenda | 800, 72 px |
| Título da parte | 800, 68 px |
| Valor do certo/errado | 800, 58 px |
| Unidade do número | 700, 44 px |
| Nome no certo/errado | 700, 42 px |
| Título do rótulo | 700, 38 px |
| Tema, nome do dado, nota | 600 (nota, 700), 32 px |
| Apoio do rótulo | 500, 30 px |

- Nada menor que 30 px. Maiúscula só onde a gramática pede.
- Número que muda usa `font-variant-numeric: tabular-nums`, para não tremer. Formato brasileiro: `1.284` e `99,9%`.
- Marca de certo, X e seta são desenhos em SVG. Os arquivos da fonte não têm esses sinais.

### Cabeçalho

- Tema em `apoio`, linha de base em y=232. Título em `texto`, linha de base em y=306. Os dois começam em x=96.
- **Trilha:** à direita, terminando em x=984, um losango por parte da aula (34x20 px, a cada 46 px, com centro em y=222). Parte que já passou: cheio, em `apoio`. Que falta: só o contorno, em `apagado`. A atual vira um cubo laranja com 14 px de altura.
- Na troca de parte, o título novo sobe 22 px e aparece em 10 quadros, enquanto o cubo cresce.
- Sem arroba, logotipo ou nome de canal.

### Legenda

- De 2 a 4 palavras por vez, em uma linha, centralizadas em x=540, com linha de base em y=1514. Como na escrita normal, sem ponto nem vírgula no fim da tela; interrogação fica.
- **O `destaque` da frase ganha uma etiqueta:** retângulo laranja de cantos arredondados (raio 14 px, de 62 px acima a 19 px abaixo da linha de base, 12 px de folga de cada lado) com o texto em `fundo`. Uma por frase; as outras telas da frase ficam sem. Um nome de duas palavras, como "busca binária", ganha uma etiqueta só.
- A etiqueta fica vermelha quando a palavra é o problema ("demora") e verde quando é a solução. A cor de cada frase vai em `tons`, na cena.
- Cada tela entra com a primeira palavra dela, em 4 quadros, subindo 14 px, e fica até a próxima, que a troca em corte seco.
- A etiqueta abre da esquerda para a direita em 6 quadros, quando a palavra é dita: é uma cópia da palavra, com fundo e texto escuro, revelada com `clip-path`. O espaço dela já está reservado, para a linha não andar.
- **Quebre** depois da pontuação e sempre que passar de 18 letras: "Cada corte / tira metade". Só fica sozinha a palavra de 10 letras ou mais; por isso "Uma a uma, demora" é uma tela só. Encolher a letra é o último recurso.
- Artigo e preposição (a, o, de, em, no, que, e) vão com a palavra seguinte, nunca no fim da tela. Número e unidade ficam juntos.

### Rótulo

- Caixa em `superficie`, borda de 2 px, raio 14 px, 116 px de altura (74 px sem apoio) e até 420 px de largura. Uma barra de 6 px, na cor do `tom`, marca o lado por onde a linha chega.
- **Linha de chamada:** 3 px, com um cotovelo só. Sai em diagonal de um anel de 26 px preso à peça (uns 44 px para o lado e 64 para cima) e entra reta na caixa.
- Fica na parte vazia do espaço livre, no lado oposto ao da peça, sem cobrir a que está em foco.
- Entra em 8 a 10 quadros, nesta ordem: anel, linha, caixa. Sai em 6. Acompanha a peça enquanto a câmera anda.
- No roteiro, "Imagem: o programa embalado" vira `titulo` "Imagem" e `texto` "o programa embalado", que é o apoio.
- Um por vez. Na recapitulação, até cinco, só com o título.

### Cartão de dado

- Raio de 24 px e folga de 36 px. Nome do dado em cima, à esquerda, e nota curta à direita ("1º corte"), com linha de base a 60 px do topo; número grande a 166 px, com a unidade ao lado; barra de 194 a 222 px.
- **A barra é feita de gomos:** 32 blocos, com 6 px entre eles. Os desligados ficam em `#272b34`. Se o total for pequeno, use um gomo por unidade. Maior que zero, sempre sobra um aceso.
- Enquanto conta, o número é branco, e a barra e a nota são laranja. Ao chegar a um estado (limite, erro, acerto), os três mudam de cor juntos.
- Valor que cresce aos poucos conta em 30 a 60 quadros. Valor que salta (de 64 para 32) troca seco: contar no meio mostraria números falsos.
- Entra em 10 quadros, subindo 24 px, e sai em 6. De preferência, entra 4 quadros depois que a câmera para.
- Um dado por cartão, e só número conferido.

### Certo e errado

- Duas caixas de 434x256 px, com 20 px entre elas, no lugar do cartão. Raio de 24 px e borda de 3 px na cor do estado; fundo `#2b171d` no erro e `#182b25` no acerto. Em cima, ícone de 76 px e nome em `apoio`; embaixo, o valor em `texto`, com linha de base a 196 px do topo.
- **O formato também muda, não só a cor.** Errado: quadrado vermelho de cantos arredondados, com X branco. Certo: círculo verde, com marca escura.
- O errado entra primeiro, à esquerda, e fica. O certo entra na frase que traz a solução.
- **Selo:** o mesmo ícone, com 88 px e um anel escuro de 8 px, 30 px acima da peça. É um rótulo sem `titulo`. Aparece no instante do contato ou da palavra, nunca antes.

## 4. Peças em 3D

**Escala.** O zoom da câmera é a quantidade de pixels por unidade. A peça principal tem de 8 a 10 unidades de comprimento; o que vai em cima dela, de 1 a 2 de altura.

**Luz.** Ambiente de 0,69 e uma direcional de 2,69 em (4, 9.1, 0.9). As duas já estão no `Palco.tsx`. A face de cima sai na cor da tabela, a da direita com 56% da luz e a da esquerda com 30%. Use `flat` no `ThreeCanvas`: sem ele, o ajuste de tom padrão muda todas as cores.

**Sombra real.** A direcional faz sombra suave, com mapa de 2048 e 70% de força. As peças prontas já fazem e recebem sombra; na cena não há nada a ligar. É ela que mostra a ficha que sobe e o bloco que cai.

**Material.** `meshLambertMaterial`, sem textura.

**Detalhe repetido.** Caixa lisa parece rascunho. As peças prontas já têm aresta arredondada e um pouco mais clara. Toda peça grande leva um detalhe que diz o que ela é: aba na ficha, nervura no contêiner, pino no chip, janela no prédio. Na peça escura, como a bandeja, a aresta clareia mais, para ela não sumir no fundo.

**Repetição.** Mais de 8 peças iguais vão numa `Grade`, que é uma `InstancedMesh` com cor, altura e posição por item. O vão mínimo entre elas é de 0,05 unidade; menos que isso vira borrão na visão geral.

**Piso.** Um plano com pontos a cada unidade (raio 0,035, cor `grafite`), sumindo a 9 unidades do centro. É ele que mostra que a câmera andou.

**Sombra pintada.** `SombraPintada` assenta no piso a peça que encosta nele. O `Piso` são só pontos e não recebe a sombra real, então, sem ela, a peça flutua. Tem borda borrada e opacidade 0,7. Se a peça está no ar, informe o `chao`: a sombra fica maior e mais clara.

**Brilho.** Plano virado para a câmera, com degradê radial e mistura aditiva, na cor do estado, com opacidade até 0,55. Só no momento mais importante da cena, e no máximo dois por vez.

**Texto impresso.** `TextoNaPeca`: um número ou até duas palavras, em Archivo 800, na face da direita ou na de cima. É textura feita em canvas, e o `fontes.ts` só libera o primeiro quadro com a fonte pronta. Serve para identificar; o que a pessoa precisa ler vai em HTML.

**Quem está na frente tapa.** Nesta vista, a frente é a parte de baixo da tela. Peça alta vai para o fundo; o que anda ou acende fica na frente, ou sobe acima das vizinhas.

| Estado da peça | Cor | Forma |
|---|---|---|
| normal | A própria | No lugar |
| destaque | `destaque` | Sobe de 0,3 a 0,9 unidade |
| visto | `visto` | Volta ao lugar |
| fora | `fora` | Encolhe para 12% da altura |
| acerto | `acerto` | Sobe, com brilho e selo |
| erro | `erro` | Não encaixa, cai ou balança uma vez, com selo |

A cor muda antes da posição: em 3 quadros a peça já está laranja, enquanto ainda sobe. De laranja para verde ou vermelho, a troca é seca, com um clarão branco que some em 8 quadros; misturando as duas, a peça passa por um marrom sujo.

Os limites estão em `desempenho.json`: 250 desenhos e 250 mil triângulos por quadro. A prévia avisa quando a cena passa e conta a sombra, em que cada peça é desenhada de novo; na prática, são umas 120 peças soltas. A demonstração usa 17 desenhos e 36 mil triângulos. Além disso, só as duas luzes acima e, no máximo, 3 planos transparentes grandes.

### Peças prontas

Vêm de `src/tres-d/pecas.tsx`. Todas aceitam `posicao` (o centro), `tamanho` (quanto ocupam em x, y e z, como no `mapa`), `cor` e `visivel`. As que têm corpo aceitam também `giro`, em graus, `cresce`, de 0 a 1 com a base parada, e filhos, que vão junto com elas.

| Peça | Serve para | Propriedades próprias |
|---|---|---|
| `Bloco` | Módulo, prédio, degrau | `raio` da aresta |
| `Placa` | Base, camada, bandeja | `borda`: altura do rebordo |
| `CaixaComTampa` | O que guarda ou enche | `aberta` (0 a 1), `tampa`, `vidro`, `limite` (0 a 1) |
| `Trilho` | O que circula | `avanco`, `quantas`, `total`, `pontos` [x, z], `fechado`, `corDaPastilha` |
| `Cabo` | Ligação | `aceso` (0 a 1), `corAcesa`, `pontos` [x, y, z] |
| `Parede` | Barreira, filtro | `abertura`: `{ largura, altura, base, lado, forma }`, com `forma` `reta`, `arco` ou `redonda` |
| `Chip` | Processador, memória | `nucleo`: cor do meio |
| `Rack` | Servidores, com a frente em +x | `unidades`, `luz` (cor de cada luzinha) |
| `Conteiner` | Contêiner, com as portas em +x | `aberto` (0 a 1) |
| `Grade` | Mais de 8 iguais | `quantos`, `passo`, `item(i)`, `forma` |
| `Piso` | Chão de pontos | Nenhuma. O y de `posicao` é a altura do chão |
| `SombraPintada` | Contato com o chão | `chao`, `forca` |
| `Brilho` | O momento mais importante | `forca`, `raio`, `chao` |
| `TextoNaPeca` | Número ou nome curto | `texto`, `face` (`direita`, `esquerda` ou `cima`), `letra`, `sobe` |

- `SombraPintada`, `Brilho` e `TextoNaPeca` recebem a `posicao` e o `tamanho` da peça a que pertencem.
- Para uma peça crescer, mude `cresce`, não `tamanho`: cada tamanho novo cria outra forma na memória.
- `misturar(de, para, quanto)`, do `materiais.ts`, leva uma cor a outra.

## 5. Câmera

Ortográfica, na diagonal: azimute de 45° e elevação de 35,26°, olhando de (1, 1, 1). Na tela, +x vai para a direita e para baixo, +z vai para a esquerda e para baixo, e y sobe. Ordem, tempo e caminho seguem o +x: começam no alto, à esquerda.

| Plano | Como pedir | Quando |
|---|---|---|
| Visão geral | Sem `foco`. O objeto inteiro cabe no espaço livre | Começo, mapa, fim |
| Detalhe | `foco` na peça e `vezes` de 1,8 a 2,6. Ela ocupa de 30% a 60% da largura, com vizinhas em volta | Explicar uma peça |
| Acompanhar | `foco` na peça seguinte e `vezes` até 10% diferente | Ir de uma peça à outra |

Para prever o tamanho na tela: uma peça de `a` por `b`, com altura `h`, tem `0,71 × (a + b)` de largura e `0,41 × (a + b) + 0,82 × h` de altura, vezes o zoom. A visão geral usa o menor zoom entre `888 / largura` e `650 / altura` (sem cartão, `930 / altura`), menos 4%, que é o espaço da deriva.

| Movimento | Duração | Curva |
|---|---|---|
| Aproximar ou recuar | 24 a 32 | `Easing.inOut(Easing.cubic)` |
| Ir até a peça vizinha | 18 a 30 | A mesma |
| Deriva, entre um movimento e outro | Até o próximo | Linear, no máximo 4% de zoom ou 2° de azimute |

- O foco cai no centro do palco (y=865 ou, com cartão, 725), não no da tela.
- O zoom muda por multiplicação, `z1 * (z2 / z1) ** t`. Somando, a chegada parece dar um tranco.
- Um movimento por frase. Depois dele, 15 quadros de pausa, ou o tempo de leitura, se entrou texto.
- Quer mostrar o outro lado? Gire a peça, não a câmera.

## 6. Ritmo

Os tempos vêm do áudio. Prenda cada evento ao começo de uma frase (`t.frases[1].inicio`) ou a uma palavra (`quandoDiz(t, 'metade')`), nunca a um quadro fixo do vídeo.

| Quando | O que acontece |
|---|---|
| Começo da parte, 12 quadros antes da voz | O título troca, e a câmera parte para a peça |
| 6 quadros antes da palavra em destaque | A peça começa a se mexer: a imagem chega um pouco antes da voz |
| Na palavra em destaque | A peça chega ao lugar, e a etiqueta abre na legenda |
| Câmera parada | Entra o rótulo; o cartão, 4 quadros depois |
| Quando o nome técnico é dito | O rótulo com o nome. Antes disso, nem o título o mostra |

- **Entradas:** sempre `Easing.out(Easing.cubic)`, e todo `interpolate` com `clamp` dos dois lados. Uma peça chega em 12 a 15 quadros, caindo de 1,5 a 2,5 unidades. Muitas peças entram em onda: de 9 a 12 quadros cada uma, com 0,3 quadro de atraso entre vizinhas.
- **Tempo de leitura:** 0,3 s mais 1 s a cada 15 letras, contado depois que o texto terminou de entrar, com no mínimo 1 s. Um rótulo de 21 letras pede 1,7 s, ou 51 quadros.
- **Legenda:** até 17 letras por segundo. Passou disso, encurte a frase.
- Além da legenda, no máximo três textos ao mesmo tempo: cabeçalho, cartão e um rótulo.
- Nada fica imóvel por mais de 2 s, mas só um movimento forte por vez.
- **Ensine devagar uma vez, depois acelere.** Se algo se repete, a primeira vez leva 1 s ou mais, e as seguintes, uns 0,25 s.
- O quadro 0 pode virar a capa: o que começa nele já está no lugar, sem animação de entrada, inclusive a primeira tela da legenda. O último também fica completo. Nada de tela preta no começo ou no fim.

### O que cada parte pede

| `tipo` | Câmera | Imagem | Texto além da legenda |
|---|---|---|---|
| `gancho` | Já no meio da ação | O problema acontecendo | Nenhum rótulo |
| `mapa` | Visão geral | As peças chegam uma a uma, em `grafite` | Nenhum. Os nomes, só se o roteiro pedir |
| `bloco` | Detalhe na dor, fica na solução | Algo falha, a peça chega, o resultado aparece | Rótulo na hora do nome; cartão, se houver número |
| `erro` | Mesma posição para os dois lados | O errado acontece e tem consequência; a cena se refaz e dá certo | `CertoErrado` |
| `detalhe` | O plano mais fechado do vídeo | Algo que não se via: a peça abre | Um rótulo ou um cartão |
| `recapitulacao` | Recua até a visão geral | As peças acendem na ordem da aula | Até cinco rótulos |

## 7. Como mostrar o que é abstrato

Três perguntas antes de desenhar:

1. O que cresce, anda, enche, quebra ou atrapalha aqui? Esse é o movimento.
2. Que objeto do dia a dia faz isso? Essa é a peça.
3. Sem som, alguém entenderia? Se não, troque a imagem, não o texto.

Quase tudo se monta com cubo, placa, coluna, pastilha, trilho e parede.

| Ideia | O que se vê | O que se mexe | Exemplos |
|---|---|---|---|
| Algo circula | Pastilhas num trilho entre duas peças | Andam a passo igual; o destino acende a cada chegada | Dados, dinheiro, sangue |
| Limite atingido | Caixa aberta com uma linha branca na altura do limite | Cubos enchem a caixa; o que passa da linha fica vermelho e cai | Memória, orçamento, lotação |
| Fila e gargalo | Itens em linha diante de um portão estreito | Passa um por vez e chegam mais do que saem; outro portão esvazia a fila | Atendimento, trânsito, processador |
| Camadas | Placas empilhadas, com um vão entre elas | A placa da frase desliza para o lado e acende | Rede, pele, solo, empresa |
| Antes e depois | A mesma peça, com a mesma câmera | Uma faixa de luz atravessa, e atrás dela a peça já mudou | Conserto, melhoria |
| Proporção | Grade de 10 por 10 | Acendem tantos blocos quantos forem em cada cem | Porcentagem, risco |
| Comparar tamanhos | Colunas de cubos iguais | Sobem juntas; uma para, a outra continua | Preço, velocidade |
| Procurar e eliminar | Fileira de fichas | A cada passo, metade desce e se apaga | Busca, diagnóstico |
| Escolha | Trilho que se divide em dois | A chave gira, e a pastilha segue só por um lado | Se e senão, decisão |
| Filtro ou permissão | Parede com uma abertura de formato próprio | O bloco igual passa; os outros batem e voltam | Senha, imunidade |
| Cópia de um modelo | Um molde e blocos iguais saindo dele | Muda o molde, e só as próximas cópias mudam | Imagem e contêiner, DNA |
| Dependência | Torre de blocos | Sai o de baixo, e os de cima tombam | Pré-requisito, cadeia alimentar |
| Ciclo | Trilho fechado em volta da peça | A pastilha dá voltas, e o número sobe a cada uma | Rotina, estações |
| Acúmulo no tempo | Trilho com uma marca por mês ou ano | A câmera acompanha, e a pilha cresce a cada marca | Juros, desgaste |
| Uma coisa dentro da outra | Peça com tampa | A tampa sobe, e a câmera entra até a peça menor | Corpo e célula, pasta e arquivo |
| O que não se vê | Brilho ou anéis saindo da peça | Crescem com a intensidade e alcançam as vizinhas | Calor, som, risco |

Não misture duas ideias dessas na mesma cena.

## 8. Olhe os quadros parados

- [ ] Tampando o texto, ainda dá para dizer o que acontece.
- [ ] Só uma coisa na maquete está laranja, ou todas as laranjas são o assunto da frase.
- [ ] A peça em foco está inteira, sem outra na frente e fora do degradê.
- [ ] O anel do rótulo está em cima da peça certa.
- [ ] Na maquete, o vermelho tem X, e o verde tem a marca.
- [ ] Visão geral e detalhe são bem diferentes entre si.
- [ ] O primeiro e o último quadro funcionam sozinhos, como capa.

## 9. O que evitar

- Etiqueta em palavra sem peso ("um", "que", "de") ou em toda tela de legenda.
- Rótulo que só repete o título, ou cartão com assunto que a frase não trata.
- Câmera que passeia sem motivo, gira mais de 2° ou corta entre ângulos.
- Aproximação menor que 1,5 vez: parece erro, não movimento.
- Confete, partícula solta, tremor e brilho sem função.
- Pós-processamento, outra luz com sombra, reflexo, vidro com refração e pilha de transparências: no render por software, cada um multiplica o tempo.
- Texto vermelho sobre fundo vermelho, ou cinza sobre peça clara.
- Emoji, e sinal de certo ou errado digitado como letra.
- Logotipo de empresa na peça. Faça uma genérica e diga o nome na legenda.
- Marca, nome de série, arroba, bordão ou desenho de outros criadores.

## 10. Temas que ainda não existem

Não ofereça. Um tema fica pronto quando existe em `src/temas/` e a pessoa aprovou uma demonstração renderizada com ele.

**Claro.** Creme `#eeeae2`, azul-marinho `#17324d`, dourado `#c8a45c`. Um lugar limpo, com chão e parede, por onde a câmera anda. O 3D ocupa o quadro todo, então cabeçalho e legenda precisam de caixa sólida. O dourado quase não aparece sobre o creme (contraste de 2,0): serve para forma, nunca para texto. Falta definir a câmera, as cores das peças e o certo/errado em fundo claro.

**Bancada.** Madeira `#c9965f`, tapete azul `#2f6fb5`. Desenho com contorno escuro numa mesa de oficina, bom para montar e consertar. Texto branco com contorno, porque sobre a madeira o contraste é de 2,6. O contorno faz cada peça ser desenhada mais de uma vez, e o cenário é cheio: meça o tempo de render antes de escolher a técnica.
