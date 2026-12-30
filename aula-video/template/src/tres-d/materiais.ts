import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { tema } from '../temas';
import type { Vec3 } from '../tipos';

// Do que as peças do pecas.tsx são feitas. Cada forma e cada textura é criada uma vez e serve a
// todas as peças iguais. Para montar uma cena, daqui só costuma ser preciso `misturar`; as outras
// funções são para quem vai desenhar uma forma própria.

// ---------------------------------------------------------------------------
// Cor
// ---------------------------------------------------------------------------

const rascunho = [new THREE.Color(), new THREE.Color()];

/** Uma cor a caminho de outra: 0 dá a primeira, 1 dá a segunda. A conta é em luz linear, como a do 3D. */
export function misturar(de: string, para: string, quanto: number): string {
  if (quanto <= 0) return de;
  if (quanto >= 1) return para;
  return `#${rascunho[0].set(de).lerp(rascunho[1].set(para), quanto).getHexString()}`;
}

// ---------------------------------------------------------------------------
// Formas em 3D
// ---------------------------------------------------------------------------

export type Forma = THREE.BufferGeometry;

const prontas = new Map<string, Forma>();

/** A forma com estas medidas. Só na primeira vez ela é feita. */
export function umaVez(nome: string, medidas: unknown[], fazer: () => Forma): Forma {
  const chave = JSON.stringify([nome, ...medidas]);
  let pronta = prontas.get(chave);
  if (!pronta) {
    pronta = fazer();
    prontas.set(chave, pronta);
  }
  return pronta;
}

/** O que muda de uma parte da peça para outra. */
export type Acabamento = {
  /** Onde a parte fica, a partir do centro da peça. */
  centro?: Vec3;
  /** Quanto a aresta arredonda ou chanfra, em unidades. Com 0, fica viva. */
  raio?: number;
  /** Mais clara (1.5) ou mais escura (0.5) que a cor da peça. */
  luz?: number;
  /** Quanto a aresta é mais clara que a face. É o que recorta a peça no fundo escuro. */
  quina?: number;
};

/**
 * Põe a parte no lugar e pinta `luz` e `quina` nos vértices. O material multiplica essa pintura pela
 * cor da peça; por isso uma peça de vários tons sai num desenho só, e toda forma precisa passar aqui.
 */
export function acabar(forma: Forma, { centro, luz = 1, quina = 0.35 }: Acabamento = {}): Forma {
  const parte = forma.index ? forma.toNonIndexed() : forma;
  parte.deleteAttribute('uv');
  parte.clearGroups();
  if (centro) parte.translate(...centro);

  const normal = parte.getAttribute('normal');
  const pintura = new Float32Array(3 * normal.count);
  for (let i = 0; i < normal.count; i++) {
    // 0 na face plana, 1 no meio da aresta.
    const reta = Math.max(Math.abs(normal.getX(i)), Math.abs(normal.getY(i)), Math.abs(normal.getZ(i)));
    const aresta = Math.min(1, (1 - reta) / (1 - Math.SQRT1_2));
    pintura.fill(luz * (1 + quina * aresta), 3 * i, 3 * i + 3);
  }
  parte.setAttribute('color', new THREE.BufferAttribute(pintura, 3));
  return parte;
}

/** Várias partes num desenho só. */
export function juntar(...partes: Forma[]): Forma {
  return partes.length === 1 ? partes[0] : mergeGeometries(partes);
}

/** Caixa de arestas arredondadas. Com 2 `divisoes` a curva fica lisa mesmo no plano mais fechado. */
export function caixa(tamanho: Vec3, acabamento: Acabamento = {}, divisoes = 1): Forma {
  const raio = Math.min(acabamento.raio ?? 0.02, 0.45 * Math.min(...tamanho));
  const forma =
    raio > 0 ? new RoundedBoxGeometry(...tamanho, divisoes, raio) : new THREE.BoxGeometry(...tamanho);
  return acabar(forma, acabamento);
}

/** Disco deitado, com a aresta de cima chanfrada. */
export function disco(raio: number, altura: number, { centro = [0, 0, 0], luz = 1, ...resto }: Acabamento = {}): Forma {
  const chanfro = Math.min(resto.raio ?? 0.03, altura / 2, raio / 3);
  const [x, y, z] = centro;
  const lados = 28;
  const corpo = new THREE.CylinderGeometry(raio, raio, altura - chanfro, lados);
  const topo = new THREE.CylinderGeometry(raio - chanfro, raio, chanfro, lados);
  // A lateral é curva: clarear pela direção da face mancharia o disco. Aqui só o chanfro clareia.
  return juntar(
    acabar(corpo, { centro: [x, y - chanfro / 2, z], luz, quina: 0 }),
    acabar(topo, { centro: [x, y + (altura - chanfro) / 2, z], luz: luz * (1 + 0.5 * (resto.quina ?? 0.35)), quina: 0 }),
  );
}

/**
 * Um contorno com espessura e aresta chanfrada. O `eixo` é o da espessura, e o contorno é desenhado
 * nos outros dois: [x, y] para 'z', [z, y] para 'x' e [x, z], visto de cima, para 'y'.
 */
