# Estrutura do `aula-video`

Como as partes se encaixam. O que fazer está em `CONSTRUIR-AULA-VIDEO.md`; o texto da aula, em `referencias/roteiro.md`; cores, medidas e movimento, em `referencias/estilo.md`. A seção 11 diz onde este arquivo difere da especificação e por quê.

## 1. Decisões que valem para todos

1. **O vídeo é gerado na nuvem da Anthropic.** No computador da pessoa rodam só scripts leves, com a biblioteca padrão do Python. Os mesmos comandos geram o vídeo num Linux, macOS ou Windows comum.
2. **`roteiro.json` entra, `narrado.json` sai.** Nenhum script altera o que a pessoa aprovou, e o template só lê o `narrado.json`.
3. **Um relógio só:** o quadro absoluto do vídeo. Não há `<Sequence>` de cena.
4. **Um palco 3D só, do primeiro ao último quadro.** A aula constrói um objeto e a câmera passeia por ele sem corte. Um palco por cena obrigaria a refazer o objeto em cada parte.
5. **Câmera e rótulos saem da mesma conta.** Por isso não se descolam.
6. **O render grava quadros em JPEG e monta o MP4 uma vez, no fim.** Se parar, continua de onde estava. Se uma cena mudar, só ela é refeita.

## 2. Fluxo

| | Onde | O que acontece | Comando |
|---|---|---|---|
| 1 | Computador | Cria a pasta do vídeo | `preparar.py --tema "Docker"` |
| 2 | Computador | Formulário, pesquisa, roteiro e aprovação | conversa; grava `roteiro.md` e `roteiro.json` |
| 3 | Computador | Confere o `roteiro.json` e copia o template | `preparar.py videos/docker` |
| 4 | Computador | Monta o pacote e abre a sessão | `nuvem.py enviar videos/docker` |
| 5 | Nuvem | Instala o que falta | `ambiente.py --instalar videos/docker` |
| 6 | Nuvem | Gera a voz e os tempos | `narrar.py videos/docker` |
| 7 | Nuvem | O animador escreve `projeto/src/cenas/` | `npm run verificar`, dentro de `projeto/` |
| 8 | Nuvem | Imagens de prévia: olhar e corrigir | `renderizar.py videos/docker --previa` |
| 9 | Nuvem | Vídeo e conferência: olhar, corrigir e repetir | `renderizar.py videos/docker` e `conferir.py videos/docker` |
| 10 | Nuvem | Prepara a entrega, que vai para uma página privada da conta da pessoa | `nuvem.py devolver videos/docker` |
| 11 | Computador | Traz o MP4 e copia para Downloads | `nuvem.py trazer videos/docker` |

- **Pacote:** pasta temporária só com `aula-video/`, `.claude/agents/` e `videos/<tema>/`, sem `node_modules`, `saida/` nem áudio. A árvore é a mesma, então os comandos também são. Vira um repositório git descartável, sem endereço remoto, porque a sessão só recebe arquivos com commit. Use `git add -f`, para nenhum `.gitignore` esconder arquivo, e autor neutro (`aula-video`). Limite: 100 MB.
- **Mecanismo:** só o `nuvem.py` o conhece, em `abrir_sessao(pacote, pedido)` e `buscar_entrega(estado)`. Enquanto não estiver decidido, `enviar` monta o pacote e diz o próximo passo, e `trazer --arquivo` recebe o que a pessoa baixou da página.
- **Sem nuvem:** rode os passos 5 a 9 no próprio computador e termine com `entregar.py videos/docker`.

## 3. Arquivos (`+` marca o que não estava na especificação)

