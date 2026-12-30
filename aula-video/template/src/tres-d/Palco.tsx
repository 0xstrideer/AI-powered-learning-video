import { addAfterEffect, useThree } from '@react-three/fiber';
import { ThreeCanvas } from '@remotion/three';
import type * as React from 'react';
import { useEffect, useLayoutEffect, useState } from 'react';
import { useCurrentFrame } from 'remotion';
import * as THREE from 'three';
import desempenho from '../../desempenho.json';
import { avisar } from '../avisos';
import { montagem } from '../cenas';
import { janelaEm } from '../layout';
import { PALCO } from '../medidas';
import { tema } from '../temas';
import { parteEm } from '../tempo';
import { aplicarCamera, caixasDoMapa, cameraEm, juntarCaixas } from './camera';

/** O 3D da aula: um canvas só, do primeiro ao último quadro, do tamanho do palco. */
export const Palco: React.FC = () => {
  const quadro = useCurrentFrame();
  const [camera] = useState(() => {
    const nova = new THREE.OrthographicCamera();
    aplicarCamera(nova, cameraEm(quadro));
    return nova;
  });

  // A prévia sai menor que 1080 e não precisa do capricho do vídeo final.
  const escala = window.devicePixelRatio;
  const dpr = escala < 1 ? escala : desempenho.dpr3d;

  const mascara = degrade(janelaEm(quadro).base + PALCO.degrade - PALCO.y);

  return (
    <div
      style={{
        position: 'absolute',
        left: PALCO.x,
        top: PALCO.y,
        width: PALCO.largura,
        height: PALCO.altura,
        maskImage: mascara,
        WebkitMaskImage: mascara,
      }}
    >
      <ThreeCanvas
        width={PALCO.largura}
        height={PALCO.altura}
        flat
        camera={camera}
        dpr={dpr}
        gl={{ antialias: desempenho.antialias, alpha: true }}
        shadows={desempenho.sombras ? 'percentage' : false}
      >
        <Maquete camera={camera} />
        <Medidor />
      </ThreeCanvas>
    </div>
  );
};

/** Tudo o que há no 3D. Fica separado do canvas para o verificar.ts poder montar sem navegador. */
export const Maquete: React.FC<{ camera: THREE.OrthographicCamera }> = ({ camera }) => {
  const parte = parteEm(useCurrentFrame());
  const Efeito = montagem.cenas[parte.id]?.Efeito;
  return (
    <>
      {/* Vem primeiro: quando as peças precisam da câmera, ela já está no quadro certo. */}
      <Camera camera={camera} />
      <Luzes />
      <montagem.Objeto />
      {Efeito ? <Efeito key={parte.id} t={parte} /> : null}
    </>
  );
};

/** Some nos 70 px de cima e nos 70 de baixo, sem começo nem fim marcados. */
function degrade(altura: number): string {
  const curva = [
    [0, 0],
    [0.25, 0.156],
    [0.5, 0.5],
    [0.75, 0.844],
    [1, 1],
  ];
  const cor = (opacidade: number, y: number) => `rgba(0, 0, 0, ${opacidade}) ${y}px`;
  const paradas = [
    ...curva.map(([t, opacidade]) => cor(opacidade, t * PALCO.degrade)),
    ...[...curva].reverse().map(([t, opacidade]) => cor(opacidade, altura - t * PALCO.degrade)),
  ];
  return `linear-gradient(to bottom, ${paradas.join(', ')})`;
}

const Camera: React.FC<{ camera: THREE.OrthographicCamera }> = ({ camera }) => {
  const quadro = useCurrentFrame();
  // O ThreeCanvas desenha num useEffect: aqui tem de ser antes, senão a câmera sai um quadro atrasada.
  useLayoutEffect(() => aplicarCamera(camera, cameraEm(quadro)), [camera, quadro]);
  return null;
};

// ---------------------------------------------------------------------------
// Luz
// ---------------------------------------------------------------------------

