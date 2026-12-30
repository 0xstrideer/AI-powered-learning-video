import type * as THREE from 'three';
import { montagem } from '../cenas';
import { type Janela, janelaEm } from '../layout';
import { LIVRE, PALCO, TELA } from '../medidas';
import { aula, PERCURSO, progresso, seg } from '../tempo';
import type { Caixa, EstadoCamera, Mapa, Plano, TempoDaParte, Vec3 } from '../tipos';

/** O ângulo de sempre: na diagonal, olhando de (1, 1, 1). */
const AZIMUTE = 45;
const ELEVACAO = 35.26;

/** Quanto a câmera leva para chegar, se o plano não diz. */
const CHEGA_EM = seg(0.9);
/** Se a parte nova pede o mesmo enquadramento, a câmera só volta devagar ao começo da deriva. */
const VOLTA_EM = seg(3);
/** Entre um movimento e outro a câmera não para: anda devagar, em velocidade fixa, até o teto. */
const DERIVA = { zoom: 0.04, azimute: 2, dura: seg(6) };
/** O enquadramento já nasce com o espaço que a deriva vai usar. */
const FOLGA = 1 / (1 + DERIVA.zoom);

/** Sem `vezes`, a peça em foco ocupa até esta parte da largura da tela, e o zoom tem um teto. */
const LARGURA_DO_FOCO = 0.6;
const ZOOM_MAXIMO = 2.6;

// ---------------------------------------------------------------------------
// Conta da projeção: a mesma para a câmera do three e para os rótulos em HTML
// ---------------------------------------------------------------------------

const RAD = Math.PI / 180;

const escalar = (a: Vec3, b: Vec3) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];

function eixos(azimute: number, elevacao: number): { direita: Vec3; cima: Vec3; frente: Vec3 } {
  const az = azimute * RAD;
  const el = elevacao * RAD;
  return {
    direita: [Math.cos(az), 0, -Math.sin(az)],
    cima: [-Math.sin(el) * Math.sin(az), Math.cos(el), -Math.sin(el) * Math.cos(az)],
    /** Do alvo para a câmera. */
    frente: [Math.cos(el) * Math.sin(az), Math.sin(el), Math.cos(el) * Math.cos(az)],
  };
}

/** Ponto do 3D -> pixel do vídeo, em 1080x1920. */
export function projetar(ponto: Vec3, c: EstadoCamera): { x: number; y: number } {
  const { direita, cima } = eixos(c.azimute, c.elevacao);
  const d: Vec3 = [ponto[0] - c.alvo[0], ponto[1] - c.alvo[1], ponto[2] - c.alvo[2]];
  return {
    x: TELA.largura / 2 + c.zoom * escalar(d, direita),
    y: c.centroY - c.zoom * escalar(d, cima),
  };
}

/** Põe a câmera do three no mesmo lugar que `projetar` usa. */
export function aplicarCamera(camera: THREE.OrthographicCamera, c: EstadoCamera): void {
  const { frente } = eixos(c.azimute, c.elevacao);
  const longe = 100;
  camera.position.set(
    c.alvo[0] + longe * frente[0],
    c.alvo[1] + longe * frente[1],
    c.alvo[2] + longe * frente[2],
  );
  camera.up.set(0, 1, 0);
  camera.lookAt(c.alvo[0], c.alvo[1], c.alvo[2]);

  // `manual` impede o react-three-fiber de refazer a janela pelo tamanho do canvas. O zoom do three
  // fica em 1 porque ele amplia em volta do centro da janela, que não é o alvo, e soltaria os rótulos.
  (camera as THREE.OrthographicCamera & { manual?: boolean }).manual = true;
  camera.zoom = 1;
  camera.left = (PALCO.x - TELA.largura / 2) / c.zoom;
  camera.right = camera.left + PALCO.largura / c.zoom;
  camera.top = (c.centroY - PALCO.y) / c.zoom;
  camera.bottom = camera.top - PALCO.altura / c.zoom;
  camera.near = 0.1;
  camera.far = 2 * longe;
  camera.updateProjectionMatrix();
  camera.updateMatrixWorld();
}

// ---------------------------------------------------------------------------
// Enquadramento
// ---------------------------------------------------------------------------

/** Com o mapa ainda vazio, a câmera olha para uma maquete imaginária deste tamanho. */
const MAPA_VAZIO: Mapa = { maquete: { centro: [0, 0.6, 0], tamanho: [9, 1.2, 3] } };

export function caixasDoMapa(): Caixa[] {
  const caixas = Object.values(montagem.mapa);
  return caixas.length ? caixas : Object.values(MAPA_VAZIO);
}