```
aula-video-skill/
├── testes/                      + testes dos scripts, sem render nem instalação
└── aula-video/
    ├── agentes/                 + os papéis; vão para a nuvem como .claude/agents/
    ├── referencias/             formulario.md, roteiro.md, estilo.md e + nuvem.md (passos 5 a 10, para a sessão da nuvem)
    ├── scripts/
    │   ├── requirements.txt     kokoro-onnx==0.7.0, imageio-ffmpeg==0.8.2, pillow>=11,<14
    │   ├── comum.py             + validação, regra do quadro, folhas de imagens e mensagens, para não repetir em cada script
    │   ├── ambiente.py          + confere e instala voz, navegador e pacotes; só roda onde o vídeo é gerado
    │   ├── preparar.py          cria a pasta, confere o roteiro.json e copia o template
    │   ├── narrar.py            gera os áudios e o narrado.json
    │   ├── renderizar.py        gera a prévia e o MP4
    │   ├── conferir.py          mede o MP4 e extrai quadros para revisão
    │   ├── nuvem.py             + ida e volta da nuvem, para trocar o mecanismo sem mexer no resto
    │   └── entregar.py          + copia o MP4 para Downloads, com ou sem nuvem
    └── template/
        ├── package.json (versões da especificação, mais typescript 5.9.3 e tsx), package-lock.json, tsconfig.json, remotion.config.ts
        ├── desempenho.json      + qualidade e limites, lidos pelo Python e pelo TypeScript
        ├── testes/verificar.ts  + confere as cenas sem abrir navegador
        └── src/
            ├── index.ts, Root.tsx   registram a composição `Aula`, com fps e duração vindos dos dados
            ├── Aula.tsx         empilha fundo, palco, rótulos, cartões, cabeçalho e legenda
            ├── narrado.json     + os dados do vídeo; no template, os da demonstração
            ├── tipos.ts         + os tipos das seções 4 e 5
            ├── tempo.ts         + segundos em quadros, linha do tempo e telas da legenda
            ├── layout.ts        + zonas da tela e posição dos rótulos
            ├── fontes.ts        + fontes do npm (`@fontsource`), prontas antes do primeiro quadro
            ├── cenas/           o que muda de um vídeo para outro
            │   ├── index.ts     + junta mapa, objeto e cenas
            │   ├── objeto.tsx   + o objeto da aula, do começo ao fim
            │   └── <id>.tsx     uma por parte; no template não há nenhuma
            ├── demo/            + roteiro.json e cenas da demonstração; ao lado de cenas/, para os imports valerem na cópia
            ├── tres-d/          camera.ts, Palco.tsx, materiais.ts, pecas.tsx
            ├── componentes/     Cabecalho, Legenda, Rotulo, CartaoDado, CertoErrado e + Fundo
            └── temas/           index.ts, escuro.ts
```

Em `videos/<tema>/` entram ainda `nuvem.json` (identifica a sessão, para trazer depois), `conferencia/` (folhas, quadros e `relatorio.json`) e `projeto/saida/` (descartável: pacote do Remotion, quadros, prévia, cache de voz e entrega).

## 4. Contratos de dados

**`roteiro.json`** tem os campos da especificação e mais um, ao lado de `tema`: **`duracao_alvo`**, a duração escolhida, em segundos inteiros (60, 90 ou 120). É obrigatório: é com ele que o `conferir.py` verifica os 15%. O `comum.py` lista todos os problemas de uma vez, com o lugar ("parte 3, frase 2"):
- **Erro:** campo faltando ou de tipo errado; `tipo` fora de `gancho`, `mapa`, `bloco`, `erro`, `detalhe`, `recapitulacao`; `estilo` sem arquivo em `temas/`; `formato` diferente de `9:16`; `destaque` (uma palavra, duas seguidas ou `null`) que não aparece exatamente uma vez no `texto`.
- **Aviso:** `fala` com número de palavras diferente do `texto`; `titulo` com mais de 28 letras ou `tema` com mais de 23; duração estimada fora dos 15%; `duracao_alvo` fora de 45 a 180.

