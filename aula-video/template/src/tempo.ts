import { Easing, interpolate } from 'remotion';
import desempenho from '../desempenho.json';
import dados from './narrado.json';
import type { Narrado, TempoDaFrase, TempoDaParte, Trecho } from './tipos';

/** O arquivo como veio do narrar.py, em segundos. Nas cenas, use `aula`, que já está em quadros. */
export const narrado = dados as unknown as Narrado;

/** Quem entra: rápido no começo, sem tranco no fim. */
export const CHEGADA = Easing.out(Easing.cubic);
/** Quem vai de um lugar a outro, como a câmera. */
export const PERCURSO = Easing.inOut(Easing.cubic);

// ---------------------------------------------------------------------------
// Segundos em quadros
// ---------------------------------------------------------------------------

/** Instante em segundos -> quadro inteiro. É a mesma conta do comum.py. */
export function quadroDe(segundos: number): number {
  return Math.floor(segundos * desempenho.fps + 0.5);
}

/**
 * Duração em quadros. Pode dar fração (0,3 quadro de atraso entre vizinhas, por exemplo):
 * não arredonde, `progresso` e `interpolate` aceitam.
 */
export function seg(segundos: number): number {
  return Math.round(segundos * desempenho.fps * 1e6) / 1e6;
}

/** 0 antes de `de`, 1 depois de `ate`, e a curva no meio. Nunca passa desses limites. */
export function progresso(
  quadro: number,
  de: number,
  ate: number,
  curva: (x: number) => number = CHEGADA,
): number {
  if (ate <= de) return quadro >= de ? 1 : 0;
  return interpolate(quadro, [de, ate], [0, 1], {
    easing: curva,
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
}

// ---------------------------------------------------------------------------
// Linha do tempo
// ---------------------------------------------------------------------------

function montarPartes(): TempoDaParte[] {
  if (!narrado.partes?.length) {
    throw new Error('O src/narrado.json não tem nenhuma parte. Gere de novo com o narrar.py.');
  }
  return narrado.partes.map((parte, indice) => ({
    id: parte.id,
    tipo: parte.tipo,
    titulo: parte.titulo,
    indice,
    inicio: quadroDe(parte.inicio),
    fim: quadroDe(parte.fim),
    frases: parte.frases.map((frase) => ({
      texto: frase.texto,
      destaque: frase.destaque,
      inicio: quadroDe(frase.inicio),
      fim: quadroDe(frase.inicio + frase.duracao),
      palavras: frase.palavras.map((palavra) => ({
        texto: palavra.texto,
        inicio: quadroDe(palavra.inicio),
        fim: quadroDe(palavra.fim),
      })),
    })),
  }));
}

export const aula: {
  fps: number;
  total: number;
  partes: TempoDaParte[];
  parte(id: string): TempoDaParte;
} = {
  fps: desempenho.fps,
  total: quadroDe(narrado.duracao),
  partes: montarPartes(),
  parte(id) {
    const achada = this.partes.find((parte) => parte.id === id);
    if (!achada) {
      const ids = this.partes.map((parte) => parte.id).join(', ');
      throw new Error(`A aula não tem a parte "${id}". As que existem: ${ids}.`);
    }
    return achada;
  },
};

/** A parte que está no ar. As partes são coladas, então sempre há uma. */
export function parteEm(quadro: number): TempoDaParte {
  let atual = aula.partes[0];
  for (const parte of aula.partes) if (parte.inicio <= quadro) atual = parte;
  return atual;
}

// ---------------------------------------------------------------------------
// Palavras
// ---------------------------------------------------------------------------

const BORDAS = /^[\s"'“”‘’«»([]+|[\s"'“”‘’«»)\].,;:!?…]+$/g;

function limpar(palavra: string): string {
  return palavra.replace(BORDAS, '').normalize('NFC').toLocaleLowerCase('pt-BR');
}

/** Primeiro e último índice da palavra, ou das palavras seguidas, dentro da frase. */
function acharPalavras(palavras: { texto: string }[], procurada: string): [number, number] | null {
  const alvo = procurada.split(/\s+/).map(limpar).filter(Boolean);
  if (!alvo.length) return null;
  const ditas = palavras.map((palavra) => limpar(palavra.texto));
  for (let i = 0; i + alvo.length <= ditas.length; i++) {
    if (alvo.every((palavra, k) => ditas[i + k] === palavra)) return [i, i + alvo.length - 1];
  }
  return null;
}

/** Quadro em que a palavra começa a ser dita. Aceita duas seguidas: "busca binária". */
export function quandoDiz(t: TempoDaParte, palavra: string, frase?: number): number {
  if (frase !== undefined && !t.frases[frase]) {
    throw new Error(
      `A cena "${t.id}" pediu a frase ${frase}, mas a parte só tem ${t.frases.length}, contando de 0.`,
    );
  }
  const onde = frase === undefined ? t.frases : [t.frases[frase]];
  for (const candidata of onde) {
    const achadas = acharPalavras(candidata.palavras, palavra);
    if (achadas) return candidata.palavras[achadas[0]].inicio;
  }
  const texto = onde.map((candidata) => `"${candidata.texto}"`).join(' ');
  throw new Error(
    `A cena "${t.id}" espera a palavra "${palavra}", que não é dita ali. O texto é: ${texto}`,
  );
}

// ---------------------------------------------------------------------------
// Telas da legenda: de 2 a 4 palavras por vez, com as quebras do estilo.md
// ---------------------------------------------------------------------------

export type Pedaco = { texto: string; destaque: boolean };

export type Tela = Trecho & {
  parte: number;
  frase: number;
  texto: string;
  /** O mesmo texto, separado onde entra a etiqueta. */
  pedacos: Pedaco[];
  /** Quadro em que a etiqueta abre, se a palavra em destaque está nesta tela. */
  abre: number | null;
};

/** Letras que cabem em 72 px e, encolhendo até 60 px, o máximo. */
export const LETRAS_DA_TELA = { folgado: 18, maximo: 22 };

const conjunto = (lista: string) => new Set(lista.split(' '));

/** Vão sempre com a palavra seguinte. */
const FRACAS = conjunto(
  'a o as os um uma uns umas ao aos à às de do da dos das em no na nos nas num numa por pelo pela ' +
    'pelos pelas para pra pro com sem sob sobre entre até que e ou se nem mas',
);
/** Ficam melhor com a palavra seguinte, mas podem fechar a tela. */
const PRENDEM = conjunto(
  'seu sua seus suas meu minha este esta esse essa aquele aquela cada não só já mais menos muito ' +
    'muita todo toda todos todas é são quando como onde tão bem',
);
const NUMEROS = conjunto(
  'dois duas três quatro cinco seis sete oito nove dez onze doze treze quinze vinte trinta quarenta ' +
    'cinquenta sessenta setenta oitenta noventa cem cento duzentos trezentos quinhentos mil',
);

const semPontoNoFim = (texto: string) => texto.replace(/[\s.,;:…]+$/, '');

function textoDaTela(palavras: string[], de: number, ate: number): string {
  return semPontoNoFim(palavras.slice(de, ate + 1).join(' '));
}

/** Quanto pior a tela, maior o custo. A quebra escolhida é a de menor soma na frase inteira. */
function custoDaTela(
  palavras: string[],
  inicios: number[],
  fimDaFrase: number,
  destaque: [number, number] | null,
  de: number,
  ate: number,
): number {
  const ultima = palavras.length - 1;
  const quantas = ate - de + 1;
  const letras = textoDaTela(palavras, de, ate).length;
  let custo = 10 + Math.abs(letras - 13) * 0.5;

  if (quantas > 4) custo += 400 * (quantas - 4);
  // Encolher a letra é o último recurso antes de quebrar em lugar proibido.
  if (letras > LETRAS_DA_TELA.maximo) custo += 1000 + 40 * (letras - LETRAS_DA_TELA.maximo);
  else if (letras > LETRAS_DA_TELA.folgado) custo += 110 + 10 * (letras - LETRAS_DA_TELA.folgado);
  // Só fica sozinha a palavra comprida.
  if (quantas === 1 && ultima > 0) custo += letras >= 10 ? 4 : 90;

  for (let k = de; k < ate; k++) {
    if (/[.:;?!…]$/.test(palavras[k])) custo += 80;
    else if (/,$/.test(palavras[k])) custo += 40;
  }

  if (ate < ultima) {
    const palavra = limpar(palavras[ate]);
    const proximaPrende = !FRACAS.has(limpar(palavras[ate + 1]));
    if (/[.,:;?!…]$/.test(palavras[ate])) custo -= 14;
    else if (FRACAS.has(palavra)) custo += 300;
    else if (/^\d/.test(palavra) && proximaPrende) custo += 300;
    else if (NUMEROS.has(palavra) && proximaPrende) custo += 60;
    else if (PRENDEM.has(palavra)) custo += 25;
    if (destaque && destaque[0] <= ate && ate < destaque[1]) custo += 500;
  }

  const dura = (ate < ultima ? inicios[ate + 1] : fimDaFrase) - inicios[de];
  const minimo = seg(0.5);
  if (dura < minimo) custo += (30 * (minimo - dura)) / minimo;
  return custo;
}

/** Divide a frase em telas e devolve a primeira e a última palavra de cada uma. */
function quebrarFrase(frase: TempoDaFrase, palavras: string[]): [number, number][] {
  const inicios = frase.palavras.map((palavra) => palavra.inicio);
  const destaque = frase.destaque ? acharPalavras(frase.palavras, frase.destaque) : null;
  const melhor: { custo: number; de: number }[] = [];
  for (let ate = 0; ate < palavras.length; ate++) {
    melhor[ate] = { custo: Infinity, de: 0 };
    for (let de = 0; de <= ate; de++) {
      const custo =
        (de > 0 ? melhor[de - 1].custo : 0) +
        custoDaTela(palavras, inicios, frase.fim, destaque, de, ate);
      if (custo < melhor[ate].custo) melhor[ate] = { custo, de };
    }
  }
  const telas: [number, number][] = [];
  for (let ate = palavras.length - 1; ate >= 0; ate = melhor[ate].de - 1) {
    telas.unshift([melhor[ate].de, ate]);
  }
  return telas;
}

function montarTelas(partes: TempoDaParte[], total: number): Tela[] {
  const telas: Tela[] = [];
  for (const parte of partes) {
    parte.frases.forEach((frase, indiceDaFrase) => {
      // A pontuação vem do texto; se a contagem não bater, vale o que está na lista de palavras.
      const doTexto = frase.texto.trim().split(/\s+/);
      const palavras =
        doTexto.length === frase.palavras.length
          ? doTexto
          : frase.palavras.map((palavra) => palavra.texto);
      const destaque = frase.destaque ? acharPalavras(frase.palavras, frase.destaque) : null;
      for (const [de, ate] of quebrarFrase(frase, palavras)) {
        const temEtiqueta = destaque !== null && destaque[0] >= de && destaque[1] <= ate;
        const pedacos: Pedaco[] = [];
        const juntar = (inicio: number, fim: number, comEtiqueta: boolean) => {
          const texto = palavras.slice(inicio, fim + 1).join(' ');
          const noFim = comEtiqueta || fim === ate;
          if (texto) pedacos.push({ texto: noFim ? semPontoNoFim(texto) : texto, destaque: comEtiqueta });
        };
        if (temEtiqueta) {
          juntar(de, destaque[0] - 1, false);
          juntar(destaque[0], destaque[1], true);
          juntar(destaque[1] + 1, ate, false);
        } else {
          juntar(de, ate, false);
        }
        telas.push({
          parte: parte.indice,
          frase: indiceDaFrase,
          inicio: frase.palavras[de].inicio,
          fim: total,
          texto: pedacos.map((pedaco) => pedaco.texto).join(' '),
          pedacos,
          abre: temEtiqueta ? frase.palavras[destaque[0]].inicio : null,
        });
      }
    });
  }
  telas.forEach((tela, i) => {
    if (i === 0) tela.inicio = 0;
    if (i > 0) telas[i - 1].fim = tela.inicio;
  });
  return telas;
}

/** Cada tela fica até a próxima. A primeira já aparece no quadro 0, que pode virar capa. */
export const telas: Tela[] = montarTelas(aula.partes, aula.total);

export function telaEm(quadro: number): Tela | null {
  let atual: Tela | null = telas[0] ?? null;
  for (const tela of telas) if (tela.inicio <= quadro) atual = tela;
  return atual;
}
