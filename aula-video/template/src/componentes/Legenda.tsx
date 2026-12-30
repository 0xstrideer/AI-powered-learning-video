import type * as React from 'react';
import { useCurrentFrame } from 'remotion';
import { avisar } from '../avisos';
import { montagem } from '../cenas';
import { LEGENDA, tamanhoQueCabe, TELA, topoDaLinha } from '../medidas';
import { corDoTom, tema } from '../temas';
import { aula, progresso, seg, telaEm } from '../tempo';

const FOLGA = 12;

/** As telas já vêm prontas do tempo.ts. Aqui só se desenha a que está no ar. */
export const Legenda: React.FC = () => {
  const quadro = useCurrentFrame();
  const tela = telaEm(quadro);
  if (!tela) return null;

  const tom = montagem.cenas[aula.partes[tela.parte].id]?.tons?.[tela.frase];
  const tamanho = tamanhoQueCabe(tela.texto, 800, 72, LEGENDA.largura - (tela.abre === null ? 0 : 2 * FOLGA));
  if (tamanho < 60) {
    avisar(`A legenda "${tela.texto}" só cabe com letra de ${Math.floor(tamanho)} px, e o mínimo é 60. Encurte a frase no roteiro.`);
  }
  const altura = Math.round(1.3 * tamanho);
  // A troca é seca: a tela nova já aparece no primeiro quadro, um pouco abaixo do lugar.
  const entra = tela.inicio === 0 ? 1 : progresso(quadro + 1, tela.inicio, tela.inicio + seg(4 / 30));
  const abre = tela.abre === null ? 0 : progresso(quadro + 1, tela.abre, tela.abre + seg(6 / 30));

  return (
    <div
      style={{
        position: 'absolute',
        left: 0,
        width: TELA.largura,
        top: topoDaLinha(LEGENDA.base, tamanho, altura),
        textAlign: 'center',
        whiteSpace: 'pre',
        fontWeight: 800,
        fontSize: tamanho,
        lineHeight: `${altura}px`,
        color: tema.cores.texto,
        opacity: entra,
        transform: entra < 1 ? `translateY(${14 * (1 - entra)}px)` : undefined,
      }}
    >
      {tela.pedacos.map((pedaco, i) => (
        <span key={i}>
          {i > 0 ? ' ' : ''}
          {pedaco.destaque ? (
            <Etiqueta texto={pedaco.texto} cor={corDoTom(tom)} abre={abre} tamanho={tamanho} altura={altura} />
          ) : (
            pedaco.texto
          )}
        </span>
      ))}
    </div>
  );
};

type PropsDaEtiqueta = { texto: string; cor: string; abre: number; tamanho: number; altura: number };

/** O lugar da etiqueta fica reservado desde o começo, para a linha não andar quando ela abre. */
const Etiqueta: React.FC<PropsDaEtiqueta> = ({ texto, cor, abre, tamanho, altura }) => {
  // Vai de 62 px acima a 19 px abaixo da linha de base, com a letra em 72.
  const linhaDeBase = -topoDaLinha(0, tamanho, altura);
  const emCima = linhaDeBase - 0.86 * tamanho;
  const embaixo = altura - linhaDeBase - 0.27 * tamanho;
  return (
    <span style={{ position: 'relative', display: 'inline-block', padding: `0 ${FOLGA}px` }}>
      {texto}
      {abre > 0 ? (
        <span
          style={{
            position: 'absolute',
            inset: 0,
            padding: `0 ${FOLGA}px`,
            backgroundColor: cor,
            color: tema.cores.fundo,
            clipPath: `inset(${emCima}px ${100 * (1 - abre)}% ${embaixo}px 0 round 14px)`,
          }}
        >
          {texto}
        </span>
      ) : null}
    </span>
  );
};