**`narrado.json`** repete o roteiro e acrescenta os tempos, em segundos absolutos com 3 casas:
```ts
export type TipoDeParte = 'gancho' | 'mapa' | 'bloco' | 'erro' | 'detalhe' | 'recapitulacao';
export type Palavra = { texto: string; inicio: number; fim: number };   // palavras do `texto`, não da `fala`
export type Frase = { texto: string; fala: string | null; destaque: string | null;
  audio: string | null; inicio: number; duracao: number; palavras: Palavra[] };          // "audio/p01-f01.wav"
export type Parte = { id: string; tipo: TipoDeParte; titulo: string; cena: string;
  inicio: number; fim: number; frases: Frase[] };
export type Narrado = { tema: string; estilo: string; formato: string; voz: string; velocidade: number;
  duracao_alvo: number; audio: string | null; duracao: number; partes: Parte[] };        // "audio/aula.wav"
```
- **Quadro:** `quadro(s) = floor(s * fps + 0.5)`, igual em Python e TypeScript. O total é `quadro(duracao)`: com `ceil`, sobraria um quadro sem parte.
- **`id`:** é o `tipo`; se ele se repete na aula, `bloco-1`, `bloco-2`. A cena da parte é `src/cenas/<id>.tsx`.
- **Partes coladas, de 0 a `duracao`,** com as pausas dentro delas (constantes no topo do `narrar.py`): a parte começa 0,40 s antes da primeira fala e termina 0,15 s depois da última (na última parte, 1,2 s); entre frases, 0,25 s. O `aula.wav` junta tudo (mono, 24 kHz, 16 bits).
- **Sem áudio:** 0,34 s por palavra (sigla vale por duas), mesmas pausas, mesmos campos, `audio: null`.
- **Nomes fixos entre as duas linguagens:** composição `Aula`, entrada `src/index.ts`, `src/narrado.json`, `src/demo/roteiro.json`, `public/audio/`, `desempenho.json`.

**Tempo de cada palavra.** Só `gerar_voz(fala, voz, velocidade)` conhece o Kokoro. Ela devolve amostras, taxa e o tempo de cada fonema (`create_timed`). Frase com a mesma fala, voz e velocidade vem do cache em `saida/voz/`.
1. Separe os fonemas em grupos, pelos espaços.
2. Cada palavra da `fala` (do `texto`, se ela for `null`) leva tantos grupos quantos rende sozinha no mesmo leitor. É preciso contar porque ele troca hífen por espaço: `guite-râbe` rende dois.
3. A palavra na mesma posição do `texto` recebe esse tempo.
4. Se alguma contagem não bater, ou o modelo não der tempos, divida a duração da frase pelo tamanho das palavras e avise.

## 5. Interface do template

```ts
export type Vec3 = [number, number, number];
export type Tom = 'destaque' | 'acerto' | 'erro' | 'neutro';
export type Caixa = { centro: Vec3; tamanho: Vec3 };
export type Mapa = Record<string, Caixa>;               // nome da peça -> onde ela fica
export type Trecho = { inicio: number; fim: number };   // quadros absolutos; `fim` já é do próximo
export type TempoDaFrase = Trecho & { texto: string; destaque: string | null; palavras: (Trecho & { texto: string })[] };
export type TempoDaParte = Trecho & { id: string; tipo: TipoDeParte; titulo: string; indice: number; frases: TempoDaFrase[] };
export type Plano = {                                   // uma parada da câmera
  em: number; foco?: string | string[] | Caixa;         // peça, grupo de peças ou caixa; sem foco, visão geral
  vezes?: number;                                       // zoom em relação à visão geral
  azimute?: number; elevacao?: number; dura?: number;   // 45, 35.26 e seg(0.9)
};
export type DadosRotulo = { de: number; ate: number; ancora: string | Vec3 | ((quadro: number) => Vec3);   // nome: topo da peça
  titulo?: string; texto?: string; lado?: 'esquerda' | 'direita'; tom?: Tom };   // sem `titulo`, só o selo: X ou visto
export type Cartao = { de: number; ate: number; Conteudo: React.FC };            // usa <CartaoDado> ou <CertoErrado>
export type Cena = {
  planos: (t: TempoDaParte) => Plano[];
  rotulos?: (t: TempoDaParte) => DadosRotulo[];
  cartoes?: (t: TempoDaParte) => Cartao[];
  tons?: Tom[];                                         // cor da palavra em destaque, por frase
  Efeito?: React.FC<{ t: TempoDaParte }>;               // 3D que só existe nesta parte
};
export type Montagem = { mapa: Mapa; Objeto: React.FC; cenas: Record<string, Cena> };   // `montagem`, em cenas/index.ts
export type EstadoCamera = { alvo: Vec3; zoom: number; azimute: number; elevacao: number; centroY: number };
// tempo.ts: `aula` é constante do módulo, feita de narrado.json e desempenho.json
declare const aula: { fps: number; total: number; partes: TempoDaParte[]; parte(id: string): TempoDaParte };
declare function seg(segundos: number): number;                                          // em quadros
declare function progresso(quadro: number, de: number, ate: number, curva?: (x: number) => number): number;   // 0 a 1
declare function quandoDiz(t: TempoDaParte, palavra: string, frase?: number): number;    // quadro em que começa; `frase` conta de 0
// tres-d/camera.ts
declare function cameraEm(quadro: number): EstadoCamera;
declare function projetar(ponto: Vec3, c: EstadoCamera): { x: number; y: number };       // px em 1080x1920
declare function aplicarCamera(camera: THREE.OrthographicCamera, c: EstadoCamera): void;
```

