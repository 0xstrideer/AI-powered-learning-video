import type * as React from 'react';
import { avisar } from '../avisos';
import { type Peso, separarCodigo, tamanhoQueCabe, topoDaLinha } from '../medidas';
import { tema } from '../temas';

type Props = {
  texto: string;
  /** Altura da linha de base, a partir do topo de quem contém. */
  base: number;
  esquerda?: number;
  direita?: number;
  /** Se não couber nesta largura, a letra encolhe. */
  largura: number;
  peso: Peso;
  tamanho: number;
  /** Encolheu mais que isto: sai um aviso para encurtar o texto. */
  minimo?: number;
  cor: string;
  estilo?: React.CSSProperties;
};

/** Uma linha de texto. Trecho entre crases sai na fonte de código: "rode `npm start`". */
export const Linha: React.FC<Props> = (props) => {
  const { texto, base, esquerda, direita, largura, peso, tamanho, minimo = 30, cor, estilo } = props;
  const cabe = tamanhoQueCabe(texto, peso, tamanho, largura);
  if (cabe < minimo) {
    avisar(`O texto "${texto}" só cabe com letra de ${Math.floor(cabe)} px, e ali o mínimo é ${minimo}. Encurte.`);
  }
  const altura = Math.round(1.3 * tamanho);
  return (
    <div
      style={{
        position: 'absolute',
        left: esquerda,
        right: direita,
        top: topoDaLinha(base, cabe, altura),
        lineHeight: `${altura}px`,
        fontSize: cabe,
        fontWeight: peso,
        color: cor,
        whiteSpace: 'pre',
        ...estilo,
      }}
    >
      {separarCodigo(texto).map(({ texto: trecho, codigo }, i) => (
        <span key={i} style={codigo ? { fontFamily: tema.fontes.codigo, fontWeight: 600, lineHeight: 0 } : undefined}>
          {trecho}
        </span>
      ))}
    </div>
  );
};