/** Menor caixa que contém todas. */
export function juntarCaixas(caixas: Caixa[]): Caixa {
  const menor: Vec3 = [Infinity, Infinity, Infinity];
  const maior: Vec3 = [-Infinity, -Infinity, -Infinity];
  for (const { centro, tamanho } of caixas) {
    for (let i = 0; i < 3; i++) {
      menor[i] = Math.min(menor[i], centro[i] - Math.abs(tamanho[i]) / 2);
      maior[i] = Math.max(maior[i], centro[i] + Math.abs(tamanho[i]) / 2);
    }
  }
  return {
    centro: menor.map((v, i) => (v + maior[i]) / 2) as Vec3,
    tamanho: menor.map((v, i) => maior[i] - v) as Vec3,
  };
}

/** Peça que não está no mapa é erro de digitação: para e diz quais existem. */
export function caixaDaPeca(nome: string, quemPede: string): Caixa {
  const caixa = montagem.mapa[nome];
  if (!caixa) {
    const existem = Object.keys(montagem.mapa).join(', ') || 'nenhuma';
    throw new Error(`${quemPede} aponta para a peça "${nome}", que não está no mapa. Peças: ${existem}.`);
  }
  return caixa;
}

function caixasDoFoco(foco: Plano['foco'], quemPede: string): Caixa[] {
  if (foco === undefined) return [];
  if (typeof foco === 'string') return [caixaDaPeca(foco, quemPede)];
  if (Array.isArray(foco)) return foco.map((nome) => caixaDaPeca(nome, quemPede));
  return [foco];
}

type Enquadramento = { alvo: Vec3; largura: number; altura: number };

/** O tamanho das caixas vistas deste ângulo, em unidades, e o ponto que as deixa no centro. */
function enquadrar(caixas: Caixa[], azimute: number, elevacao: number): Enquadramento {
  const { direita, cima } = eixos(azimute, elevacao);
  const medir = (eixo: Vec3) => {
    let menor = Infinity;
    let maior = -Infinity;
    for (const { centro, tamanho } of caixas) {
      const meio = escalar(centro, eixo);
      const metade = tamanho.reduce((soma, lado, i) => soma + Math.abs(lado * eixo[i]), 0) / 2;
      menor = Math.min(menor, meio - metade);
      maior = Math.max(maior, meio + metade);
    }
    return { meio: (menor + maior) / 2, tamanho: Math.max(maior - menor, 0.001) };
  };
  const horizontal = medir(direita);
  const vertical = medir(cima);
  const { centro } = juntarCaixas(caixas);
  const dx = horizontal.meio - escalar(centro, direita);
  const dy = vertical.meio - escalar(centro, cima);
  return {
    alvo: centro.map((v, i) => v + dx * direita[i] + dy * cima[i]) as Vec3,
    largura: horizontal.tamanho,
    altura: vertical.tamanho,
  };
}

// ---------------------------------------------------------------------------
// Planos de todas as partes, em ordem
// ---------------------------------------------------------------------------

export type PlanoPronto = {
  parte: TempoDaParte;
  /** Quando a câmera parte, quando chega e quando começa a derivar. */
  em: number;
  chega: number;
  deriva: number;
  azimute: number;
  elevacao: number;
  vezes: number | undefined;
  /** Caixas em foco; vazio na visão geral. */
  foco: Caixa[];
  enquadra: Enquadramento;
  geral: Enquadramento;
};

function prepararPlanos(): PlanoPronto[] {
  const planos: PlanoPronto[] = [];
  let anterior = { pedido: '', parte: '' };
  for (const t of aula.partes) {
    const pedidos = montagem.cenas[t.id]?.planos(t) ?? [];
    const daParte: Plano[] = (pedidos.length ? pedidos : [{ em: t.inicio }])
      .map((plano) => ({ ...plano, em: Math.min(Math.max(plano.em, t.inicio), t.fim - 1) }))
      .sort((a, b) => a.em - b.em)
      // Dois no mesmo quadro: vale o último.
      .filter((plano, i, todos) => i === todos.length - 1 || todos[i + 1].em > plano.em);

    daParte.forEach((plano, i) => {
      const azimute = plano.azimute ?? AZIMUTE;
      const elevacao = Math.min(plano.elevacao ?? ELEVACAO, 89);
      const pedido = JSON.stringify([plano.foco ?? null, plano.vezes ?? null, azimute, elevacao]);
      const mesmo = pedido === anterior.pedido;
      // Dentro da parte, repetir o enquadramento é continuar nele. De uma parte para outra não dá para
      // juntar: a câmera passaria a depender de cenas mais antigas que a anterior, e o renderizar.py
      // aproveita os quadros de uma parte quando essas mudam.
      if (mesmo && anterior.parte === t.id) return;
      anterior = { pedido, parte: t.id };

      const foco = caixasDoFoco(plano.foco, `Um plano da cena "${t.id}"`);
      const geral = enquadrar(caixasDoMapa(), azimute, elevacao);
      const limite = Math.min(daParte[i + 1]?.em ?? t.fim, t.fim);
      const chega = Math.min(plano.em + (plano.dura ?? CHEGA_EM), limite);
      // O primeiro do vídeo já nasce no lugar.
      const primeiro = planos.length === 0;
      planos.push({
        parte: t,
        em: plano.em,
        chega: primeiro ? plano.em : mesmo ? Math.min(Math.max(chega, plano.em + VOLTA_EM), limite) : chega,
        deriva: primeiro ? plano.em : chega,
        azimute,
        elevacao,
        vezes: plano.vezes,
        foco,
        enquadra: foco.length ? enquadrar(foco, azimute, elevacao) : geral,
        geral,
      });
    });
  }
  return planos;
}

