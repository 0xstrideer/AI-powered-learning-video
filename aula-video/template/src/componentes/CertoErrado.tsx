import type * as React from 'react';
import { useCurrentFrame } from 'remotion';
import { CARTAO, tamanhoQueCabe } from '../medidas';
import { tema } from '../temas';
import { progresso, seg } from '../tempo';
import { Icone } from './Icone';
import { Linha } from './Linha';

const VAO = 20;
const LARGURA = (CARTAO.largura - VAO) / 2;
const DENTRO = LARGURA - 2 * 32;

type Lado = { nome: string; valor: string };
type Props = {
  errado: Lado;
  certo: Lado;
  /** Quadro em que o certo aparece: a frase da solução. Sem ele, os dois entram juntos. */
  certoEm?: number;
};

/** O errado entra com o cartão, à esquerda, e fica. */
export const CertoErrado: React.FC<Props> = ({ errado, certo, certoEm = 0 }) => {
  const quadro = useCurrentFrame();
  const entra = certoEm <= 0 ? 1 : progresso(quadro, certoEm, certoEm + seg(10 / 30));
  return (
    <>
      <Metade tipo="erro" {...errado} />
      {entra > 0 ? <Metade tipo="acerto" {...certo} entra={entra} /> : null}
    </>
  );
};

const Metade: React.FC<Lado & { tipo: 'acerto' | 'erro'; entra?: number }> = ({ tipo, nome, valor, entra = 1 }) => {
  const { cores } = tema;
  const linhas = separar(valor);
  return (
    <div
      style={{
        position: 'absolute',
        left: tipo === 'erro' ? 0 : LARGURA + VAO,
        top: 0,
        width: LARGURA,
        height: CARTAO.altura,
        boxSizing: 'border-box',
        backgroundColor: tipo === 'erro' ? cores.fundoErro : cores.fundoAcerto,
        border: `3px solid ${cores[tipo]}`,
        borderRadius: 24,
        opacity: entra,
        transform: entra < 1 ? `translateY(${24 * (1 - entra)}px)` : undefined,
      }}
    >
      <div style={{ position: 'absolute', inset: -3 }}>
        <div style={{ position: 'absolute', left: 32, top: 38 }}>
          <Icone tipo={tipo} raio={38} />
        </div>
        <Linha texto={nome} base={91} esquerda={126} largura={LARGURA - 126 - 28} peso={700} tamanho={42} minimo={34} cor={cores.apoio} />
        {linhas.length === 1 ? (
          <Linha texto={valor} base={196} esquerda={32} largura={DENTRO} peso={800} tamanho={58} minimo={40} cor={cores.texto} />
        ) : (
          linhas.map((linha, i) => (
            <Linha key={i} texto={linha} base={174 + 48 * i} esquerda={32} largura={DENTRO} peso={800} tamanho={40} minimo={34} cor={cores.texto} />
          ))
        )}
      </div>
    </div>
  );
};

/** Uma linha até 44 px; menor que isso, duas linhas o mais parecidas que der. */
function separar(valor: string): string[] {
  const palavras = valor.trim().split(/\s+/);
  if (palavras.length < 2 || tamanhoQueCabe(valor, 800, 58, DENTRO) >= 44) return [valor];
  let melhor = [valor];
  let maiorTamanho = 0;
  for (let i = 1; i < palavras.length; i++) {
    const linhas = [palavras.slice(0, i).join(' '), palavras.slice(i).join(' ')];
    const tamanho = Math.min(...linhas.map((linha) => tamanhoQueCabe(linha, 800, 1000, DENTRO)));
    if (tamanho > maiorTamanho) {
      maiorTamanho = tamanho;
      melhor = linhas;
    }
  }
  return melhor;
}
