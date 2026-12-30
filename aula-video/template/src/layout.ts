// Quem importa daqui também recebe as zonas da tela e a largura dos textos. Vem antes de tudo, para já
// estar pronto quando as cenas carregam.
export * from './medidas';

import type * as React from 'react';
import { montagem } from './cenas';
import { larguraDoTexto, LIVRE, type Ponto, type Retangulo, TELA } from './medidas';
import { aula, PERCURSO, progresso, seg } from './tempo';
import type { Caixa, DadosRotulo, EstadoCamera, TempoDaParte, Trecho, Vec3 } from './tipos';
import { caixaDaPeca, caixasDoMapa, cameraEm, planoEm, projetar } from './tres-d/camera';

const limitar = (v: number, menor: number, maior: number) => Math.max(menor, Math.min(maior, v));

// ---------------------------------------------------------------------------
// Cartões e o espaço que eles tomam do 3D
// ---------------------------------------------------------------------------

/** O palco leva isto para encolher ou voltar. */
const MOVE_PALCO = seg(15 / 30);
export const SAIDA = seg(6 / 30);

export type CartaoPronto = {
  chave: string;
  Conteudo: React.FC;
  ate: number;
  /** Quadro em que começa a entrar; null se o vídeo já abre com ele no lugar. */
  entra: number | null;
  /** Quadro em que começa a sair; null se fica até o fim do vídeo. */
  sai: number | null;
};

function prepararCartoes(): { cartoes: CartaoPronto[]; semEspaco: Trecho[] } {
  const cartoes: CartaoPronto[] = [];
  /** Trechos em que o palco está encolhido, já com o tempo de encolher. */
  const semEspaco: Trecho[] = [];
  const some = (cartao?: CartaoPronto) =>
    !cartao ? -Infinity : cartao.sai === null ? Infinity : cartao.sai + SAIDA;

  for (const t of aula.partes) {
    const pedidos = (montagem.cenas[t.id]?.cartoes?.(t) ?? [])
      .map((cartao) => ({ ...cartao, de: Math.max(cartao.de, t.inicio), ate: Math.min(cartao.ate, t.fim) }))
      .filter((cartao) => cartao.ate > cartao.de)
      .sort((a, b) => a.de - b.de);

    for (const { de, ate, Conteudo } of pedidos) {
      // Quem vai até o fim da parte só sai no começo da seguinte, porque só lá se sabe se o mesmo
      // cartão continua. Assim os quadros desta parte não dependem da próxima cena.
      const sai = ate >= aula.total ? null : ate >= t.fim ? ate : Math.max(de, ate - SAIDA);
      const anterior = cartoes[cartoes.length - 1];

      if (anterior && anterior.Conteudo === Conteudo && de <= anterior.ate) {
        anterior.ate = ate;
        anterior.sai = sai;
      } else {
        // O palco encolhe antes, para o cartão nunca aparecer em cima do 3D.
        const encolhe = de <= 0 ? -Infinity : Math.max(t.inicio, de - MOVE_PALCO);
        const ultimo = semEspaco[semEspaco.length - 1];
        const jaEncolhido = ultimo !== undefined && encolhe <= ultimo.fim;
        if (!jaEncolhido) semEspaco.push({ inicio: encolhe, fim: encolhe });
        cartoes.push({
          chave: `${t.id}-${cartoes.length}`,
          Conteudo,
          ate,
          entra: de <= 0 ? null : Math.max(de, some(anterior), jaEncolhido ? de : encolhe + MOVE_PALCO),
          sai,
        });
      }
      semEspaco[semEspaco.length - 1].fim = some(cartoes[cartoes.length - 1]);
    }
  }
  return { cartoes, semEspaco };
}

let cartoesProntos: ReturnType<typeof prepararCartoes> | null = null;

function cartoesEEspaco() {
  cartoesProntos ??= prepararCartoes();
  return cartoesProntos;
}

export function cartoesDaAula(): CartaoPronto[] {
  return cartoesEEspaco().cartoes;
}

/** O espaço livre naquele quadro. `centroY` é onde o alvo da câmera aparece. */
export type Janela = { topo: number; base: number; altura: number; centroY: number };