export function extrudar(contorno: THREE.Shape, espessura: number, eixo: 'x' | 'y' | 'z', acabamento: Acabamento = {}): Forma {
  const chanfro = Math.min(acabamento.raio ?? 0.02, espessura / 3);
  const forma = new THREE.ExtrudeGeometry(contorno, {
    depth: espessura - 2 * chanfro,
    bevelEnabled: chanfro > 0,
    bevelThickness: chanfro,
    bevelSize: chanfro,
    bevelOffset: -chanfro,
    bevelSegments: 1,
  });
  forma.translate(0, 0, chanfro - espessura / 2);
  if (eixo === 'x') forma.rotateY(-Math.PI / 2);
  if (eixo === 'y') forma.rotateX(Math.PI / 2);
  return acabar(forma, acabamento);
}

// ---------------------------------------------------------------------------
// Contornos
// ---------------------------------------------------------------------------

export type Ponto = [number, number];

const vetor = ([x, y]: Ponto) => new THREE.Vector2(x, y);

/** Os pontos do lado de fora e, se houver, os de cada furo. */
export function contorno(fora: Ponto[], ...furos: Ponto[][]): THREE.Shape {
  const forma = new THREE.Shape(fora.map(vetor));
  forma.holes.push(...furos.map((furo) => new THREE.Path(furo.map(vetor))));
  return forma;
}

/** Troca cada canto por uma curva. Num caminho aberto, as pontas ficam como estão. */
export function arredondar(caminho: Ponto[], raio: number, fechado: boolean, passos = 3): Ponto[] {
  const n = caminho.length;
  const curvo = caminho.flatMap((canto, i): Ponto[] => {
    if (raio <= 0 || (!fechado && (i === 0 || i === n - 1))) return [canto];
    const [x, y] = canto;
    const rumoA = ([vx, vy]: Ponto): Ponto => {
      const t = Math.min(0.5, raio / Math.hypot(vx - x, vy - y));
      return [x + (vx - x) * t, y + (vy - y) * t];
    };
    const a = rumoA(caminho[(i - 1 + n) % n]);
    const b = rumoA(caminho[(i + 1) % n]);
    return Array.from({ length: passos + 1 }, (_, k): Ponto => {
      const t = k / passos;
      const [pa, pc, pb] = [(1 - t) ** 2, 2 * t * (1 - t), t ** 2];
      return [pa * a[0] + pc * x + pb * b[0], pa * a[1] + pc * y + pb * b[1]];
    });
  });
  // Dois cantos próximos podem terminar no mesmo ponto.
  return curvo.filter(([x, y], i) => {
    if (i === 0 && !fechado) return true;
    const [ax, ay] = curvo[(i - 1 + curvo.length) % curvo.length];
    return Math.hypot(x - ax, y - ay) > 1e-6;
  });
}

export function retangulo(largura: number, altura: number, raio = 0): Ponto[] {
  const [a, b] = [largura / 2, altura / 2];
  return arredondar([[-a, -b], [a, -b], [a, b], [-a, b]], raio, true);
}

/** Faixa que segue um caminho. `de` e `ate` são as distâncias até ele, para a esquerda de quem anda. */
export function faixa(caminho: Ponto[], de: number, ate: number, fechado: boolean): THREE.Shape {
  const n = caminho.length;
  const rumo = ([ax, ay]: Ponto, [bx, by]: Ponto): Ponto => {
    const distancia = Math.hypot(bx - ax, by - ay);
    return [(bx - ax) / distancia, (by - ay) / distancia];
  };
  const rumos = caminho.map((ponto, i) =>
    fechado || i < n - 1 ? rumo(ponto, caminho[(i + 1) % n]) : rumo(caminho[i - 1], ponto),
  );
  const aoLado = (distancia: number) =>
    caminho.map(([x, y], i): Ponto => {
      const [ax, ay] = rumos[fechado ? (i - 1 + n) % n : Math.max(0, i - 1)];
      const [bx, by] = rumos[i];
      // No canto, a faixa segue a bissetriz, para a largura não mudar.
      const [mx, my] = [-ay - by, ax + bx];
      const k = distancia / (my * ax - mx * ay);
      return [x + mx * k, y + my * k];
    });
  const [a, b] = [aoLado(de), aoLado(ate)];
  if (!fechado) return contorno([...a, ...b.reverse()]);
  const area = (pontos: Ponto[]) => Math.abs(THREE.ShapeUtils.area(pontos.map(vetor)));
  return area(a) > area(b) ? contorno(a, b) : contorno(b, a);
}

// ---------------------------------------------------------------------------
// Texto em textura
// ---------------------------------------------------------------------------

/** Tamanho da letra na textura, em px: o dobro do que aparece no plano mais fechado. */
const LETRA = 256;
/** Altura da imagem, em letras. Cabem o acento da maiúscula e a perna do "ç". */
export const LINHA = 1.25;

export type TextoPronto = {
  /** Branco sobre preto, para usar como `alphaMap`: a cor é a do material. */
  mascara: THREE.Texture;
  /** Largura da imagem, em letras. */
  largura: number;
};

const textos = new Map<string, TextoPronto>();

