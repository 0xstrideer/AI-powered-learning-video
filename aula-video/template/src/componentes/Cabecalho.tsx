import type * as React from 'react';
import { useCurrentFrame } from 'remotion';
import { CABECALHO, larguraDoTexto, TELA } from '../medidas';
import { comLuz, tema } from '../temas';
import { aula, narrado, parteEm, progresso, seg } from '../tempo';
import { Linha } from './Linha';

const LARGURA = CABECALHO.direita - CABECALHO.x;
/** Um losango por parte da aula. O da parte atual cresce e vira um cubo. */
const LOSANGO = { largura: 34, altura: 20, passo: 46, menorPasso: 24, cubo: 14 };
const VAO = 40;

const losango = (x: number, y: number, largura: number, altura: number) =>
  `${x},${y - altura / 2} ${x + largura / 2},${y} ${x},${y + altura / 2} ${x - largura / 2},${y}`;

export const Cabecalho: React.FC = () => {
  const quadro = useCurrentFrame();
  const { cores } = tema;
  const atual = parteEm(quadro);
  // A primeira parte já está no lugar, porque o quadro 0 pode virar capa.
  const troca = atual.indice === 0 ? 1 : progresso(quadro + 1, atual.inicio, atual.inicio + seg(10 / 30));

  // Se a aula tem muitas partes, os losangos se juntam antes de o tema encolher.
  const vaos = Math.max(1, aula.partes.length - 1);
  const maximoDoTema = LARGURA - VAO - LOSANGO.largura - LOSANGO.menorPasso * vaos;
  const larguraDoTema = Math.min(larguraDoTexto(narrado.tema, 600, 32), maximoDoTema);
  const passo = Math.min(LOSANGO.passo, (LARGURA - VAO - LOSANGO.largura - larguraDoTema) / vaos);

  return (
    <>
      <Linha texto={narrado.tema} base={CABECALHO.tema} esquerda={CABECALHO.x} largura={maximoDoTema} peso={600} tamanho={32} cor={cores.apoio} />
      <svg width={TELA.largura} height={CABECALHO.titulo} style={{ position: 'absolute', left: 0, top: 0 }}>
        {aula.partes.map(({ id, indice }) => {
          const x = CABECALHO.direita - LOSANGO.largura / 2 - (aula.partes.length - 1 - indice) * passo;
          const y = CABECALHO.trilha;
          if (indice === atual.indice) return <Cubo key={id} x={x} y={y} sobe={LOSANGO.cubo * troca} />;
          return indice < atual.indice ? (
            <polygon key={id} points={losango(x, y, LOSANGO.largura, LOSANGO.altura)} fill={cores.apoio} />
          ) : (
            <polygon key={id} points={losango(x, y, 30, 17)} fill="none" stroke={cores.apagado} strokeWidth={2.5} />
          );
        })}
      </svg>
      <Linha
        texto={atual.titulo}
        base={CABECALHO.titulo}
        // A letra grande já traz uma folga à esquerda: recuando 2 px, ela alinha com o tema.
        esquerda={CABECALHO.x - 2}
        largura={LARGURA}
        peso={800}
        tamanho={68}
        minimo={56}
        cor={cores.texto}
        estilo={troca < 1 ? { opacity: troca, transform: `translateY(${22 * (1 - troca)}px)` } : undefined}
      />
    </>
  );
};

const Cubo: React.FC<{ x: number; y: number; sobe: number }> = ({ x, y, sobe }) => {
  const cor = tema.cores.destaque;
  const lado = LOSANGO.largura / 2;
  const baixo = y + LOSANGO.altura / 2;
  const topo = y - sobe;
  return (
    <>
      {/* O contorno inteiro primeiro, para o fundo não aparecer entre as faces. */}
      <polygon
        points={`${x},${topo - LOSANGO.altura / 2} ${x + lado},${topo} ${x + lado},${y} ${x},${baixo} ${x - lado},${y} ${x - lado},${topo}`}
        fill={comLuz(cor, 0.6)}
      />
      <polygon points={`${x - lado},${topo} ${x},${baixo - sobe} ${x},${baixo} ${x - lado},${y}`} fill={comLuz(cor, 0.36)} />
      <polygon points={losango(x, topo, LOSANGO.largura, LOSANGO.altura)} fill={cor} />
    </>
  );
};