export function janelaEm(quadro: number): Janela {
  let encolhido = 0;
  for (const { inicio, fim } of cartoesEEspaco().semEspaco) {
    const encolhe = progresso(quadro, inicio, inicio + MOVE_PALCO, PERCURSO);
    const volta = progresso(quadro, fim, fim + MOVE_PALCO, PERCURSO);
    encolhido = Math.max(encolhido, Math.min(encolhe, 1 - volta));
  }
  const base = LIVRE.base + (LIVRE.baseComCartao - LIVRE.base) * encolhido;
  return { topo: LIVRE.topo, base, altura: base - LIVRE.topo, centroY: (LIVRE.topo + base) / 2 };
}

// ---------------------------------------------------------------------------
// Rótulos: o lugar é escolhido uma vez, e por quadro só a âncora anda
// ---------------------------------------------------------------------------

/** Medidas da caixa e da linha de chamada: 44 px para o lado, 64 para cima e o resto reto. */
export const ROTULO = {
  largura: 420,
  /** Folga à esquerda, que já conta a barra, e à direita. */
  margem: { esquerda: 28, direita: 24 },
  altura: 116,
  alturaSemApoio: 74,
  linha: { afasta: 92, lado: 44, sobe: 64 },
};
/** O ícone fica 30 px acima da peça. */
export const SELO = { raio: 44, anel: 8, acima: 74 };

export type RotuloPronto = {
  chave: string;
  parte: TempoDaParte;
  dados: DadosRotulo;
  de: number;
  ate: number;
  /** Sem título: só o X ou o visto. */
  selo: boolean;
  lado: 'esquerda' | 'direita';
  largura: number;
  altura: number;
  /** Canto da caixa em relação à âncora. */
  dx: number;
  dy: number;
};

export type PosicaoDoRotulo = { ancora: Ponto; cotovelo: Ponto; chegada: Ponto; caixa: Retangulo };

export function pontoDaAncora({ dados, parte }: RotuloPronto, quadro: number): Vec3 {
  if (typeof dados.ancora === 'function') return dados.ancora(quadro);
  if (typeof dados.ancora !== 'string') return dados.ancora;
  const { centro, tamanho } = caixaDaPeca(dados.ancora, `Um rótulo da cena "${parte.id}"`);
  return [centro[0], centro[1] + tamanho[1] / 2, centro[2]];
}

/** Desenha a posição a partir da âncora já na tela. A caixa nunca sai do espaço livre. */
function posicionar(rotulo: RotuloPronto, ancora: Ponto, janela: Janela): PosicaoDoRotulo {
  const { largura, altura } = rotulo;
  const caixa = {
    x: limitar(ancora.x + rotulo.dx, LIVRE.x, LIVRE.x + LIVRE.largura - largura),
    y: limitar(ancora.y + rotulo.dy, janela.topo, janela.base - altura),
    largura,
    altura,
  };
  const sentido = rotulo.lado === 'direita' ? 1 : -1;
  const chegada = { x: sentido > 0 ? caixa.x : caixa.x + largura, y: caixa.y + altura / 2 };
  // A linha sai em diagonal e entra reta na caixa, com pelo menos 14 px de trecho reto.
  const falta = Math.max(0, (chegada.x - ancora.x) * sentido - 14);
  const diagonal = Math.min(falta, Math.abs(chegada.y - ancora.y) * (ROTULO.linha.lado / ROTULO.linha.sobe));
  return { ancora, chegada, cotovelo: { x: ancora.x + sentido * diagonal, y: chegada.y }, caixa };
}

export function posicaoDoRotulo(rotulo: RotuloPronto, quadro: number): PosicaoDoRotulo {
  const ancora = projetar(pontoDaAncora(rotulo, quadro), cameraEm(quadro));
  return posicionar(rotulo, ancora, janelaEm(quadro));
}

/** Contorno da caixa 3D na tela: o fecho convexo dos oito cantos. */
export function silhueta({ centro, tamanho }: Caixa, c: EstadoCamera): Ponto[] {
  const cantos: Ponto[] = [];
  for (let i = 0; i < 8; i++) {
    const sinais = [i & 1, i & 2, i & 4].map((bit) => (bit ? 0.5 : -0.5));
    cantos.push(projetar(centro.map((v, k) => v + sinais[k] * tamanho[k]) as Vec3, c));
  }
  cantos.sort((a, b) => a.x - b.x || a.y - b.y);
  const vira = (o: Ponto, a: Ponto, b: Ponto) => (a.x - o.x) * (b.y - o.y) - (a.y - o.y) * (b.x - o.x);
  const metade = (pontos: Ponto[]) => {
    const fecho: Ponto[] = [];
    for (const p of pontos) {
      while (fecho.length > 1 && vira(fecho[fecho.length - 2], fecho[fecho.length - 1], p) <= 0) fecho.pop();
      fecho.push(p);
    }
    return fecho.slice(0, -1);
  };
  return [...metade(cantos), ...metade([...cantos].reverse())];
}