/** Espaço além do mapa que ainda projeta sombra: as peças chegam caindo e balançam para os lados. */
const ACIMA = 2.6;
const AO_REDOR = 0.8;
/** Largura da borda macia da sombra, em unidades. */
const MACIEZ = 0.035;

const Luzes: React.FC = () => {
  const [sol] = useState(criarSol);
  return (
    <>
      <ambientLight intensity={tema.luz.ambiente} />
      <primitive object={sol} />
      <primitive object={sol.target} />
    </>
  );
};

/** Luz parada, com a câmera da sombra do tamanho exato da maquete. */
function criarSol(): THREE.DirectionalLight {
  const { direta, direcao, sombra } = tema.luz;
  const { centro, tamanho } = juntarCaixas(caixasDoMapa());
  const meio = new THREE.Vector3(centro[0], centro[1] + ACIMA / 2, centro[2]);
  const metade = new THREE.Vector3(tamanho[0] / 2 + AO_REDOR, (tamanho[1] + ACIMA) / 2, tamanho[2] / 2 + AO_REDOR);
  const raio = metade.length();

  // Os lados da câmera da sombra, como o three os calcula: ela olha do sol para o meio, com y para cima.
  const frente = new THREE.Vector3(...direcao).normalize();
  const direita = new THREE.Vector3(0, 1, 0).cross(frente).normalize();
  const cima = frente.clone().cross(direita);
  const alcance = (eixo: THREE.Vector3) =>
    Math.abs(eixo.x) * metade.x + Math.abs(eixo.y) * metade.y + Math.abs(eixo.z) * metade.z;
  // Quadrado, porque o three borra igual nos dois sentidos do mapa, não da cena.
  const lado = Math.max(alcance(direita), alcance(cima));
  const ponto = (2 * lado) / desempenho.mapaDeSombra;

  const sol = new THREE.DirectionalLight('#ffffff', direta);
  sol.position.copy(meio).addScaledVector(frente, 3 * raio);
  sol.target.position.copy(meio);
  sol.castShadow = desempenho.sombras;

  const { shadow } = sol;
  shadow.mapSize.set(desempenho.mapaDeSombra, desempenho.mapaDeSombra);
  shadow.camera.left = shadow.camera.bottom = -lado;
  shadow.camera.right = shadow.camera.top = lado;
  shadow.camera.near = raio;
  shadow.camera.far = 6 * raio;
  shadow.camera.updateProjectionMatrix();
  shadow.intensity = sombra;
  shadow.radius = Math.min(Math.max(MACIEZ / ponto, 1), 8);
  // Os dois afastam a sombra da própria peça, para não riscar as faces: um pela luz, outro pela face.
  shadow.bias = -0.01 / (5 * raio);
  // O da face cobre a borda macia inteira.
  shadow.normalBias = (shadow.radius + 1) * ponto;
  return sol;
}

// ---------------------------------------------------------------------------
// Limites de desempenho
// ---------------------------------------------------------------------------

/** Conta o que o three desenhou em cada quadro, com o mapa de sombra, e avisa quando a cena fica cara para o render. */
const Medidor: React.FC = () => {
  const gl = useThree((estado) => estado.gl);
  const quadro = useCurrentFrame();
  useEffect(
    () =>
      addAfterEffect(() => {
        const { calls, triangles } = gl.info.render;
        const { maxDesenhos, maxTriangulos } = desempenho;
        if (calls <= maxDesenhos && triangles <= maxTriangulos) return;
        const { id } = parteEm(quadro);
        if (jaPassou.has(id)) return;
        jaPassou.add(id);
        avisar(
          `A parte "${id}" está pesada: no quadro ${quadro} são ${calls} desenhos (limite ${maxDesenhos}) e ` +
            `${triangles} triângulos (limite ${maxTriangulos}). Junte peças iguais numa Grade ou esconda o que não aparece.`,
        );
      }),
    [gl, quadro],
  );
  return null;
};

/** Um aviso por parte basta. */
const jaPassou = new Set<string>();
