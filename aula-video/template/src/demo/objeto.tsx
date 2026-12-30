import type * as React from 'react';
import { useCurrentFrame } from 'remotion';
import { CartaoDado } from '../componentes/CartaoDado';
import { tema } from '../temas';
import { aula, PERCURSO, progresso, quandoDiz, seg } from '../tempo';
import type { Caixa, Mapa, Vec3 } from '../tipos';
import { arredondar, contorno, extrudar, type Forma, misturar } from '../tres-d/materiais';
import { Bloco, Grade, Piso, Placa, SombraPintada, TextoNaPeca } from '../tres-d/pecas';

// Uma gaveta com 64 fichas em ordem. A aula procura a 46: primeiro uma a uma e depois sempre pela do
// meio. A cada corte, a metade em que ela não está desce e se apaga.

const { cores } = tema;

/** Duração escrita em quadros a 30 por segundo, como no estilo.md. */
export const q = (quadros: number) => seg(quadros / 30);

// ---------------------------------------------------------------------------
// Medidas
// ---------------------------------------------------------------------------

export const PROCURADA = 46;
const FICHAS = 64;
/** Distância entre uma ficha e a seguinte: 0.09 de papel e 0.05 de vão. */
const PASSO = 0.14;
/** Com a aba, que são os 0.16 de cima. */
export const FICHA: Vec3 = [0.09, 1.46, 2];
const ABA = 0.16;

const GAVETA: Caixa = { centro: [0, -0.05, 0], tamanho: [10.2, 0.62, 3] };
const CHAO = GAVETA.centro[1] - GAVETA.tamanho[1] / 2;

/** Quanto a ficha aberta sobe. */
export const SUBIDA = 0.95;

/** A gaveta com as fichas dentro. As fichas que sobem passam dela: quem as filma usa `caixaDaFicha`. */
export const mapa: Mapa = { gaveta: { centro: [0, 0.55, 0], tamanho: [10.2, 1.82, 3] } };

/** O fundo da gaveta fica em y = 0. */
export function caixaDaFicha(numero: number, sobe = 0): Caixa {
  return { centro: [(numero - (FICHAS + 1) / 2) * PASSO, sobe + FICHA[1] / 2, 0], tamanho: FICHA };
}

// ---------------------------------------------------------------------------
// Tempos: todos saem da fala. Se a voz mudar, a cena anda junto.
// ---------------------------------------------------------------------------

const gancho = aula.parte('gancho');
const bloco = aula.parte('bloco');
const fim = aula.parte('recapitulacao');

/** Uma a uma: abre uma ficha a cada 3 quadros, desde a primeira palavra até a parte acabar. */
const PRIMEIRA = gancho.frases[0].inicio + q(6);
const CADA = q(3);
const OLHADAS = Math.min(40, Math.floor((gancho.fim - PRIMEIRA) / CADA));

type Corte = {
  em: number;
  /** A ficha do meio, que abre um pouco antes do corte. A última é a própria 46. */
  meio: number;
  abre: number;
  fecha: number;
  /** As que descem, da primeira à última. */
  caem: [number, number];
  sobram: number;
};

const CORTES = prepararCortes();

/**
 * O 1º corte espera a palavra, para dar tempo de entender. Os outros se repetem depressa e têm de
 * caber no que resta de fala: o 2º e o 3º, até o fim da parte; os três últimos, antes de "seis".
 * Assim, os tempos de uma parte nunca dependem da seguinte, e refazer uma não mexe na outra.
 */
function prepararCortes(): Corte[] {
  const metade = quandoDiz(bloco, 'metade');
  const segundo = metade + Math.min(q(5), (bloco.fim - metade) / 3);
  const terceiro = bloco.fim - q(2);
  const aperto = Math.min(1, (quandoDiz(fim, 'seis') - fim.inicio) / q(32));
  const depois = (quadros: number) => fim.inicio + aperto * q(quadros);
  return [
    { em: quandoDiz(bloco, 'corte'), meio: 33, abre: quandoDiz(bloco, 'meio') - q(8), fecha: metade + q(1), caem: [1, 32], sobram: 32 },
    { em: segundo, meio: 49, abre: segundo - q(5), fecha: segundo + q(7), caem: [49, 64], sobram: 16 },
    { em: terceiro, meio: 41, abre: terceiro - q(4), fecha: terceiro + q(6), caem: [33, 40], sobram: 8 },
    { em: depois(5), meio: 45, abre: depois(2), fecha: depois(10), caem: [41, 44], sobram: 4 },
    { em: depois(11), meio: 47, abre: depois(8), fecha: depois(16), caem: [47, 48], sobram: 2 },
    { em: depois(17), meio: PROCURADA, abre: depois(13), fecha: Infinity, caem: [45, 45], sobram: 1 },
  ];
}

