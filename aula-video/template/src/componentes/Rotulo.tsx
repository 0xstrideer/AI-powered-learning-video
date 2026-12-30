import type * as React from 'react';
import { useCurrentFrame } from 'remotion';
import { type PosicaoDoRotulo, posicaoDoRotulo, ROTULO, type RotuloPronto, SAIDA, SELO } from '../layout';
import { TELA } from '../medidas';
import { corDoTom, tema } from '../temas';
import { aula, progresso, seg } from '../tempo';
import { Icone } from './Icone';
import { Linha } from './Linha';

/** Caixa com linha de chamada presa à peça ou, sem título, só o selo de certo ou errado. */
export const Rotulo: React.FC<{ rotulo: RotuloPronto }> = ({ rotulo }) => {
  const quadro = useCurrentFrame();
  const { de, ate, selo } = rotulo;
  if (quadro < de || quadro >= ate) return null;

  // No quadro 0 já está pronto, e no último continua: os dois podem virar capa.
  const passou = de <= 0 ? seg(1) : quadro - de + 1;
  const opacidade = ate >= aula.total ? 1 : 1 - progresso(quadro, ate - SAIDA, ate);
  const posicao = posicaoDoRotulo(rotulo, quadro);

  return (
    <div style={{ position: 'absolute', inset: 0, opacity: opacidade }}>
      {selo ? (
        <Selo rotulo={rotulo} posicao={posicao} passou={passou} />
      ) : (
        <Chamada rotulo={rotulo} posicao={posicao} passou={passou} />
      )}
    </div>
  );
};

type Partes = { rotulo: RotuloPronto; posicao: PosicaoDoRotulo; passou: number };

const Selo: React.FC<Partes> = ({ rotulo, posicao, passou }) => {
  const surge = progresso(passou, 0, seg(8 / 30));
  const { x, y } = posicao.caixa;
  return (
    <div
      style={{
        position: 'absolute',
        left: 0,
        top: 0,
        opacity: surge,
        transform: `translate(${x}px, ${y}px) scale(${0.6 + 0.4 * surge})`,
        transformOrigin: `${SELO.raio + SELO.anel}px ${SELO.raio + SELO.anel}px`,
      }}
    >
      <Icone tipo={rotulo.dados.tom === 'erro' ? 'erro' : 'acerto'} raio={SELO.raio} anel={SELO.anel} />
    </div>
  );
};

/** Entra na ordem: anel, linha, caixa. */
const Chamada: React.FC<Partes> = ({ rotulo, posicao, passou }) => {
  const { cores } = tema;
  const { dados, lado, largura, altura } = rotulo;
  const { ancora, cotovelo, chegada, caixa } = posicao;
  const cor = corDoTom(dados.tom);
  const sentido = lado === 'direita' ? 1 : -1;

  const anel = progresso(passou, 0, seg(4 / 30));
  const linha = progresso(passou, seg(2 / 30), seg(7 / 30));
  const abre = progresso(passou, seg(5 / 30), seg(10 / 30));
  const texto = largura - ROTULO.margem.esquerda - ROTULO.margem.direita;
  // A ponta entra um pouco na caixa, que é desenhada por cima e em pixel inteiro, para o texto não borrar.
  const pontos = [ancora, cotovelo, { x: chegada.x + 2 * sentido, y: chegada.y }];

  return (
    <>
      <svg width={TELA.largura} height={TELA.altura} style={{ position: 'absolute', left: 0, top: 0 }}>
        {linha > 0 ? (
          <polyline
            points={pontos.map(({ x, y }) => `${x},${y}`).join(' ')}
            fill="none"
            stroke={cor}
            strokeWidth={3}
            strokeLinejoin="round"
            pathLength={1}
            strokeDasharray={linha < 1 ? 1 : undefined}
            strokeDashoffset={linha < 1 ? 1 - linha : undefined}
          />
        ) : null}
        <circle cx={ancora.x} cy={ancora.y} r={13 * anel} fill={cores.fundo} fillOpacity={0.55} stroke={cor} strokeWidth={3} />
        <circle cx={ancora.x} cy={ancora.y} r={5 * anel} fill={cor} />
      </svg>
      <div
        style={{
          position: 'absolute',
          left: Math.round(caixa.x),
          top: Math.round(caixa.y),
          width: largura,
          height: altura,
          opacity: abre,
          transform: abre < 1 ? `translateX(${12 * sentido * (abre - 1)}px)` : undefined,
        }}
      >
        <div
          style={{
            position: 'absolute',
            inset: 0,
            boxSizing: 'border-box',
            backgroundColor: cores.superficie,
            border: `2px solid ${cores.contorno}`,
            borderRadius: 14,
            opacity: 0.96,
          }}
        />
        <div
          style={{
            position: 'absolute',
            [sentido > 0 ? 'left' : 'right']: 0,
            top: 16,
            bottom: 16,
            width: 6,
            backgroundColor: cor,
          }}
        />
        <Linha texto={dados.titulo ?? ''} base={50} esquerda={ROTULO.margem.esquerda} largura={texto} peso={700} tamanho={38} cor={cores.texto} />
        {dados.texto ? (
          <Linha texto={dados.texto} base={92} esquerda={ROTULO.margem.esquerda} largura={texto} peso={500} tamanho={30} minimo={28} cor={cores.apoio} />
        ) : null}
      </div>
    </>
  );
};