/** Área do contorno que fica debaixo do retângulo, em px². */
export function areaCoberta(contorno: Ponto[], r: Retangulo): number {
  const bordas = [
    (p: Ponto) => p.x - r.x,
    (p: Ponto) => r.x + r.largura - p.x,
    (p: Ponto) => p.y - r.y,
    (p: Ponto) => r.y + r.altura - p.y,
  ];
  let pontos = contorno;
  for (const dentro of bordas) {
    const recorte: Ponto[] = [];
    pontos.forEach((a, i) => {
      const b = pontos[(i + 1) % pontos.length];
      const da = dentro(a);
      const db = dentro(b);
      if (da >= 0) recorte.push(a);
      if (da * db < 0) {
        const t = da / (da - db);
        recorte.push({ x: a.x + (b.x - a.x) * t, y: a.y + (b.y - a.y) * t });
      }
    });
    pontos = recorte;
  }
  const dobro = pontos.reduce((soma, a, i) => {
    const b = pontos[(i + 1) % pontos.length];
    return soma + a.x * b.y - b.x * a.y;
  }, 0);
  return Math.abs(dobro) / 2;
}

export function seTocam(a: Retangulo, b: Retangulo, margem = 0): boolean {
  return (
    a.x < b.x + b.largura + margem &&
    b.x < a.x + a.largura + margem &&
    a.y < b.y + b.altura + margem &&
    b.y < a.y + a.altura + margem
  );
}

const contem = (r: Retangulo, p: Ponto, margem = 0) =>
  seTocam(r, { x: p.x, y: p.y, largura: 0, altura: 0 }, margem);

/** A linha de chamada passa por cima do retângulo? */
function linhaCruza({ ancora, cotovelo, chegada }: PosicaoDoRotulo, r: Retangulo): boolean {
  for (let i = 0; i <= 10; i++) {
    const t = i / 10;
    if (contem(r, { x: ancora.x + (cotovelo.x - ancora.x) * t, y: ancora.y + (cotovelo.y - ancora.y) * t })) return true;
    if (contem(r, { x: cotovelo.x + (chegada.x - cotovelo.x) * t, y: chegada.y })) return true;
  }
  return false;
}

const AFASTA = [92, 76, 60, 44, 30, 20, 120, 150, 190, 240, 300, 380, 470, 580];
const SOBE = [
  -64, -46, -84, -106, -130, -160, -195, -235, -280, -330, -385, -445, -510, -580, -24, 0, 24, 50, 80, 115, 155,
  200, 250, 305, 365, 430, 500,
];

/**
 * Escolhe a posição de menor custo: perto da âncora, para cima, sem tampar a peça em foco nem outro
 * rótulo e, se der, na parte vazia do palco. Usa a câmera do meio do intervalo.
 */