/** Quando sobra só a 46. */
export const ACHOU = CORTES[CORTES.length - 1].em;
/** A câmera recua para a visão geral, e as fichas descartadas voltam a subir. */
export const RECUA = quandoDiz(fim, 'seis') + q(3);
/** As cinco fichas que foram abertas acendem na ordem, junto com o nome da busca. */
const ACENDE = quandoDiz(fim, 'busca') - q(15);

/** Quantas fichas ainda podem ser a 46. */
function sobram(quadro: number): number {
  if (quadro < PRIMEIRA) return FICHAS;
  if (quadro < gancho.fim) return FICHAS - Math.min(OLHADAS, Math.floor((quadro - PRIMEIRA) / CADA) + 1);
  return CORTES.filter((corte) => quadro >= corte.em).at(-1)?.sobram ?? FICHAS;
}

// ---------------------------------------------------------------------------
// Fichas
// ---------------------------------------------------------------------------

type Estado = { cresce: number; sobe: number; cor: string; comNumero: boolean };

/** Abre, fica e fecha: 0, 1 e 0 de novo. */
const vaiEVolta = (quadro: number, [abre, aberta]: [number, number], [fecha, fechada]: [number, number]) =>
  progresso(quadro, abre, aberta) * (1 - progresso(quadro, fecha, fechada));

/** Papel não é todo igual: cada ficha é um pouco mais clara ou mais escura que a vizinha. */
const PAPEL = Array.from({ length: FICHAS + 1 }, (_, n) =>
  misturar(cores.papel, cores.aco, [0, 0.14, 0.05, 0.18, 0.09][n % 5]),
);

/** Como a ficha está em cada quadro. É a aula inteira, na ordem em que acontece. */
export function ficha(numero: number, quadro: number): Estado {
  const papel = PAPEL[numero];

  // A 46 é mostrada no alto e some entre as outras.
  if (numero === PROCURADA && quadro < q(33)) {
    const desce = progresso(quadro, q(6), q(20), PERCURSO);
    const seMistura = progresso(quadro, q(18), q(25));
    return { cresce: 1, sobe: 2.3 * (1 - desce), cor: misturar(cores.destaque, papel, seMistura), comNumero: quadro < q(26) };
  }

  // As outras sobem em onda. No quadro 0, metade já está no lugar.
  let cresce = 0.12 + 0.88 * progresso(quadro, q(0.3 * numero - 10), q(0.3 * numero + 2));
  let sobe = 0;
  let cor = papel;
  let comNumero = false;

  // Uma a uma: abre, não é ela, fecha e fica apagada até a parte seguinte.
  if (numero <= OLHADAS) {
    const abre = PRIMEIRA + CADA * (numero - 1);
    const aberta = vaiEVolta(quadro, [abre - q(3), abre + q(1)], [abre + q(4), abre + q(10)]);
    const volta = bloco.inicio + q(3 + 0.6 * numero);
    const vista = vaiEVolta(quadro, [abre + q(4), abre + q(10)], [volta, volta + q(10)]);
    sobe += 0.62 * aberta;
    cor = misturar(misturar(cor, cores.destaque, aberta), cores.visto, vista);
  }

  // Uma onda clara da primeira à última: elas estão em ordem.
  const onda = (quadro - bloco.inicio - q(1 + 0.32 * numero)) / q(9);
  if (onda > 0 && onda < 1) {
    const crista = Math.sin(Math.PI * onda);
    sobe += 0.3 * crista;
    cor = misturar(cor, '#ffffff', 0.8 * crista);
  }

  // Pelo meio: a do meio abre, e o lado em que a 46 não está desce, a partir dela.
  for (const { em, meio, abre, fecha, caem } of CORTES) {
    if (numero === meio && numero !== PROCURADA) {
      const aberta = vaiEVolta(quadro, [abre, abre + q(8)], [fecha - q(6), fecha]);
      sobe += SUBIDA * aberta;
      // A cor chega antes do movimento.
      cor = misturar(cor, cores.destaque, vaiEVolta(quadro, [abre, abre + q(3)], [fecha - q(6), fecha]));
      comNumero ||= aberta > 0.02;
    }
    if (numero >= caem[0] && numero <= caem[1]) {
      const cai = em + Math.min(q(10), q(0.35 * Math.abs(numero - (meio > caem[1] ? caem[1] : caem[0]))));
      const caiu = progresso(quadro, cai, cai + q(9));
      cresce *= 1 - 0.88 * caiu;
      cor = misturar(cor, cores.fora, caiu);
    }
  }

  // No fim, as descartadas voltam, apagadas, e as cinco que foram abertas acendem.
  const volta = RECUA + q(4 + 0.25 * Math.abs(numero - PROCURADA));
  if (numero !== PROCURADA && quadro >= volta) {
    const voltou = progresso(quadro, volta, volta + q(10));
    cresce = 0.12 + 0.88 * voltou;
    cor = misturar(cores.fora, cores.visto, voltou);
    const ordem = CORTES.findIndex((corte) => corte.meio === numero);
    if (ordem >= 0) {
      const acesa = progresso(quadro, ACENDE + q(3 * ordem), ACENDE + q(3 * ordem + 7));
      sobe = 0.34 * acesa;
      cor = misturar(cor, cores.destaque, acesa);
    }
  }

  // Sobrou a 46. Do laranja para o verde a troca é seca, com um clarão, para não passar pelo marrom.
  const { abre } = CORTES[CORTES.length - 1];
  if (numero === PROCURADA && quadro >= abre) {
    const aberta = progresso(quadro, abre, ACHOU + q(4));
    sobe = 0.55 * aberta + 0.6 * progresso(quadro, RECUA + q(6), RECUA + q(26));
    cor =
      quadro < ACHOU
        ? misturar(papel, cores.destaque, progresso(quadro, abre, abre + q(3)))
        : misturar(cores.acerto, '#ffffff', 0.65 * (1 - progresso(quadro, ACHOU, ACHOU + q(8))));
    comNumero = aberta > 0.02;
  }
  return { cresce, sobe, cor, comNumero };
}