Uma cena é só isto:
```tsx
export const bloco1: Cena = {
  planos: (t) => [
    { em: t.inicio, foco: 'programa', vezes: 2 },
    { em: t.frases[2].inicio, foco: ['programa', 'caixa'] },
  ],
  rotulos: (t) => [{ de: quandoDiz(t, 'imagem'), ate: t.fim, ancora: 'caixa', titulo: 'Imagem', texto: 'o programa embalado' }],
};
// Em objeto.tsx, a tampa fecha nessa mesma frase e continua fechada até o fim do vídeo:
const inicio = aula.parte('bloco-1').frases[2].inicio;
const fecha = progresso(useCurrentFrame(), inicio, inicio + seg(0.8));
```

- **Cena:** não importa outra cena. Parte sem cena também renderiza, na visão geral. `quandoDiz` e `aula.parte` param com erro claro se a palavra ou a parte não existir. Rótulo e cartão não passam do fim da parte.
- **Objeto:** `Objeto` fica montado o vídeo todo, e cada peça tira seu estado de `aula` e do quadro. Peça que ainda não entrou fica com `visible={false}` e não custa nada.
- **Câmera:** `cameraEm` junta os planos de todas as partes, na ordem. Cada plano sai de onde a câmera estava, chega em `dura` e depois deriva em velocidade fixa, com teto. A chegada é sempre dentro da própria parte (o código encurta `dura`), e parte sem plano ganha uma visão geral. Assim, uma cena só influencia ela mesma e o começo da seguinte.
- **Zoom:** a visão geral é o maior zoom em que o mapa inteiro cabe no espaço livre. Sem `vezes`, a câmera chega até o foco ocupar 60% da largura ou toda a altura livre, entre 1 e 2,6 vezes. O espaço encolhe quando entra cartão, e a conta é refeita a cada quadro. Cartões encostados (um termina no quadro em que o outro começa) não reabrem o espaço.
- **Mesma câmera:** o `Palco` usa `aplicarCamera(camera, cameraEm(quadro))` e o `Rotulo`, `projetar(ponto, cameraEm(quadro))`. O alvo aparece em (540, `centroY`), e `zoom` é em px por unidade. Com `direita = (cos az, 0, -sen az)` e `cima = (-sen el·sen az, cos el, -sen el·cos az)`: `x = 540 + zoom·((p - alvo)·direita)`, `y = centroY - zoom·((p - alvo)·cima)`.
- **Frustum:** `camera.manual = true`, `camera.zoom = 1`, `left = -540/zoom`, `right = 540/zoom`, `top = (centroY - 330)/zoom`, `bottom = top - 1070/zoom` (330 e 1070 são o começo e a altura do palco). O `zoom` do three escala em torno do centro do frustum e descolaria os rótulos. Conferido com o three 0.188.
- **Rótulos:** lado e empilhamento são decididos uma vez, com a câmera do meio do intervalo do rótulo. Por quadro, só a posição muda; senão ele pula de lado.
- **Legenda:** as telas saem de uma função pura, com as quebras do `estilo.md`. Cada uma fica até a próxima, e a primeira já aparece no quadro 0, que pode virar capa.
- **Movimento:** só `useCurrentFrame()` e `random(semente)`. Os quadros do `estilo.md` são a 30 por segundo: escreva `seg(n / 30)`, para valerem se o `fps` mudar. O `ThreeCanvas` desenha num `useEffect`: mudança direta em câmera, matriz ou cor de instância vai em `useLayoutEffect`, senão sai um quadro atrasada.
- **Sem navegador:** para o `verificar.ts` rodar, `document` nunca fica no topo do módulo e as fontes só entram pelo `index.ts`.
- **Peças:** `Bloco`, `Placa`, `CaixaComTampa`, `Trilho` (com pastilhas que andam), `Cabo`, `Parede` (com abertura), `Chip`, `Rack`, `Conteiner`, `Grade` (muitas iguais), `Piso`, `SombraPintada`, `Brilho`, `TextoNaPeca`. Todas aceitam `posicao`, `tamanho`, `cor` e `visivel`.

