import { createRoot, extend, flushSync } from '@react-three/fiber';
import type * as React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { Internals } from 'remotion';
import * as THREE from 'three';
import desempenho from '../desempenho.json';
import { PALCO, type Ponto, TELA } from '../src/medidas';
import { aula } from '../src/tempo';
import { Maquete } from '../src/tres-d/Palco';

// Monta os quadros em Node, com o mesmo código do vídeo e sem desenhar nada.

extend(THREE as unknown as Parameters<typeof extend>[0]);

/** Recados do React e do three sobre montar fora do navegador. Quem faz a aula não tem o que resolver neles. */
const INTERNOS = /multiple renderers concurrently|THREE\.Clock/;
for (const canal of ['warn', 'error'] as const) {
  const mostrar = console[canal];
  console[canal] = (...partes: unknown[]) => {
    if (!INTERNOS.test(String(partes[0]))) mostrar(...partes);
  };
}

const video = {
  id: 'Aula',
  component: () => null,
  width: TELA.largura,
  height: TELA.altura,
  fps: aula.fps,
  durationInFrames: aula.total,
  defaultProps: {},
  props: {},
  calculateMetadata: null,
  schema: null,
  folderName: null,
  parentFolderName: null,
  nonce: 0,
};
const composicao = {
  compositions: [video],
  folders: [],
  currentCompositionMetadata: null,
  currentAssetMetadata: null,
  canvasContent: { type: 'composition', compositionId: video.id },
};

/** O que o Remotion põe em volta da composição, para o useCurrentFrame() responder este quadro. */
const NoQuadro: React.FC<{ quadro: number; children: React.ReactNode }> = ({ quadro, children }) => (
  <Internals.CompositionManager.Provider value={composicao as never}>
    <Internals.VideoProvider>
      <Internals.TimelineContext.Provider
        value={{
          frame: { [video.id]: quadro },
          isPlaying: () => false,
          isInsideFreeze: false,
          audioAndVideoTags: { current: [] },
        }}
      >
        <Internals.CanUseRemotionHooksProvider>{children}</Internals.CanUseRemotionHooksProvider>
      </Internals.TimelineContext.Provider>
    </Internals.VideoProvider>
  </Internals.CompositionManager.Provider>
);

export function montarHtml(quadro: number, conteudo: React.ReactNode): string {
  return renderToStaticMarkup(<NoQuadro quadro={quadro}>{conteudo}</NoQuadro>);
}

// ---------------------------------------------------------------------------
// 3D
// ---------------------------------------------------------------------------

type Malha = THREE.Mesh | THREE.InstancedMesh;

export type MaqueteMontada = {
  /** Muda de quadro sem montar de novo, como o render faz ao passar de um para outro. */
  irPara(quadro: number): void;
  /** O que o three desenharia, contando de novo quem faz sombra, como o medidor do Palco. Não desconta o
   *  que fica fora da tela. */
  custo(): { desenhos: number; triangulos: number };
  /** O primeiro ponto sólido atrás deste pixel. */
  tocar(pixel: Ponto): THREE.Vector3 | null;
  /** Posição, cor e visibilidade de cada peça, para comparar dois quadros. */
  retrato(): { nome: string; valores: number[] }[];
  desmontar(): void;
};

/** As texturas com texto são desenhadas num canvas, que não existe em Node. Este aceita tudo e não faz nada. */
function telaFalsa() {
  const pincel = new Proxy({} as Record<string, unknown>, {
    get: (guardado, nome: string) => {
      if (nome in guardado) return guardado[nome];
      if (nome === 'measureText') {
        const letra = Number(/([\d.]+)px/.exec(String(guardado.font))?.[1] ?? 10);
        return (texto: string) => ({
          width: 0.62 * letra * texto.length,
          actualBoundingBoxAscent: 0.7 * letra,
          actualBoundingBoxDescent: 0.2 * letra,
        });
      }
      if (nome === 'getImageData' || nome === 'createImageData') {
        return (...medidas: number[]) => {
          const [width, height] = medidas.slice(-2);
          return { width, height, data: new Uint8ClampedArray(4 * width * height) };
        };
      }
      return () => ({ addColorStop: () => undefined });
    },
    set: (guardado, nome: string, valor) => {
      guardado[nome] = valor;
      return true;
    },
  });
  return { width: 300, height: 150, style: {}, getContext: () => pincel, addEventListener() {}, removeEventListener() {} };
}