/** Cartão com uma aba, em um de quatro lugares, como num fichário. */
function formaDaFicha(aba: number): Forma {
  const [grossura, altura, largura] = FICHA;
  const [a, b, ombro] = [largura / 2, altura / 2, altura / 2 - ABA];
  const meio = (aba - 1.5) * 0.46;
  const desenho = arredondar(
    [[-a, -b], [a, -b], [a, ombro], [meio + 0.2, ombro], [meio + 0.2, b], [meio - 0.2, b], [meio - 0.2, ombro], [-a, ombro]],
    0.05,
    true,
  );
  return extrudar(contorno(desenho), grossura, 'x', { raio: 0.018, quina: 0.3 });
}

/** Cada lugar da aba é uma grade de 16 fichas: a primeira, a quinta, a nona... */
const FORMAS = [1, 2, 3, 4].map((primeira) => ({ primeira, forma: formaDaFicha(primeira % 4) }));

// ---------------------------------------------------------------------------
// O que aparece
// ---------------------------------------------------------------------------

export const Objeto: React.FC = () => {
  const quadro = useCurrentFrame();
  return (
    <>
      <Piso posicao={[0, CHAO, 0]} />
      <Gaveta />
      {FORMAS.map(({ primeira, forma }) => (
        <Grade
          key={primeira}
          forma={forma}
          tamanho={FICHA}
          quantos={[FICHAS / 4, 1, 1]}
          passo={[4 * PASSO, 0, 0]}
          posicao={caixaDaFicha(primeira + 30).centro}
          item={(i) => {
            const { cresce, sobe, cor } = ficha(primeira + 4 * i, quadro);
            return { cresce, cor, desloca: [0, sobe, 0] };
          }}
        />
      ))}
      {CORTES.map(({ meio }) => {
        const { sobe, comNumero } = ficha(meio, quadro);
        const { centro, tamanho } = caixaDaFicha(meio, sobe);
        return <TextoNaPeca key={meio} texto={meio} visivel={comNumero} posicao={centro} tamanho={tamanho} letra={0.49} sobe={0.23} />;
      })}
    </>
  );
};

const Gaveta: React.FC = () => {
  const { centro, tamanho } = GAVETA;
  return (
    <>
      <SombraPintada posicao={centro} tamanho={tamanho} forca={0.75} />
      <Placa posicao={centro} tamanho={tamanho} borda={0.26} />
      {/* A sombra que as fichas juntas fazem no fundo da gaveta. */}
      <SombraPintada tamanho={[8.9, 0, 1.9]} forca={0.55} />
      <Bloco posicao={[tamanho[0] / 2 + 0.04, -0.08, 0]} tamanho={[0.12, 0.1, 0.9]} cor={cores.aco} raio={0.045} />
    </>
  );
};

/** O mesmo cartão atravessa as três partes: por isso ele mora aqui, e não numa cena. */
export const FichasQueSobram: React.FC = () => {
  const quadro = useCurrentFrame();
  const cortes = CORTES.filter(({ em }) => quadro >= em).length;
  return (
    <CartaoDado
      nome="Fichas que sobram"
      valor={sobram(quadro)}
      total={FICHAS}
      nota={cortes ? `${cortes}º corte` : undefined}
      tom={quadro >= ACHOU ? 'acerto' : 'destaque'}
    />
  );
};
