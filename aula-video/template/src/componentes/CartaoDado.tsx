import type * as React from 'react';
import { CARTAO, larguraDoTexto, tamanhoQueCabe } from '../medidas';
import { corDoTom, tema } from '../temas';
import type { Tom } from '../tipos';
import { Linha } from './Linha';

const FOLGA = 36;
const DENTRO = CARTAO.largura - 2 * FOLGA;
const GOMOS = 32;

type Props = {
  /** O que o número conta: "Fichas que sobram". */
  nome: string;
  /** Número sai no formato brasileiro: 1284 vira 1.284. O que não é número vai como texto pronto. */
  valor: number | string;
  unidade?: string;
  /** Quanto vale a barra cheia. Até 32, um gomo por unidade. Sem ele, não há barra. */
  total?: number;
  /** Recado curto à direita: "1º corte". */
  nota?: string;
  /** 'destaque' enquanto conta; 'acerto' ou 'erro' pinta também o número. */
  tom?: Tom;
  /** Casas depois da vírgula. */
  casas?: number;
};

export const CartaoDado: React.FC<Props> = ({ nome, valor, unidade, total, nota, tom = 'destaque', casas = 0 }) => {
  const { cores } = tema;
  const cor = corDoTom(tom);
  const numero =
    typeof valor === 'number'
      ? valor.toLocaleString('pt-BR', { minimumFractionDigits: casas, maximumFractionDigits: casas })
      : valor;
  const comBarra = total !== undefined && total > 0 && typeof valor === 'number';
  // Sem barra, o que resta fica no meio da altura.
  const desce = comBarra ? 0 : 26;

  const larguraDaNota = nota ? larguraDoTexto(nota, 700, 32) + 24 : 0;
  const larguraDaUnidade = unidade ? larguraDoTexto(unidade, 700, 44) + 18 : 0;
  const larguraDoNumero = DENTRO - larguraDaUnidade;
  const tamanho = tamanhoQueCabe(numero, 800, 112, larguraDoNumero);

  return (
    <div
      style={{
        position: 'absolute',
        inset: 0,
        boxSizing: 'border-box',
        backgroundColor: cores.superficie,
        border: `2px solid ${cores.contorno}`,
        borderRadius: 24,
      }}
    >
      {/* A borda conta como parte do cartão: as medidas são a partir da beirada de fora. */}
      <div style={{ position: 'absolute', inset: -2 }}>
        <Linha texto={nome} base={60 + desce} esquerda={FOLGA} largura={DENTRO - larguraDaNota} peso={600} tamanho={32} cor={cores.apoio} />
        {nota ? <Linha texto={nota} base={60 + desce} direita={FOLGA} largura={DENTRO / 2} peso={700} tamanho={32} cor={cor} /> : null}
        <Linha
          texto={numero}
          base={166 + desce}
          esquerda={FOLGA - 2}
          largura={larguraDoNumero}
          peso={800}
          tamanho={112}
          minimo={72}
          cor={tom === 'acerto' || tom === 'erro' ? cor : cores.texto}
          estilo={{ fontVariantNumeric: 'tabular-nums' }}
        />
        {unidade ? (
          <Linha
            texto={unidade}
            base={166 + desce}
            esquerda={FOLGA - 2 + larguraDoTexto(numero, 800, tamanho) + 18}
            largura={larguraDaUnidade}
            peso={700}
            tamanho={44}
            cor={cores.apoio}
          />
        ) : null}
        {comBarra ? <Barra parte={valor / total} gomos={Number.isInteger(total) && total <= GOMOS ? total : GOMOS} cor={cor} /> : null}
      </div>
    </div>
  );
};

const Barra: React.FC<{ parte: number; gomos: number; cor: string }> = ({ parte, gomos, cor }) => {
  // O desconto evita que 0,5 vire 17 gomos por causa do arredondamento da conta.
  const acesos = parte <= 0 ? 0 : Math.max(1, Math.ceil(parte * gomos - 1e-6));
  return (
    <div style={{ position: 'absolute', left: FOLGA, width: DENTRO, top: 194, height: 28, display: 'flex', gap: 6 }}>
      {Array.from({ length: gomos }, (_, i) => (
        <div key={i} style={{ flex: 1, borderRadius: 4, backgroundColor: i < acesos ? cor : tema.cores.gomoApagado }} />
      ))}
    </div>
  );
};
