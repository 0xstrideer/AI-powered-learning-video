import type * as React from 'react';
import { useCurrentFrame } from 'remotion';
import { CertoErrado } from '../componentes/CertoErrado';
import { aula, progresso, quandoDiz } from '../tempo';
import type { Cena } from '../tipos';
import { Brilho } from '../tres-d/pecas';
import { ACHOU, caixaDaFicha, ficha, FICHA, FichasQueSobram, PROCURADA, q, RECUA } from './objeto';

/** Sobra a 46. A câmera recua, as fichas que foram abertas acendem e o cartão compara as duas buscas. */
export const recapitulacao: Cena = {
  // Até ali, a câmera continua onde a parte anterior a deixou: em cima da 46.
  planos: () => [{ em: RECUA, dura: q(30) }],
  // O selo: um rótulo sem título.
  rotulos: (t) => [
    {
      de: quandoDiz(t, 'busca'),
      ate: t.fim,
      ancora: (quadro) => [caixaDaFicha(PROCURADA).centro[0], FICHA[1] + ficha(PROCURADA, quadro).sobe, 0],
      tom: 'acerto',
    },
  ],
  // Um termina no quadro em que o outro começa, então o palco não se mexe.
  cartoes: (t) => [
    { de: t.inicio, ate: quandoDiz(t, 'cortes'), Conteudo: FichasQueSobram },
    { de: quandoDiz(t, 'cortes'), ate: t.fim, Conteudo: Comparacao },
  ],
  tons: ['acerto', 'destaque'],
  Efeito: () => {
    const quadro = useCurrentFrame();
    const { centro, tamanho } = caixaDaFicha(PROCURADA, ficha(PROCURADA, quadro).sobe);
    return (
      <Brilho
        posicao={centro}
        tamanho={tamanho}
        forca={0.55 * progresso(quadro, ACHOU, ACHOU + q(10))}
        // A luz se espalha por cima das vizinhas, que descem e depois voltam a subir.
        chao={1.3 * ficha(PROCURADA - 1, quadro).cresce}
      />
    );
  },
};

const Comparacao: React.FC = () => (
  <CertoErrado
    errado={{ nome: 'Uma a uma', valor: '46 fichas' }}
    certo={{ nome: 'Pelo meio', valor: '6 cortes' }}
    certoEm={quandoDiz(aula.parte('recapitulacao'), 'cortes') + q(6)}
  />
);