let erroDaCena: unknown = null;
const global = globalThis as Record<string, unknown>;
global.reportError = (erro: unknown) => {
  erroDaCena ??= erro;
};
global.document ??= { createElement: telaFalsa, createElementNS: telaFalsa, fonts: { check: () => true, load: async () => [] } };

function semErro(fazer: () => void): void {
  erroDaCena = null;
  fazer();
  if (erroDaCena) throw erroDaCena;
}

export function montarMaquete(quadro: number): MaqueteMontada {
  const tela = telaFalsa() as unknown as HTMLCanvasElement;
  const camera = new THREE.OrthographicCamera();
  const desenhista = {
    domElement: tela,
    render() {},
    setPixelRatio() {},
    setSize() {},
    dispose() {},
    shadowMap: {},
    xr: { addEventListener() {}, removeEventListener() {} },
    info: { render: {} },
  };
  const raiz = createRoot(tela);
  raiz.configure({
    gl: desenhista as never,
    camera,
    frameloop: 'never',
    dpr: 1,
    size: { width: PALCO.largura, height: PALCO.altura, top: 0, left: 0 },
  });

  let cena = new THREE.Scene();
  let malhas: Malha[] = [];
  const mostrar = (em: number) => {
    semErro(() => {
      const estado = flushSync(() => raiz.render(<NoQuadro quadro={em}><Maquete camera={camera} /></NoQuadro>)).getState();
      cena = estado.scene;
    });
    cena.updateMatrixWorld(true);
    malhas = [];
    cena.traverseVisible((peca) => {
      if ((peca as THREE.Mesh).isMesh) malhas.push(peca as Malha);
    });
  };
  mostrar(quadro);

  const raio = new THREE.Raycaster();
  return {
    irPara: mostrar,
    custo() {
      let desenhos = 0;
      let triangulos = 0;
      for (const malha of malhas) {
        const { index, attributes, groups } = malha.geometry;
        const vertices = index ? index.count : (attributes.position?.count ?? 0);
        const copias = 'isInstancedMesh' in malha ? malha.count : 1;
        if (!copias) continue;
        // Quem projeta sombra é desenhado duas vezes: na tela e no mapa de sombra.
        const vezes = desempenho.sombras && malha.castShadow ? 2 : 1;
        desenhos += vezes * (Array.isArray(malha.material) ? groups.length : 1);
        triangulos += vezes * (vertices / 3) * copias;
      }
      return { desenhos, triangulos: Math.round(triangulos) };
    },
    tocar({ x, y }) {
      const pixel = new THREE.Vector2(((x - PALCO.x) / PALCO.largura) * 2 - 1, 1 - ((y - PALCO.y) / PALCO.altura) * 2);
      raio.setFromCamera(pixel, camera);
      const solidas = malhas.filter(({ material }) => ![material].flat().some((m) => m.transparent));
      return raio.intersectObjects(solidas, false)[0]?.point ?? null;
    },
    retrato() {
      return malhas.map((malha) => {
        const valores = [...malha.matrixWorld.elements];
        for (const material of [malha.material].flat()) {
          const { color, opacity } = material as THREE.MeshLambertMaterial;
          valores.push(opacity, ...(color ? color.toArray() : []));
        }
        if ('isInstancedMesh' in malha) {
          valores.push(malha.count, ...malha.instanceMatrix.array.slice(0, 16 * malha.count));
          if (malha.instanceColor) valores.push(...malha.instanceColor.array.slice(0, 3 * malha.count));
        }
        return { nome: malha.name || malha.parent?.name || malha.geometry.type, valores };
      });
    },
    desmontar: () => raiz.unmount(),
  };
}