## 6. Desempenho e render

```json
{ "fps": 30, "processos": 2, "abas": 2, "quadrosPorLote": 150, "jpeg": 92, "dpr3d": 1, "antialias": true,
  "escalaPrevia": 0.5, "maxDesenhos": 40, "maxTriangulos": 60000, "crf": 18, "mp4MaximoMB": 16 }
```
- O `ThreeCanvas` tem o tamanho do palco, com `flat` e `dpr={dpr3d * Math.min(1, window.devicePixelRatio)}`. Sem esse `dpr`, a prévia pela metade desenha o 3D inteiro.
- Luz, material, instâncias e efeitos proibidos estão no `estilo.md`, seções 4 e 9. Geometria e material são criados uma vez e guardados em `materiais.ts`.
- No HTML, nada de `blur`, `backdrop-filter`, `drop-shadow` nem sombra grande: por software, custam em todo quadro. O fundo é um degradê parado, com ruído fraco para não formar faixas.
- O `Palco` compara `gl.info.render` com `maxDesenhos` e `maxTriangulos` e avisa no console. A prévia mostra o aviso.

**Como o `renderizar.py` trabalha**
1. Empacota o projeto uma vez (`remotion bundle`). Todos os processos usam o mesmo pacote.
2. Dá a cada parte uma chave com tudo o que muda a imagem dela: arquivos comuns (inclusive `objeto.tsx`), tema e número de partes, `fps`, `jpeg`, `dpr3d`, `antialias`, e a cena, os textos e os tempos dela e da anterior. Chave igual, quadro aproveitado.
3. Divide os quadros que faltam em lotes e roda `processos` Remotions com `abas` abas cada (`--sequence --image-format=jpeg --frames=0-149,210 --concurrency=2`). O Remotion recusa mais abas que CPUs.
4. Cada lote grava em pasta temporária. Só JPEG inteiro (termina em `FF D9`) vai para `saida/quadros/<id>-<chave>/00123.jpeg`. Ao recomeçar, aproveite o que sobrou na temporária. O Remotion varia os zeros do nome: leia o número com regex.
5. Ao chegar em `--tempo-maximo`, encerra os processos com seus navegadores, guarda o que ficou pronto e sai com 3. Na nuvem o padrão é 540 s, para caber no limite de 10 minutos; em segundo plano, a máquina pode pausar se a sessão ficar parada.
6. Com todos os quadros, monta o MP4 num arquivo temporário e só então troca o `aula.mp4`. Se passar de `mp4MaximoMB`, monta de novo em duas passadas, com a taxa que cabe. O `Aula.tsx` só monta `<Audio>` fora do render; no MP4, o som entra pelo ffmpeg, que recebe os JPEG pela entrada padrão:
```
-f image2pipe -c:v mjpeg -framerate <fps> -i - -i aula.wav -c:v libx264 -preset slow -crf <crf> -movflags +faststart
-vf scale=in_range=full:in_color_matrix=bt601:out_range=tv:out_color_matrix=bt709,format=yuv420p
-colorspace bt709 -color_primaries bt709 -color_trc bt709 -af loudnorm=I=-16:TP=-1.5 -c:a aac -b:a 192k -ar 48000
```
- **Prévia:** dois quadros por frase, no meio da palavra em destaque e no fim da frase, com metade do tamanho, em folhas com tempo, parte e texto. O `conferir.py` usa os mesmos momentos.
- **Navegador,** na ordem: headless-shell do Remotion; o mesmo, de `storage.googleapis.com/chrome-for-testing-public/159.0.8154.112/`; Chrome do sistema, com `--browser-executable` e `--chrome-mode=chrome-for-testing`. O `ambiente.py` testa e anota a escolha em `~/.cache/aula-video/ambiente.json`. Sem placa de vídeo, `--gl=swangle`; com placa, `angle`.

