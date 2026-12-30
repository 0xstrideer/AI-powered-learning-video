import type * as React from 'react';
import { tema } from '../temas';

type Props = { tipo: 'acerto' | 'erro'; raio: number; /** Contorno escuro, para o ícone que fica em cima da peça. */ anel?: number };

/** Certo e errado. O formato também muda, para quem não distingue as cores. */
export const Icone: React.FC<Props> = ({ tipo, raio, anel = 0 }) => {
  const { cores } = tema;
  const lado = 2 * (raio + anel);
  const traco = { fill: 'none', strokeWidth: 0.24 * raio, strokeLinecap: 'round', strokeLinejoin: 'round' } as const;
  const quadrado = (metade: number, canto: number, cor: string, opacidade = 1) => (
    <rect x={-metade} y={-metade} width={2 * metade} height={2 * metade} rx={canto} fill={cor} fillOpacity={opacidade} />
  );
  const caminho = (pontos: number[][]) => pontos.map((p) => p.map((v) => v * raio).join(',')).join(' ');

  return (
    <svg width={lado} height={lado} viewBox={`${-lado / 2} ${-lado / 2} ${lado} ${lado}`} style={{ display: 'block' }}>
      {tipo === 'acerto' ? (
        <>
          {anel ? <circle r={raio + anel} fill={cores.fundo} fillOpacity={0.9} /> : null}
          <circle r={raio} fill={cores.acerto} />
          <polyline {...traco} stroke={cores.fundo} points={caminho([[-0.42, 0.04], [-0.12, 0.34], [0.44, -0.3]])} />
        </>
      ) : (
        <>
          {anel ? quadrado(0.92 * raio + anel, 0.34 * raio + anel, cores.fundo, 0.9) : null}
          {quadrado(0.92 * raio, 0.34 * raio, cores.erro)}
          <polyline {...traco} stroke={cores.texto} points={caminho([[-0.36, -0.36], [0.36, 0.36]])} />
          <polyline {...traco} stroke={cores.texto} points={caminho([[-0.36, 0.36], [0.36, -0.36]])} />
        </>
      )}
    </svg>
  );
};
