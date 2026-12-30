import type * as React from 'react';
import { useLayoutEffect, useRef } from 'react';
import { random } from 'remotion';
import * as THREE from 'three';
import { TELA } from '../medidas';
import { tema } from '../temas';

/** Quanto cada ponto varia, em níveis de 0 a 255. Sem isso, o degradê escuro forma faixas no vídeo. */
const RUIDO = 1.5;
const LADO_DO_RUIDO = 256;
const PASSOS = 1024;

/** O quadro escuro com um clarão atrás do palco. É pintado uma vez só, porque nunca muda. */
export const Fundo: React.FC = () => {
  const tela = useRef<HTMLCanvasElement>(null);
  useLayoutEffect(() => {
    const contexto = tela.current?.getContext('2d');
    if (contexto) pintar(contexto);
  }, []);
  return (
    <canvas ref={tela} width={TELA.largura} height={TELA.altura} style={{ position: 'absolute', left: 0, top: 0 }} />
  );
};

function pintar(contexto: CanvasRenderingContext2D): void {
  const { largura, altura } = TELA;
  const { x: centroX, y: centroY, raioX, raioY } = tema.clarao;
  const claro = new THREE.Color(tema.cores.luz);

  // A cor de cada distância do centro, sem arredondar. A mistura é na mesma luz linear do 3D.
  const tons = Array.from({ length: PASSOS + 1 }, (_, i) => {
    const cor = new THREE.Color(tema.cores.fundo).lerp(claro, (1 - i / PASSOS) ** 1.4).convertLinearToSRGB();
    return [cor.r * 255, cor.g * 255, cor.b * 255];
  });
  const ruido = Array.from({ length: LADO_DO_RUIDO ** 2 }, (_, i) => RUIDO * (2 * random(i) - 1));

  const imagem = contexto.createImageData(largura, altura);
  for (let y = 0, p = 0; y < altura; y++) {
    for (let x = 0; x < largura; x++, p += 4) {
      const distancia = Math.min(1, Math.hypot((x - centroX) / raioX, (y - centroY) / raioY));
      const tom = tons[Math.round(distancia * PASSOS)];
      const varia = ruido[(y % LADO_DO_RUIDO) * LADO_DO_RUIDO + (x % LADO_DO_RUIDO)];
      imagem.data[p] = tom[0] + varia;
      imagem.data[p + 1] = tom[1] + varia;
      imagem.data[p + 2] = tom[2] + varia;
      imagem.data[p + 3] = 255;
    }
  }
  contexto.putImageData(imagem, 0, 0);
}