export function textoEmTextura(texto: string): TextoPronto {
  const pronto = textos.get(texto);
  if (pronto) return pronto;
  // Sem navegador, no `npm run verificar`, não há onde desenhar.
  if (typeof document === 'undefined') return { mascara: new THREE.Texture(), largura: 0.62 * texto.length };

  const tela = document.createElement('canvas');
  const contexto = tela.getContext('2d') as CanvasRenderingContext2D;
  const fonte = `800 ${LETRA}px '${tema.fontes.texto}'`;
  contexto.font = fonte;
  tela.width = Math.ceil(contexto.measureText(texto).width + 0.1 * LETRA);
  tela.height = Math.ceil(LINHA * LETRA);
  contexto.fillStyle = '#000';
  contexto.fillRect(0, 0, tela.width, tela.height);
  // Mudar o tamanho da tela apaga a fonte escolhida.
  contexto.font = fonte;
  contexto.fillStyle = '#fff';
  contexto.textAlign = 'center';
  // Na Archivo, o número tem 0,686 da altura da letra: assim ele fica no meio da imagem.
  contexto.fillText(texto, tela.width / 2, tela.height / 2 + 0.343 * LETRA);

  const mascara = new THREE.CanvasTexture(tela);
  mascara.anisotropy = 8;
  const feito = { mascara, largura: tela.width / LETRA };
  textos.set(texto, feito);
  return feito;
}

// ---------------------------------------------------------------------------
// Efeitos pintados: não dependem da luz e não gastam textura
// ---------------------------------------------------------------------------

/** Mancha de borda macia, deitada no chão. O plano vai de -1 a 1 em x e z. */
export const SOMBRA = {
  transparent: true,
  depthWrite: false,
  vertexShader: `
    uniform vec2 metade;
    uniform float borda;
    varying vec2 ponto;
    void main() {
      ponto = position.xz * (metade + borda);
      gl_Position = projectionMatrix * modelViewMatrix * vec4(ponto.x, 0.0, ponto.y, 1.0);
    }`,
  fragmentShader: `
    uniform vec2 metade;
    uniform float borda;
    uniform float forca;
    uniform vec3 cor;
    varying vec2 ponto;
    void main() {
      vec2 dentro = smoothstep(-borda, borda, metade - abs(ponto));
      gl_FragColor = vec4(cor, forca * dentro.x * dentro.y);
      #include <colorspace_fragment>
    }`,
};

/**
 * Luz redonda, sempre de frente para a câmera e `recuo` atrás do centro da peça. Onde cortaria o
 * `chao`, contado a partir do mesmo centro, ela dobra e passa por cima dele. O plano vai de -1 a 1
 * em x e y e precisa de várias linhas, para dobrar.
 */
export const BRILHO = {
  transparent: true,
  depthWrite: false,
  blending: THREE.AdditiveBlending,
  vertexShader: `
    uniform float raio;
    uniform float recuo;
    uniform float chao;
    varying vec2 ponto;
    void main() {
      ponto = position.xy;
      vec4 centro = modelViewMatrix * vec4(0.0, 0.0, 0.0, 1.0);
      // Quanto se sobe no mundo ao subir na tela e ao vir para perto da câmera.
      float porCima = viewMatrix[1][1];
      float porPerto = max(viewMatrix[1][2], 0.05);
      float perto = max(-recuo, (chao - porCima * ponto.y * raio) / porPerto);
      gl_Position = projectionMatrix * (centro + vec4(ponto * raio, perto, 0.0));
    }`,
  fragmentShader: `
    uniform vec3 cor;
    uniform float forca;
    varying vec2 ponto;
    void main() {
      float resta = max(0.0, 1.0 - length(ponto));
      gl_FragColor = vec4(cor, forca * resta * resta);
      #include <colorspace_fragment>
    }`,
};

/** Um ponto por unidade, que some ao chegar em `raio`. A transparência vai em cada vértice. */
export function pontosDoPiso(raio: number): Forma {
  const posicoes: number[] = [];
  const cores: number[] = [];
  const LADOS = 10;
  const PONTO = 0.035;
  for (let i = -Math.ceil(raio); i <= raio; i++) {
    for (let j = -Math.ceil(raio); j <= raio; j++) {
      const opacidade = 0.75 * (1 - Math.hypot(i, j) / raio);
      if (opacidade <= 0) continue;
      for (let k = 0; k < LADOS; k++) {
        const [a, b] = [k, k + 1].map((lado) => (2 * Math.PI * lado) / LADOS);
        posicoes.push(i, 0, j);
        posicoes.push(i + PONTO * Math.cos(b), 0, j + PONTO * Math.sin(b));
        posicoes.push(i + PONTO * Math.cos(a), 0, j + PONTO * Math.sin(a));
        for (let vertice = 0; vertice < 3; vertice++) cores.push(1, 1, 1, opacidade);
      }
    }
  }
  const forma = new THREE.BufferGeometry();
  forma.setAttribute('position', new THREE.Float32BufferAttribute(posicoes, 3));
  forma.setAttribute('color', new THREE.Float32BufferAttribute(cores, 4));
  return forma;
}