let planosProntos: PlanoPronto[] | null = null;

export function planosDaAula(): PlanoPronto[] {
  planosProntos ??= prepararPlanos();
  return planosProntos;
}

function indiceDoPlano(quadro: number): number {
  const planos = planosDaAula();
  let i = 0;
  while (i + 1 < planos.length && planos[i + 1].em <= quadro) i++;
  return i;
}

/** O plano que manda na câmera naquele quadro. */
export function planoEm(quadro: number): PlanoPronto {
  return planosDaAula()[indiceDoPlano(quadro)];
}

// ---------------------------------------------------------------------------
// Estado da câmera em cada quadro
// ---------------------------------------------------------------------------

/** O maior zoom em que o mapa inteiro cabe no espaço livre daquele quadro. */
function zoomGeral(plano: PlanoPronto, janela: Janela): number {
  return FOLGA * Math.min(LIVRE.largura / plano.geral.largura, janela.altura / plano.geral.altura);
}

function zoomDoPlano(plano: PlanoPronto, janela: Janela): number {
  const geral = zoomGeral(plano, janela);
  if (plano.vezes !== undefined) return geral * plano.vezes;
  if (!plano.foco.length) return geral;
  const noFoco = Math.min(
    (LARGURA_DO_FOCO * TELA.largura) / plano.enquadra.largura,
    (FOLGA * janela.altura) / plano.enquadra.altura,
  );
  return Math.min(Math.max(noFoco, geral), ZOOM_MAXIMO * geral);
}

/** Quantas vezes a visão geral este plano aproxima. */
export function aproximacao(plano: PlanoPronto, quadro: number): number {
  const janela = janelaEm(quadro);
  return zoomDoPlano(plano, janela) / zoomGeral(plano, janela);
}

/** A câmera já no plano, com a deriva que ela tem naquele quadro. */
function estadoDoPlano(plano: PlanoPronto, quadro: number, janela: Janela): EstadoCamera {
  const andou = progresso(quadro, plano.deriva, plano.deriva + DERIVA.dura, (x) => x);
  // De longe, a maquete gira um pouco; de perto, a câmera continua chegando.
  const gira = !plano.foco.length && (plano.vezes ?? 1) <= 1.05;
  return {
    alvo: plano.enquadra.alvo,
    zoom: zoomDoPlano(plano, janela) * (gira ? 1 : 1 + DERIVA.zoom * andou),
    azimute: plano.azimute + (gira ? DERIVA.azimute * andou : 0),
    elevacao: plano.elevacao,
    centroY: janela.centroY,
  };
}

const entre = (a: number, b: number, t: number) => a + (b - a) * t;

/**
 * Onde a câmera está. É função só do quadro: junta os planos de todas as partes, e cada um sai de
 * onde a câmera estava. O zoom é refeito a cada quadro porque o espaço muda quando entra cartão.
 */
export function cameraEm(quadro: number): EstadoCamera {
  const planos = planosDaAula();
  const i = indiceDoPlano(quadro);
  const atual = planos[i];
  const janela = janelaEm(quadro);
  if (i === 0 || quadro >= atual.chega) return estadoDoPlano(atual, quadro, janela);

  const de = estadoDoPlano(planos[i - 1], atual.em, janela);
  const ate = estadoDoPlano(atual, quadro, janela);
  const t = progresso(quadro, atual.em, atual.chega, PERCURSO);
  return {
    alvo: de.alvo.map((v, k) => entre(v, ate.alvo[k], t)) as Vec3,
    // Por multiplicação: somando, a chegada parece dar um tranco.
    zoom: de.zoom * (ate.zoom / de.zoom) ** t,
    azimute: entre(de.azimute, ate.azimute, t),
    elevacao: entre(de.elevacao, ate.elevacao, t),
    centroY: janela.centroY,
  };
}
