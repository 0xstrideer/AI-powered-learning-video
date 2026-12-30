import type * as React from 'react';
import { AbsoluteFill, getRemotionEnvironment, Html5Audio, staticFile, useCurrentFrame } from 'remotion';
import { Cabecalho } from './componentes/Cabecalho';
import { Fundo } from './componentes/Fundo';
import { Legenda } from './componentes/Legenda';
import { Rotulo } from './componentes/Rotulo';
import { cartoesDaAula, rotulosDaAula, SAIDA } from './layout';
import { CARTAO } from './medidas';
import { tema } from './temas';
import { narrado, progresso, seg } from './tempo';
import { Palco } from './tres-d/Palco';

export const Aula: React.FC = () => (
  <AbsoluteFill
    style={{
      backgroundColor: tema.cores.fundo,
      fontFamily: `'${tema.fontes.texto}', sans-serif`,
      textRendering: 'geometricPrecision',
    }}
  >
    <Fundo />
    <Palco />
    {rotulosDaAula().map((rotulo) => (
      <Rotulo key={rotulo.chave} rotulo={rotulo} />
    ))}
    <Cartoes />
    <Cabecalho />
    <Legenda />
    {/* No vídeo, o som entra depois, na montagem do MP4. Aqui é só para ouvir no Studio. */}
    {narrado.audio && !getRemotionEnvironment().isRendering ? <Html5Audio src={staticFile(narrado.audio)} /> : null}
  </AbsoluteFill>
);

/** Quando cada cartão entra e sai já foi decidido no layout.ts, junto com o espaço do 3D. */
const Cartoes: React.FC = () => {
  const quadro = useCurrentFrame();
  return cartoesDaAula().map(({ chave, Conteudo, entra, sai }) => {
    if (quadro < (entra ?? 0) || (sai !== null && quadro >= sai + SAIDA)) return null;
    const chega = entra === null ? 1 : progresso(quadro, entra, entra + seg(10 / 30));
    const some = sai === null ? 0 : progresso(quadro, sai, sai + SAIDA);
    return (
      <div
        key={chave}
        style={{
          position: 'absolute',
          left: CARTAO.x,
          top: CARTAO.y,
          width: CARTAO.largura,
          height: CARTAO.altura,
          opacity: chega * (1 - some),
          transform: chega < 1 ? `translateY(${24 * (1 - chega)}px)` : undefined,
        }}
      >
        <Conteudo />
      </div>
    );
  });
};
