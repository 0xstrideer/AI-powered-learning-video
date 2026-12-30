import larguras from './larguras.json';

// Este arquivo não importa nenhum outro da aula. As cenas usam os cartões, os cartões usam estas
// medidas já ao carregar, e o layout.ts precisa das cenas: juntos, um esperaria pelo outro.

// ---------------------------------------------------------------------------
// Zonas da tela, em px. A tabela está no estilo.md, seção 2.
// ---------------------------------------------------------------------------

export const TELA = { largura: 1080, altura: 1920 };

/** Onde fica o canvas 3D. Em cima e embaixo ele some num degradê. */
export const PALCO = { x: 0, y: 330, largura: 1080, altura: 1070, degrade: 70 };

/** O palco sem o degradê: a peça em foco, o rótulo e o selo ficam inteiros aqui dentro. */
export const LIVRE = { x: 96, largura: 888, topo: 400, base: 1330, baseComCartao: 1050 };

export const CABECALHO = { x: 96, direita: 984, tema: 232, titulo: 306, trilha: 222 };
export const CARTAO = { x: 96, y: 1136, largura: 888, altura: 256 };
export const LEGENDA = { centro: 540, largura: 800, base: 1514 };

export type Ponto = { x: number; y: number };
export type Retangulo = { x: number; y: number; largura: number; altura: number };

// ---------------------------------------------------------------------------
// Largura dos textos, sem navegador
// ---------------------------------------------------------------------------

export type Peso = 500 | 600 | 700 | 800;

/**
 * larguras.json traz a largura de cada letra da Archivo, em milésimos do tamanho da fonte. A conta
 * não desconta o ajuste entre pares de letras, que só estreita o texto: o resultado nunca é menor
 * que o real, então o que cabe aqui cabe na tela.
 */
const porPeso = Object.fromEntries(
  ([500, 600, 700, 800] as Peso[]).map((peso) => [
    peso,
    new Map([...larguras.letras].map((letra, i) => [letra, larguras[`${peso}`][i] / 1000])),
  ]),
) as Record<Peso, Map<string, number>>;

/** Trecho entre crases vai na fonte de código: "rode `npm start`". */
export function separarCodigo(texto: string): { texto: string; codigo: boolean }[] {
  return texto
    .split(/`([^`]+)`/)
    .map((trecho, i) => ({ texto: trecho, codigo: i % 2 === 1 }))
    .filter((trecho) => trecho.texto);
}

export function larguraDoTexto(texto: string, peso: Peso, tamanho: number): number {
  let soma = 0;
  for (const trecho of separarCodigo(texto.normalize('NFC'))) {
    for (const letra of trecho.texto) soma += trecho.codigo ? 0.6 : (porPeso[peso].get(letra) ?? 0.75);
  }
  return soma * tamanho;
}

/** O tamanho pedido ou, se o texto não couber na largura, o maior que cabe. */
export function tamanhoQueCabe(texto: string, peso: Peso, tamanho: number, largura: number): number {
  const ocupa = larguraDoTexto(texto, peso, tamanho);
  return ocupa > largura ? (tamanho * largura) / ocupa : tamanho;
}

/** Topo de uma linha de texto para a linha de base cair em `base`. Medidas da Archivo. */
export function topoDaLinha(base: number, tamanho: number, alturaDaLinha: number): number {
  return base - alturaDaLinha / 2 - ((0.878 - 0.21) / 2) * tamanho;
}