function escolherLugar(rotulo: RotuloPronto, vizinhos: RotuloPronto[]): void {
  const { dados, largura, altura } = rotulo;
  const meio = Math.floor((rotulo.de + rotulo.ate) / 2);
  const camera = cameraEm(meio);
  const janela = janelaEm(meio);
  const ancora = projetar(pontoDaAncora(rotulo, meio), camera);

  const emFoco = new Set(planoEm(meio).foco);
  if (typeof dados.ancora === 'string') emFoco.add(caixaDaPeca(dados.ancora, 'Um rótulo'));
  const contornosDoFoco = [...emFoco].map((caixa) => silhueta(caixa, camera));
  const outros = caixasDoMapa().filter((caixa) => !emFoco.has(caixa));
  const outrosContornos = outros.map((caixa) => silhueta(caixa, camera));
  const coberta = (contornos: Ponto[][], caixa: Retangulo) =>
    Math.min(1, contornos.reduce((soma, c) => soma + areaCoberta(c, caixa), 0) / (largura * altura));

  // Os outros rótulos no ar ao mesmo tempo, conferidos em vários quadros porque cada um segue a sua peça.
  const encontros = vizinhos.flatMap((vizinho) => {
    const de = Math.max(rotulo.de, vizinho.de);
    const ate = Math.min(rotulo.ate, vizinho.ate) - 1;
    return [de, Math.floor((de + ate) / 2), ate].map((quadro) => ({
      ancora: projetar(pontoDaAncora(rotulo, quadro), cameraEm(quadro)),
      janela: janelaEm(quadro),
      vizinho: posicaoDoRotulo(vizinho, quadro),
    }));
  });

  const preferido = ancora.x <= TELA.largura / 2 + 60 ? 'direita' : 'esquerda';
  const lados: RotuloPronto['lado'][] = dados.lado ? [dados.lado] : ['direita', 'esquerda'];
  let menor = Infinity;
  let escolhido = { lado: dados.lado ?? preferido, afasta: ROTULO.linha.afasta, sobe: -ROTULO.linha.sobe };

  const testar = (lado: RotuloPronto['lado'], afasta: number, sobe: number): RotuloPronto => ({
    ...rotulo,
    lado,
    dx: lado === 'direita' ? afasta : -afasta - largura,
    dy: sobe - altura / 2,
  });

  for (const lado of lados) {
    for (const afasta of AFASTA) {
      for (const sobe of SOBE) {
        const tentativa = testar(lado, afasta, sobe);
        const caixa = { x: ancora.x + tentativa.dx, y: ancora.y + tentativa.dy, largura, altura };
        const cabe =
          caixa.x >= LIVRE.x &&
          caixa.x + largura <= LIVRE.x + LIVRE.largura &&
          caixa.y >= janela.topo &&
          caixa.y + altura <= janela.base;
        if (!cabe) continue;

        let custo = 0.25 * Math.abs(afasta - ROTULO.linha.afasta) + 0.25 * Math.abs(sobe + ROTULO.linha.sobe);
        if (sobe > -20) custo += 40;
        if (lado !== preferido) custo += 15;
        custo += 900 * coberta(contornosDoFoco, caixa) + 120 * coberta(outrosContornos, caixa);
        for (const encontro of encontros) {
          if (custo >= menor) break;
          const minha = posicionar(tentativa, encontro.ancora, encontro.janela);
          if (seTocam(minha.caixa, encontro.vizinho.caixa, 12)) custo += 5000;
          if (contem(minha.caixa, encontro.vizinho.ancora, 16)) custo += 2000;
          if (linhaCruza(encontro.vizinho, minha.caixa) || linhaCruza(minha, encontro.vizinho.caixa)) custo += 400;
        }
        if (custo < menor) {
          menor = custo;
          escolhido = { lado, afasta, sobe };
        }
      }
    }
  }
  Object.assign(rotulo, testar(escolhido.lado, escolhido.afasta, escolhido.sobe));
}

function prepararRotulos(): RotuloPronto[] {
  const prontos: RotuloPronto[] = [];
  for (const parte of aula.partes) {
    const pedidos = [...(montagem.cenas[parte.id]?.rotulos?.(parte) ?? [])].sort((a, b) => a.de - b.de);
    for (const dados of pedidos) {
      const de = Math.max(dados.de, parte.inicio);
      const ate = Math.min(dados.ate, parte.fim);
      if (ate <= de) continue;
      const lado = dados.lado ?? 'direita';
      const base = { chave: `${parte.id}-${prontos.length}`, parte, dados, de, ate, lado };
      if (!dados.titulo) {
        const tamanho = 2 * (SELO.raio + SELO.anel);
        prontos.push({
          ...base,
          selo: true,
          largura: tamanho,
          altura: tamanho,
          dx: -tamanho / 2,
          dy: -SELO.acima - tamanho / 2,
        });
        continue;
      }
      const margens = ROTULO.margem.esquerda + ROTULO.margem.direita;
      const escrito = Math.max(
        larguraDoTexto(dados.titulo, 700, 38),
        dados.texto ? larguraDoTexto(dados.texto, 500, 30) : 0,
      );
      const rotulo: RotuloPronto = {
        ...base,
        selo: false,
        largura: Math.min(ROTULO.largura, Math.ceil(escrito) + margens),
        altura: dados.texto ? ROTULO.altura : ROTULO.alturaSemApoio,
        dx: 0,
        dy: 0,
      };
      escolherLugar(rotulo, prontos.filter((outro) => outro.ate > de && outro.de < ate));
      prontos.push(rotulo);
    }
  }
  return prontos;
}

let rotulosProntos: RotuloPronto[] | null = null;

export function rotulosDaAula(): RotuloPronto[] {
  rotulosProntos ??= prepararRotulos();
  return rotulosProntos;
}