## 7. Linha de comando

`<pasta>` é `videos/<tema>`. Códigos de saída: **0** certo; **1** falhou ou achou defeito; **2** entrada inválida; **3** ainda não terminou, rode de novo (só `renderizar.py` e `nuvem.py trazer`); **4** falta algo no ambiente, e a mensagem diz o quê.

| Comando | Lê | Grava |
|---|---|---|
| `preparar.py --tema "X" [--novo]` | | `videos/<tema>/`, e mostra o caminho; se já existe, não mexe; `--novo` cria `<tema>-2` |
| `preparar.py <pasta>` | `roteiro.json`, template | `projeto/`, sem `demo/` nem o `narrado.json` do template; preserva `cenas/`, `narrado.json` e `public/` |
| `preparar.py --demo` | `src/demo/` | `videos/demonstracao/`, com as cenas prontas |
| `ambiente.py [--instalar] [<pasta>]` | | `~/.cache/aula-video/`, `projeto/node_modules/` |
| `narrar.py <pasta> [--sem-audio] [--refazer]` | `roteiro.json` | `public/audio/`, `src/narrado.json` |
| `narrar.py --amostras <destino> [--frase "X"]` | | um WAV para cada uma das três vozes |
| `renderizar.py <pasta> [--previa] [--partes a,b] [--tudo] [--tempo-maximo S] [--simular]` | `projeto/` | `saida/`, `aula.mp4`; na prévia, `conferencia/previa-01.jpg` |
| `conferir.py <pasta> [--a-cada S]` | `aula.mp4`, `narrado.json` | `conferencia/` |
| `nuvem.py enviar <pasta>` | roteiro, `projeto/`, skill | pacote temporário, `nuvem.json` |
| `nuvem.py devolver <pasta>` | `aula.mp4`, `src/`, folhas | `saida/entrega/`: MP4, `projeto.zip` e `entrega.json`, com tamanho e SHA-256 |
| `nuvem.py trazer <pasta> [--arquivo F]` | `nuvem.json`, entrega | `aula.mp4`, `src/`, `conferencia/`; chama o `entregar.py` |
| `entregar.py <pasta>` | `aula.mp4` | `Downloads/aula-<tema>.mp4` |

- **Dois Pythons** (3.10 ou mais novo): `comum`, `preparar`, `nuvem`, `entregar` e `narrar --sem-audio` usam só a biblioteca padrão (`comum` importa o Pillow só ao montar folhas). Os outros se chamam de novo com `~/.cache/aula-video/venv`.
- **`ambiente.py`** nunca instala Node (22) nem Python, só diz o que falta. No computador da pessoa, o `SKILL.md` pede autorização antes de `--instalar`.
- **`renderizar.py`** recusa `narrado.json` ausente ou de outro roteiro. Com `--partes`, o MP4 só sai se as outras já estiverem prontas; `--tudo` ignora o que foi aproveitado; `--simular` mostra lotes e comandos sem abrir nada. Chame `node node_modules/@remotion/cli/remotion-cli.js` com os argumentos em lista, sem `npx`, que no Windows depende do shell.
- **`conferir.py`** mede tamanho da imagem, duração contra `duracao_alvo`, som (se houver narração), quadro preto e imagem parada por mais de 2 s. Se os JPEG ainda existirem, compara a cor de um quadro: diferença média acima de 3 níveis é erro na conversão. Não há ffprobe: leia a saída de `ffmpeg -i`.
- **`trazer`** trata o que chega como dado de fora: aceita só os caminhos esperados, confere o SHA-256 e não executa nada. Enquanto sai com 3, o `SKILL.md` manda repetir, para o MP4 chegar assim que ficar pronto.
- **`entregar.py`** acha a pasta Downloads real do sistema (no Windows ela pode ter sido movida) e nunca escreve por cima: se já houver outro vídeo com o nome, grava `aula-docker-2.mp4`.

## 8. Testes

- **Scripts, em qualquer computador:** `python -m unittest discover -s testes`. Caminho e tema com espaço e acento; `roteiro.json` incompleto; tempos sem áudio; palavras com fonemas inventados (contagem igual, com hífen e diferente); quadro faltando e JPEG cortado; chave que muda só nas partes certas; rodar duas vezes sem perder cena; pacote só com o permitido; entrega com SHA errado; nome repetido em Downloads.
- **Cenas, com Node e sem navegador:** `npm run verificar` roda `tsc --noEmit` e `tsx testes/verificar.ts`. No começo, meio e fim de cada plano e rótulo, o foco está no espaço livre e o rótulo não sai dele nem cobre outro rótulo; os textos cabem nos limites do `estilo.md`; as partes somam o total de quadros; `projetar` dá o mesmo pixel que a câmera do three; parte sem cena gera aviso.
- **Na nuvem:** `narrar.py --amostras`, e ouvir; `renderizar.py --previa`, e olhar. Tudo junto: `preparar.py --demo`, `narrar.py --sem-audio`, `renderizar.py` e `conferir.py` em `videos/demonstracao`.

## 9. Divisão do trabalho

- **Programador A, Python:** `aula-video/scripts/**` e `testes/**`. Ordem: `comum`, `preparar`, `narrar --sem-audio`, `renderizar`, `conferir`, `ambiente`, voz, `entregar`, `nuvem`.
- **Programador B, TypeScript:** `aula-video/template/**`. Ordem: `tipos`, `tempo`, `camera`, `layout`, `verificar`, `Palco`, peças, componentes, demonstração.
- **Nenhum dos dois:** `SKILL.md`, `referencias/`, `agentes/`, README, LICENSE e `.gitignore`.
- **Um não espera o outro.** A cria nos testes um `desempenho.json` igual ao da seção 6. B escreve à mão o `src/narrado.json` da demonstração, no formato da seção 4; depois o `narrar.py --sem-audio` gera o definitivo.
- **Demonstração:** 10 s, umas 20 palavras em 3 partes, com cabeçalho, legenda, rótulo, cartão de dado, certo/errado e a câmera indo a pelo menos 3 lugares. Assunto: achar a ficha 46 entre 64, uma a uma e depois pelo meio (busca binária, seis cortes).

## 10. O que depende da medição

| Decisão | Valor inicial | O que decide |
|---|---|---|
| `processos` x `abas`, navegador | 2 x 2, headless-shell | O mais rápido entre 1x4, 2x2 e 4x1, no navegador que abrir na nuvem |
| `maxDesenhos`, `maxTriangulos` | 40 e 60 mil | A diferença de tempo entre a cena leve e a pesada |
| `fps`, `dpr3d` | 30 e 1 | Meta: 90 s de vídeo em até 25 min. Se passar, baixe primeiro o `fps` para 25 e depois o `dpr3d` para 0,8: falta de nitidez aparece mais que falta de fluidez |
| Voz | Tempos pelos fonemas; 0,34 s por palavra | `create_timed` com o modelo v1.1; se falhar, tempos pelo tamanho das palavras. As pausas mudam até dar 160 palavras por minuto |
| `mp4MaximoMB` | 16 | O caminho de volta: uma página aceita 23 MiB, e o vídeo embutido nela cresce um terço |

## 11. Diferenças em relação à especificação

- **Modelo de voz:** `kokoro-v1.0.onnx` e `voices-v1.0.bin` vêm da versão `model-files-v1.1`, não da `v1.0`. É o mesmo modelo exportado de novo, a versão que a `kokoro-onnx` 0.7.0 indica e a única que informa o tempo de cada fonema. Dispensa o `faster-whisper`, que baixaria modelo de um site talvez bloqueado na nuvem. Ficam em `~/.cache/aula-video/modelos-v1.1/`.
- **`narrar.py` escreve no `narrado.json`,** não no `roteiro.json`: o aprovado fica intacto e a narração pode ser refeita.
- **MP4 em duas etapas,** quadros e depois montagem, em vez de direto pelo Remotion: é o que permite retomar e refazer só uma cena. Trechos de vídeo colados também retomariam, mas deixam emendas de som e de compressão.
- **`swangle` vem do `renderizar.py`;** o `remotion.config.ts` continua com `angle`, para abrir o Studio numa máquina com placa.
