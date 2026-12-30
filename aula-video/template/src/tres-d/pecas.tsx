import type { ThreeElements } from '@react-three/fiber';
import type * as React from 'react';
import { useLayoutEffect, useMemo, useRef } from 'react';
import * as THREE from 'three';
import { tema } from '../temas';
import type { Vec3 } from '../tipos';
import {
  acabar,
  arredondar,
  BRILHO,
  caixa,
  contorno,
  disco,
  extrudar,
  faixa,
  type Forma,
  juntar,
  LINHA,
  type Ponto,
  pontosDoPiso,
  retangulo,
  SOMBRA,
  textoEmTextura,
  umaVez,
} from './materiais';

/**
 * As peças da maquete. Todas aceitam as propriedades abaixo, e cada uma diz as que tem a mais.
 *
 * `posicao` é o centro e `tamanho` é quanto a peça ocupa em x, y e z: os mesmos números do `mapa`.
 *
 *   <Bloco posicao={mapa.programa.centro} tamanho={mapa.programa.tamanho} />
 *
 * `TextoNaPeca`, `SombraPintada` e `Brilho` recebem os números da peça a que pertencem e se ajeitam
 * sozinhos. Nada aqui se mexe por conta própria: quem anima é a cena, passando números que dependem
 * do quadro.
 */
type Comum = {
  posicao?: Vec3;
  /** Cada tamanho novo é uma forma nova. Para a peça crescer ou encolher aos poucos, use `cresce`. */
  tamanho?: Vec3;
  cor?: string;
  visivel?: boolean;
  /** Em graus, em volta de x, y e z. */
  giro?: Vec3;
  /** De 0 a 1: quanto da altura já subiu. A base não sai do lugar. */
  cresce?: number;
  /** Vão junto com a peça, com a origem no centro dela. */
  children?: React.ReactNode;
};

// ---------------------------------------------------------------------------
// O que as peças têm em comum
// ---------------------------------------------------------------------------

const GRAU = Math.PI / 180;
const emGraus = ([x, y, z]: Vec3): Vec3 => [x * GRAU, y * GRAU, z * GRAU];

const Peca: React.FC<Omit<Comum, 'cor'>> = ({
  posicao: [x, y, z] = [0, 0, 0],
  tamanho = [1, 1, 1],
  visivel = true,
  giro = [0, 0, 0],
  cresce = 1,
  children,
}) => (
  <group
    visible={visivel && cresce > 0}
    position={[x, y - ((1 - cresce) * tamanho[1]) / 2, z]}
    rotation={emGraus(giro)}
    scale={[1, Math.max(cresce, 0.001), 1]}
  >
    {children}
  </group>
);

type PropsDoCorpo = ThreeElements['mesh'] & { forma: Forma; cor: string };

/** Corpo fosco: leva a luz do palco, faz sombra nos outros e recebe a deles. */
const Corpo: React.FC<PropsDoCorpo> = ({ forma, cor, ...lugar }) => (
  <mesh geometry={forma} castShadow receiveShadow {...lugar}>
    <meshLambertMaterial vertexColors color={cor} />
  </mesh>
);

/** Corpo com luz própria: a cor é a mesma de todos os lados. */
const Aceso: React.FC<PropsDoCorpo> = ({ forma, cor, ...lugar }) => (
  <mesh geometry={forma} {...lugar}>
    <meshBasicMaterial vertexColors color={cor} />
  </mesh>
);

type Instancia = { posicao: Vec3; escala?: Vec3; giro?: Vec3; cor: string };

const molde = new THREE.Object3D();
const tinta = new THREE.Color();

/** Muitas cópias da mesma forma num desenho só. */
const Instancias: React.FC<{ forma: Forma; maximo: number; itens: Instancia[]; acesas?: boolean }> = ({
  forma,
  maximo,
  itens,
  acesas = false,
}) => {
  const malha = useRef<THREE.InstancedMesh>(null);
  // Sem lista de dependências: os itens mudam a cada quadro. E antes do desenho, que é num useEffect.
  useLayoutEffect(() => {
    const atual = malha.current;
    if (!atual) return;
    itens.forEach(({ posicao, escala = [1, 1, 1], giro = [0, 0, 0], cor }, i) => {
      molde.position.set(...posicao);
      molde.rotation.set(...emGraus(giro));
      molde.scale.set(...escala);
      molde.updateMatrix();
      atual.setMatrixAt(i, molde.matrix);
      atual.setColorAt(i, tinta.set(cor));
    });
    atual.count = itens.length;
    atual.instanceMatrix.needsUpdate = true;
    if (atual.instanceColor) atual.instanceColor.needsUpdate = true;
  });
  return (
    <instancedMesh
      key={`${forma.uuid} ${maximo}`}
      ref={malha}
      args={[forma, undefined, Math.max(1, maximo)]}
      // O three guarda o contorno do primeiro quadro e esconderia o que saísse dele depois.
      frustumCulled={false}
      castShadow={!acesas}
      receiveShadow={!acesas}
    >
      {acesas ? <meshBasicMaterial vertexColors /> : <meshLambertMaterial vertexColors />}
    </instancedMesh>
  );
};

// ---------------------------------------------------------------------------
// Blocos e placas
// ---------------------------------------------------------------------------

/**
 * Bloco maciço de arestas arredondadas: prédio, módulo, degrau, pacote.
 *   raio   quanto a aresta arredonda, em unidades (0.05)
 */
export const Bloco: React.FC<Comum & { raio?: number }> = ({
  tamanho = [1, 1, 1],
  cor = tema.cores.papel,
  raio = 0.05,
  children,
  ...lugar
}) => (
  <Peca tamanho={tamanho} {...lugar}>
    <Corpo cor={cor} forma={umaVez('bloco', [tamanho, raio], () => caixa(tamanho, { raio }, 2))} />
    {children}
  </Peca>
);

/**
 * Placa deitada: base, camada, plataforma, bandeja.
 *   borda   altura do rebordo em volta, que faz dela uma bandeja; já está contada em `tamanho`
 */
export const Placa: React.FC<Comum & { borda?: number }> = ({
  tamanho = [3, 0.2, 2],
  cor = tema.cores.base,
  borda = 0,
  children,
  ...lugar
}) => (
  <Peca tamanho={tamanho} {...lugar}>
    <Corpo cor={cor} forma={umaVez('placa', [tamanho, borda], () => formaDaPlaca(tamanho, borda))} />
    {children}
  </Peca>
);

function formaDaPlaca([x, y, z]: Vec3, borda: number): Forma {
  // Costuma ser escura, então a aresta clareia mais.
  const acabamento = { raio: Math.min(0.03, y / 4), quina: 0.9 };
  if (borda <= 0) return extrudar(contorno(retangulo(x, z, 0.08)), y, 'y', acabamento);
  const parede = 0.14;
  const dentro: [number, number] = [x - 2 * parede, z - 2 * parede];
  return juntar(
    extrudar(contorno(retangulo(x, z, 0.12), retangulo(...dentro, 0.05)), y, 'y', acabamento),
    caixa([dentro[0] + 0.02, y - borda, dentro[1] + 0.02], { centro: [0, -borda / 2, 0], raio: 0, luz: 0.85 }),
  );
}

// ---------------------------------------------------------------------------
// Caixa com tampa
// ---------------------------------------------------------------------------

/**
 * Caixa que abre. O que está dentro dela vai como filho: <CaixaComTampa ...><Bloco /></CaixaComTampa>
 *   aberta   0 fechada, 1 com a tampa em pé, atrás
 *   tampa    `false` tira a tampa
 *   vidro    `true` deixa transparentes as duas paredes da frente, para ver o que enche a caixa
 *   limite   de 0 a 1: risca uma linha clara nesta altura
 */
export const CaixaComTampa: React.FC<
  Comum & { aberta?: number; tampa?: boolean; vidro?: boolean; limite?: number }
> = ({ tamanho = [1.8, 1.3, 1.8], cor = tema.cores.papel, aberta = 0, tampa = true, vidro = false, limite, children, ...lugar }) => {
  const [x, y, z] = tamanho;
  const daTampa = tampa ? Math.min(0.2 * y, 0.24) : 0;
  // A tampa sobra um pouco para os lados, como numa caixa de verdade.
  const corpo: Vec3 = tampa ? [x - 0.06, y - daTampa, z - 0.06] : tamanho;
  return (
    <Peca tamanho={tamanho} {...lugar}>
      <group position={[0, -daTampa / 2, 0]}>
        <Corpo cor={cor} forma={umaVez('caixa', [corpo, vidro], () => corpoDaCaixa(corpo, vidro))} />
        {vidro ? <Vidros tamanho={corpo} /> : null}
        {limite === undefined ? null : (
          <Aceso
            cor={tema.cores.texto}
            position={[0, (limite - 0.5) * corpo[1], 0]}
            forma={umaVez('limite', [corpo], () => linhaEmVolta(corpo))}
          />
        )}
      </group>
      {tampa ? (
        <group position={[-x / 2, y / 2 - daTampa, 0]} rotation={[0, 0, aberta * 105 * GRAU]}>
          <Corpo
            cor={cor}
            position={[x / 2, daTampa / 2, 0]}
            forma={umaVez('tampa', [x, daTampa, z], () =>
              juntar(
                extrudar(contorno(retangulo(x, z, 0.07)), daTampa, 'y', { raio: 0.025 }),
                caixa([x + 0.01, 0.012, 0.14 * z], { centro: [0, daTampa / 2, 0], raio: 0, luz: 0.78 }),
                caixa([0.012, daTampa, 0.14 * z], { centro: [x / 2, 0, 0], raio: 0, luz: 0.78 }),
              ),
            )}
          />
        </group>
      ) : null}
      {children}
    </Peca>
  );
};

/** Grossura das paredes da caixa. */
const PAREDE = 0.07;

function corpoDaCaixa([x, y, z]: Vec3, vidro: boolean): Forma {
  const e = PAREDE;
  const anel = contorno(retangulo(x, z, 0.06), retangulo(x - 2 * e, z - 2 * e, 0.03));
  const fundo = caixa([x - e, e, z - e], { centro: [0, (e - y) / 2, 0], raio: 0, luz: 0.7 });
  if (!vidro) return juntar(fundo, extrudar(anel, y, 'y'));
  // Com vidro, ficam só a moldura e as duas paredes de trás.
  const aro = 0.08;
  const poste = (dx: number, dz: number) =>
    caixa([e, y - 2 * aro, e], { centro: [(dx * (x - e)) / 2, 0, (dz * (z - e)) / 2] });
  return juntar(
    fundo,
    extrudar(anel, aro, 'y', { centro: [0, (y - aro) / 2, 0] }),
    extrudar(anel, aro, 'y', { centro: [0, (aro - y) / 2, 0] }),
    poste(1, 1),
    poste(1, -1),
    poste(-1, 1),
    caixa([e, y - 2 * aro, z - 2 * e], { centro: [(e - x) / 2, 0, 0], raio: 0, luz: 0.8 }),
    caixa([x - 2 * e, y - 2 * aro, e], { centro: [0, 0, (e - z) / 2], raio: 0, luz: 0.8 }),
  );
}

const Vidros: React.FC<{ tamanho: Vec3 }> = ({ tamanho: [x, y, z] }) => {
  const vidro = <meshBasicMaterial color={tema.cores.texto} transparent opacity={0.08} depthWrite={false} />;
  return (
    <>
      <mesh geometry={PLANO} position={[(x - PAREDE) / 2, 0, 0]} rotation={[0, Math.PI / 2, 0]} scale={[z - PAREDE, y - PAREDE, 1]}>
        {vidro}
      </mesh>
      <mesh geometry={PLANO} position={[0, 0, (z - PAREDE) / 2]} scale={[x - PAREDE, y - PAREDE, 1]}>
        {vidro}
      </mesh>
    </>
  );
};

/** Contorna as quatro faces, por fora. */
function linhaEmVolta([x, , z]: Vec3): Forma {
  const sai = 0.015;
  const fora = retangulo(x + 2 * sai, z + 2 * sai, 0.06);
  return extrudar(contorno(fora, retangulo(x - 0.02, z - 0.02, 0.05)), 0.035, 'y', { raio: 0, quina: 0 });
}

// ---------------------------------------------------------------------------
// O que liga uma peça à outra
// ---------------------------------------------------------------------------

/**
 * Trilho com pastilhas que andam: dados, dinheiro, sangue, qualquer coisa que circula.
 *   pontos          caminho visto de cima, em [x, z] a partir de `posicao`. Sem ele, é reto, ao longo
 *                   de x. Com ele, `tamanho` dá só a altura (y) e a largura (z)
 *   fechado         liga o último ponto ao primeiro, e as pastilhas dão voltas
 *   avanco          faça crescer com o quadro. A cada 1, sai uma pastilha, a partir de 0; ela chega
 *                   ao outro lado quando `avanco` tiver andado mais `quantas`
 *   quantas         pastilhas que cabem no caminho ao mesmo tempo (5)
 *   total           depois desta quantidade, não sai mais nenhuma
 *   corDaPastilha   uma cor, ou (numero) => cor, contando de 0 pela ordem de saída
 */
export const Trilho: React.FC<
  Comum & {
    pontos?: Ponto[];
    fechado?: boolean;
    avanco?: number;
    quantas?: number;
    total?: number;
    corDaPastilha?: string | ((numero: number) => string);
  }
> = ({
  tamanho = [4, 0.16, 0.5],
  cor = tema.cores.aco,
  pontos,
  fechado = false,
  avanco = 0,
  quantas = 5,
  total = Infinity,
  corDaPastilha = tema.cores.destaque,
  children,
  ...lugar
}) => {
  const [x, y, z] = tamanho;
  const caminho = arredondar(pontos ?? [[-x / 2, 0], [x / 2, 0]], Math.max(z, 0.4), fechado, 8);
  const { comprimento, em } = percorrer(caminho, fechado);
  const guia = Math.min(0.07, 0.16 * z);
  const raio = 0.42 * (z - 2 * guia);
  const altura = 0.14;

  const itens: Instancia[] = [];
  for (let j = 0; j < quantas; j++) {
    const numero = fechado ? j : Math.floor(avanco) - j;
    if (numero < 0 || numero >= total) continue;
    const parte = fechado ? (avanco + j) / quantas : (avanco - numero) / quantas;
    const onde = parte - Math.floor(parte);
    // Nas pontas de um caminho aberto a pastilha cresce e encolhe, em vez de aparecer do nada.
    const ateAPonta = fechado ? 1 : Math.min(onde, 1 - onde) * comprimento;
    const escala = Math.min(1, ateAPonta / 0.25);
    if (escala <= 0) continue;
    const [px, pz] = em(onde);
    itens.push({
      posicao: [px, 0.05 * y + (altura * escala) / 2, pz],
      escala: [escala, escala, escala],
      cor: typeof corDaPastilha === 'function' ? corDaPastilha(numero) : corDaPastilha,
    });
  }
  return (
    <Peca tamanho={tamanho} {...lugar}>
      <Corpo
        cor={cor}
        forma={umaVez('trilho', [caminho, y, z, fechado], () =>
          juntar(
            extrudar(faixa(caminho, -z / 2, guia - z / 2, fechado), y, 'y', { raio: 0.015 }),
            extrudar(faixa(caminho, z / 2 - guia, z / 2, fechado), y, 'y', { raio: 0.015 }),
            extrudar(faixa(caminho, guia - z / 2, z / 2 - guia, fechado), 0.55 * y, 'y', {
              centro: [0, -0.225 * y, 0],
              raio: 0,
              luz: 0.3,
            }),
          ),
        )}
      />
      <Instancias
        forma={umaVez('pastilha', [raio, altura], () => disco(raio, altura))}
        maximo={quantas}
        itens={itens}
      />
      {children}
    </Peca>
  );
};

/** O comprimento do caminho e o ponto a uma fração dele, de 0 a 1. */
function percorrer(caminho: Ponto[], fechado: boolean): { comprimento: number; em: (fracao: number) => Ponto } {
  const pontos = fechado ? [...caminho, caminho[0]] : caminho;
  const trechos = pontos.slice(1).map(([x, z], i) => Math.hypot(x - pontos[i][0], z - pontos[i][1]));
  const comprimento = trechos.reduce((soma, trecho) => soma + trecho, 0);
  return {
    comprimento,
    em: (fracao) => {
      let resta = fracao * comprimento;
      let i = 0;
      while (i < trechos.length - 1 && resta > trechos[i]) resta -= trechos[i++];
      const t = trechos[i] ? resta / trechos[i] : 0;
      const [[ax, az], [bx, bz]] = [pontos[i], pontos[i + 1]];
      return [ax + (bx - ax) * t, az + (bz - az) * t];
    },
  };
}

/**
 * Cabo com um conector em cada ponta.
 *   pontos     por onde passa, em [x, y, z] a partir de `posicao`. Sem ele, vai de uma ponta à outra
 *              de `tamanho` em x e cai no meio, em y. A grossura é o z de `tamanho`
 *   aceso      de 0 a 1: quanto já acendeu, a partir do primeiro ponto
 *   corAcesa   a cor dessa parte (destaque)
 */
export const Cabo: React.FC<Comum & { pontos?: Vec3[]; aceso?: number; corAcesa?: string }> = ({
  tamanho = [3, 0.6, 0.12],
  cor = tema.cores.grafite,
  pontos,
  aceso = 0,
  corAcesa = tema.cores.destaque,
  children,
  ...lugar
}) => {
  const [x, y, grossura] = tamanho;
  const passa = pontos ?? [[-x / 2, y / 2, 0], [0, -y / 2, 0], [x / 2, y / 2, 0]];
  const chave = JSON.stringify([passa, grossura]);
  const curva = useMemo(
    () => new THREE.CatmullRomCurve3(passa.map((ponto) => new THREE.Vector3(...ponto))),
    [chave],
  );
  // Só desta peça, e não guardado com as outras formas: o trecho desenhado muda com `aceso`.
  const parteAcesa = useMemo(() => pintarTudo(new THREE.TubeGeometry(curva, 128, 0.56 * grossura, 10)), [curva]);
  useLayoutEffect(() => {
    const voltas = Math.round(Math.min(1, Math.max(0, aceso)) * 128);
    parteAcesa.setDrawRange(0, voltas * 10 * 6);
  });
  const andando = aceso > 0 && aceso < 1;
  return (
    <Peca tamanho={tamanho} {...lugar}>
      <Corpo cor={cor} forma={umaVez('cabo', [chave], () => corpoDoCabo(curva, passa.length, grossura))} />
      <Aceso cor={corAcesa} forma={parteAcesa} visible={aceso > 0} />
      <Aceso
        cor={corAcesa}
        forma={umaVez('ponta', [grossura], () => pintarTudo(new THREE.SphereGeometry(grossura, 16, 12)))}
        visible={andando}
        position={curva.getPointAt(Math.min(1, Math.max(0, aceso)))}
      />
      {children}
    </Peca>
  );
};

const pintarTudo = (forma: Forma): Forma => {
  const { count } = forma.getAttribute('position');
  return forma.setAttribute('color', new THREE.BufferAttribute(new Float32Array(3 * count).fill(1), 3));
};

function corpoDoCabo(curva: THREE.CatmullRomCurve3, pontos: number, grossura: number): Forma {
  const conector = (onde: number) => {
    const forma = new THREE.CylinderGeometry(1.1 * grossura, 1.1 * grossura, 2.6 * grossura, 16);
    const rumo = curva.getTangentAt(onde);
    forma.applyQuaternion(new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), rumo));
    return acabar(forma, { centro: curva.getPointAt(onde).toArray(), luz: 1.7, quina: 0 });
  };
  const tubo = new THREE.TubeGeometry(curva, Math.min(96, 20 * (pontos - 1)), grossura / 2, 10);
  return juntar(acabar(tubo, { quina: 0 }), conector(0), conector(1));
}

// ---------------------------------------------------------------------------
// Parede
// ---------------------------------------------------------------------------

type Abertura = {
  largura: number;
  altura: number;
  /** Do pé da parede até a abertura. Com 0, que é o padrão da 'reta' e do 'arco', é uma passagem. */
  base?: number;
  /** Quanto ela sai do meio da parede (0). */
  lado?: number;
  forma?: 'reta' | 'arco' | 'redonda';
};

/**
 * Parede em pé, sobre o lado mais fino de `tamanho`: [0.3, 2, 3] fica atravessada no caminho do x.
 *   abertura   { largura, altura, base, lado, forma }, em unidades. Atravessa a parede e tem moldura.
 *              `forma` é 'reta', 'arco' ou 'redonda'
 */
export const Parede: React.FC<Comum & { abertura?: Abertura }> = ({
  tamanho = [0.3, 2, 3],
  cor = tema.cores.grafite,
  abertura,
  children,
  ...lugar
}) => (
  <Peca tamanho={tamanho} {...lugar}>
    <Corpo cor={cor} forma={umaVez('parede', [tamanho, abertura], () => formaDaParede(tamanho, abertura))} />
    {children}
  </Peca>
);

function formaDaParede([x, y, z]: Vec3, abertura?: Abertura): Forma {
  const eixo = x <= z ? 'x' : 'z';
  const [grossura, comprimento] = x <= z ? [x, z] : [z, x];
  const [a, b] = [comprimento / 2, y / 2];
  const emPe = (largura: number, altura: number, fundo: number): Vec3 =>
    eixo === 'x' ? [fundo, altura, largura] : [largura, altura, fundo];
  // A parede é um pouco mais fina que `tamanho`: o que sobra é da moldura e do remate de cima.
  const corpo = Math.max(grossura - 0.06, 0.6 * grossura);
  const remate = caixa(emPe(comprimento, 0.09, grossura), { centro: [0, b - 0.045, 0], luz: 1.2 });
  if (!abertura) return juntar(extrudar(contorno(retangulo(comprimento, y - 0.06)), corpo, eixo, { centro: [0, -0.03, 0] }), remate);

  const { largura, altura, lado = 0, forma = 'reta' } = abertura;
  const redonda = forma === 'redonda';
  const base = abertura.base ?? (redonda ? 0.3 : 0);
  const [esquerda, direita, pe, topo] = [lado - largura / 2, lado + largura / 2, base - b, base - b + altura];
  const vazada = redonda || base > 0;
  /** Sobe pela esquerda e desce pela direita, para a moldura ficar sempre do lado de fora. */
  const borda: Ponto[] = redonda
    ? meiaVolta(lado, (pe + topo) / 2, largura / 2, altura / 2, 32, 2)
    : forma === 'arco'
      ? [[esquerda, pe], ...meiaVolta(lado, topo - largura / 2, largura / 2, largura / 2, 16), [direita, pe]]
      : [[esquerda, pe], [esquerda, topo], [direita, topo], [direita, pe]];
  const canto = b - 0.06;
  const parede = vazada
    ? contorno([[-a, -b], [a, -b], [a, canto], [-a, canto]], borda)
    : contorno([[-a, -b], ...borda, [a, -b], [a, canto], [-a, canto]]);
  return juntar(
    extrudar(parede, corpo, eixo),
    extrudar(faixa(borda, 0, 0.08, vazada), grossura, eixo, { luz: 1.45 }),
    remate,
  );
}

/** Pontos de um arco no sentido do relógio, a partir da esquerda: 1 é meia volta e 2, a volta inteira. */
function meiaVolta(x: number, y: number, rx: number, ry: number, passos: number, meias = 1): Ponto[] {
  const pontos = meias === 2 ? passos : passos + 1;
  return Array.from({ length: pontos }, (_, k): Ponto => {
    const angulo = Math.PI * (1 - (meias * k) / passos);
    return [x + rx * Math.cos(angulo), y + ry * Math.sin(angulo)];
  });
}

// ---------------------------------------------------------------------------
// Informática
// ---------------------------------------------------------------------------

/**
 * Chip: processador, memória, circuito.
 *   nucleo   cor do quadrado do meio, que é o que acende
 */
export const Chip: React.FC<Comum & { nucleo?: string }> = ({
  tamanho = [1.8, 0.34, 1.8],
  cor = tema.cores.grafite,
  nucleo = tema.cores.aco,
  children,
  ...lugar
}) => {
  const [x, y, z] = tamanho;
  return (
    <Peca tamanho={tamanho} {...lugar}>
      <Corpo cor={cor} forma={umaVez('chip', [tamanho], () => corpoDoChip(tamanho))} />
      <Corpo cor={tema.cores.aco} forma={umaVez('pinos', [tamanho], () => pinosDoChip(tamanho))} />
      <Corpo
        cor={nucleo}
        position={[0, y / 2 - 0.04, 0]}
        forma={umaVez('nucleo', [x, z], () => caixa([0.52 * x, 0.08, 0.52 * z], { raio: 0.02 }, 2))}
      />
      {children}
    </Peca>
  );
};

/** Quanto os pinos saem do corpo. */
const PINO = 0.13;

function corpoDoChip([x, y, z]: Vec3): Forma {
  const altura = 0.72 * y;
  const topo = y / 2 - 0.05;
  const [a, c] = [x / 2 - PINO, z / 2 - PINO];
  return juntar(
    caixa([2 * a, altura, 2 * c], { centro: [0, topo - altura / 2, 0], raio: 0.035, quina: 0.6 }, 2),
    // O ponto que marca o primeiro pino.
    disco(0.05, 0.02, { centro: [-a + 0.15, topo + 0.005, -c + 0.15], raio: 0.005, luz: 2.2 }),
  );
}

function pinosDoChip([x, y, z]: Vec3): Forma {
  const pinos: Forma[] = [];
  const fileira = (lado: number, por: (onde: number) => { tamanho: Vec3; centro: Vec3 }) => {
    const quantos = Math.max(3, Math.round((lado - 2 * PINO - 0.1) / 0.2));
    const passo = (lado - 2 * PINO - 0.1) / quantos;
    for (let i = 0; i < quantos; i++) {
      const { tamanho, centro } = por((i - (quantos - 1) / 2) * passo);
      pinos.push(caixa(tamanho, { centro, raio: 0 }));
    }
  };
  const [alto, meio, fora] = [0.45 * y, -0.275 * y, PINO + 0.03];
  for (const sinal of [-1, 1]) {
    fileira(z, (onde) => ({ tamanho: [fora, alto, 0.08], centro: [(sinal * (x - fora)) / 2, meio, onde] }));
    fileira(x, (onde) => ({ tamanho: [0.08, alto, fora], centro: [onde, meio, (sinal * (z - fora)) / 2] }));
  }
  return juntar(...pinos);
}

/**
 * Rack de servidores, com a frente para a direita (+x).
 *   unidades   quantas gavetas (6), contadas de cima para baixo
 *   luz        a cor da luzinha de cada uma: uma cor, ou (unidade) => cor, contando de 0
 */
export const Rack: React.FC<Comum & { unidades?: number; luz?: string | ((unidade: number) => string) }> = ({
  tamanho = [1.4, 2.6, 1.6],
  cor = tema.cores.grafite,
  unidades = 6,
  luz = tema.cores.papel,
  children,
  ...lugar
}) => {
  const [x, y, z] = tamanho;
  const vao = (y - 2 * PAREDE) / unidades;
  return (
    <Peca tamanho={tamanho} {...lugar}>
      <Corpo cor={cor} forma={umaVez('rack', [tamanho, unidades], () => corpoDoRack(tamanho, unidades))} />
      <Instancias
        acesas
        forma={umaVez('luzinha', [vao], () => caixa([0.03, Math.min(0.09, 0.3 * vao), 0.16], { raio: 0, quina: 0 }))}
        maximo={unidades}
        itens={Array.from({ length: unidades }, (_, i) => ({
          posicao: [x / 2 - 0.045, y / 2 - PAREDE - (i + 0.5) * vao, z / 2 - PAREDE - 0.2],
          cor: typeof luz === 'function' ? luz(i) : luz,
        }))}
      />
      {children}
    </Peca>
  );
};

function corpoDoRack([x, y, z]: Vec3, unidades: number): Forma {
  const dentro: [number, number] = [z - 2 * PAREDE, y - 2 * PAREDE];
  const vao = dentro[1] / unidades;
  const frente = x / 2 - 0.06;
  const partes = [
    extrudar(contorno(retangulo(z, y, 0.06), retangulo(...dentro, 0.02)), x, 'x', { quina: 0.6 }),
    caixa([0.05, dentro[1], dentro[0]], { centro: [0.03 - x / 2, 0, 0], raio: 0, luz: 0.5 }),
  ];
  // À esquerda de quem olha fica a luzinha; no resto da frente, os discos.
  const discos = Math.max(2, Math.floor((dentro[0] - 0.5) / 0.13));
  for (let i = 0; i < unidades; i++) {
    const meio = y / 2 - PAREDE - (i + 0.5) * vao;
    partes.push(caixa([x - 0.14, vao - 0.045, dentro[0] - 0.03], { centro: [0.01, meio, 0], raio: 0.018, luz: 1.45 }));
    for (let k = 0; k < discos; k++) {
      partes.push(caixa([0.02, 0.5 * vao, 0.085], { centro: [frente + 0.012, meio, 0.1 + 0.13 * k - dentro[0] / 2], raio: 0, luz: 0.75 }));
    }
  }
  return juntar(...partes);
}

/**
 * Contêiner de carga, comprido em x, com as portas para a direita (+x). O que está dentro vai como filho.
 *   aberto   0 com as portas fechadas, 1 com elas abertas
 */
export const Conteiner: React.FC<Comum & { aberto?: number }> = ({
  tamanho = [3.2, 1.4, 1.4],
  cor = tema.grupos[0],
  aberto = 0,
  children,
  ...lugar
}) => {
  const [x, y, z] = tamanho;
  const porta = x / 2 - PORTA + 0.03;
  return (
    <Peca tamanho={tamanho} {...lugar}>
      <Corpo cor={cor} forma={umaVez('conteiner', [tamanho], () => corpoDoConteiner(tamanho))} />
      {/* A da esquerda dá a volta até encostar na lateral; parada no meio, taparia a entrada. */}
      <Corpo
        cor={cor}
        position={[porta, 0, z / 2]}
        rotation={[0, -265 * GRAU * aberto, 0]}
        forma={umaVez('porta', [y, z, -1], () => folhaDaPorta(y, z / 2, -1))}
      />
      <Corpo
        cor={cor}
        position={[porta, 0, -z / 2]}
        rotation={[0, 110 * GRAU * aberto, 0]}
        forma={umaVez('porta', [y, z, 1], () => folhaDaPorta(y, z / 2, 1))}
      />
      {children}
    </Peca>
  );
};

/** Quanto as portas ocupam do comprimento, com as barras. */
const PORTA = 0.1;

function corpoDoConteiner([x, y, z]: Vec3): Forma {
  const p = 0.09;
  const comprimento = x - PORTA;
  const [a, b, c] = [comprimento / 2, y / 2, z / 2];
  const partes: Forma[] = [];
  const por = (tamanho: Vec3, [cx, cy, cz]: Vec3, luz: number, raio = 0.02) =>
    partes.push(caixa(tamanho, { centro: [cx - PORTA / 2, cy, cz], luz, raio }));

  // Armação
  for (const sy of [-1, 1]) {
    for (const sz of [-1, 1]) por([2 * (a - p), p, p], [0, sy * (b - p / 2), sz * (c - p / 2)], 1.2);
    for (const sx of [-1, 1]) por([p, p, 2 * (c - p)], [sx * (a - p / 2), sy * (b - p / 2), 0], 1.2);
  }
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) por([p, y, p], [sx * (a - p / 2), 0, sz * (c - p / 2)], 1.2);

  // Chapas com nervuras: laterais, teto e fundo
  const dentro: Vec3 = [2 * (a - p), 2 * (b - p), 2 * (c - p)];
  const fundura = 0.06;
  const repetir = (lado: number, fazer: (onde: number) => void) => {
    const quantas = Math.max(3, Math.round(lado / 0.19));
    for (let i = 0; i < quantas; i++) fazer(((i + 0.5) / quantas - 0.5) * lado);
  };
  for (const sinal of [-1, 1]) {
    por([dentro[0], dentro[1], 0.03], [0, 0, sinal * (c - fundura)], 0.85, 0);
    repetir(dentro[0], (onde) => por([0.095, dentro[1], 0.04], [onde, 0, sinal * (c - fundura + 0.03)], 1, 0));
  }
  por([dentro[0], 0.03, dentro[2]], [0, b - fundura, 0], 0.85, 0);
  repetir(dentro[0], (onde) => por([0.095, 0.04, dentro[2]], [onde, b - fundura + 0.03, 0], 1, 0));
  por([0.03, dentro[1], dentro[2]], [fundura - a, 0, 0], 0.85, 0);
  repetir(dentro[2], (onde) => por([0.04, dentro[1], 0.095], [fundura - 0.03 - a, 0, onde], 1, 0));
  // Piso de dentro
  por([dentro[0], 0.03, dentro[2]], [0, p - b, 0], 0.4, 0);
  return juntar(...partes);
}

/** Uma porta, com a dobradiça na origem. `sinal` diz para que lado do z ela vai. */
function folhaDaPorta(altura: number, largura: number, sinal: 1 | -1): Forma {
  const util = largura - 0.008;
  const partes = [caixa([0.05, altura - 0.02, util], { centro: [0, 0, (sinal * util) / 2], raio: 0.015, luz: 0.95 })];
  for (const onde of [0.36, 0.78]) {
    partes.push(caixa([0.035, altura - 0.12, 0.035], { centro: [0.042, 0, sinal * onde * util], raio: 0.01, luz: 1.6 }));
    partes.push(caixa([0.03, 0.035, 0.2 * util], { centro: [0.05, -0.12 * altura, sinal * (onde - 0.1) * util], raio: 0, luz: 1.6 }));
  }
  for (const onde of [-0.38, 0, 0.38]) {
    partes.push(caixa([0.02, 0.07, 0.09], { centro: [0.03, onde * altura, sinal * 0.05], raio: 0, luz: 0.7 }));
  }
  return juntar(...partes);
}

// ---------------------------------------------------------------------------
// Muitas iguais
// ---------------------------------------------------------------------------

export type ItemDaGrade = {
  /** Quanto sai do lugar, em [x, y, z]. */
  desloca?: Vec3;
  /** Como nas peças: de 0 a 1, com a base parada. */
  cresce?: number;
  cor?: string;
  /** Em graus. */
  giro?: Vec3;
  visivel?: boolean;
};

/** Centro do item `i`, a partir do centro da grade. Conta em x, depois em z e por último sobe. */
export function lugarNaGrade(i: number, [nx, ny, nz]: Vec3, [px, py, pz]: Vec3): Vec3 {
  const [x, z, y] = [i % nx, Math.floor(i / nx) % nz, Math.floor(i / (nx * nz))];
  return [(x - (nx - 1) / 2) * px, (y - (ny - 1) / 2) * py, (z - (nz - 1) / 2) * pz];
}

/**
 * Muitas peças iguais num desenho só: fichas, cubos, janelas, colunas de um gráfico. Use a partir de 8.
 *   tamanho   o de cada uma; `posicao` é o centro do conjunto
 *   quantos   quantas em [x, y, z]
 *   passo     distância entre os centros em [x, y, z]; sem ele, ficam com um vão de 0.05
 *   item      (i) => o que muda em cada uma: `desloca`, `cresce`, `cor`, `giro` e `visivel`. O `i`
 *             conta em x, depois em z e por último sobe; `lugarNaGrade` diz onde cada uma está
 *   forma     no lugar do bloco, uma forma feita com o materiais.ts, uma vez só e fora do componente
 */
export const Grade: React.FC<
  Comum & { quantos: Vec3; passo?: Vec3; item?: (i: number) => ItemDaGrade; forma?: Forma }
> = ({ tamanho = [0.4, 0.4, 0.4], cor = tema.cores.papel, quantos, passo, item, forma, children, ...lugar }) => {
  const [x, y, z] = tamanho;
  const entre: Vec3 = passo ?? [x + 0.05, y + 0.05, z + 0.05];
  const total = quantos[0] * quantos[1] * quantos[2];
  // Em grade muito grande cada peça é pequena na tela, e a aresta arredondada só pesaria.
  const raio = total > 400 ? 0 : Math.min(0.04, 0.15 * Math.min(x, y, z));

  const itens: Instancia[] = [];
  for (let i = 0; i < total; i++) {
    const { desloca = [0, 0, 0], cresce = 1, giro, visivel = true, ...muda } = item?.(i) ?? {};
    if (!visivel || cresce <= 0) continue;
    const [px, py, pz] = lugarNaGrade(i, quantos, entre);
    itens.push({
      posicao: [px + desloca[0], py + desloca[1] - ((1 - cresce) * y) / 2, pz + desloca[2]],
      escala: [1, cresce, 1],
      giro,
      cor: muda.cor ?? cor,
    });
  }
  const conjunto: Vec3 = [
    (quantos[0] - 1) * entre[0] + x,
    (quantos[1] - 1) * entre[1] + y,
    (quantos[2] - 1) * entre[2] + z,
  ];
  return (
    <Peca tamanho={conjunto} {...lugar}>
      <Instancias
        forma={forma ?? umaVez('item', [tamanho, raio], () => caixa(tamanho, { raio }))}
        maximo={total}
        itens={itens}
      />
      {children}
    </Peca>
  );
};

// ---------------------------------------------------------------------------
// Chão, sombra, brilho e texto
// ---------------------------------------------------------------------------

const PLANO = new THREE.PlaneGeometry(1, 1);
const DEITADO = new THREE.PlaneGeometry(2, 2).rotateX(-Math.PI / 2);
const DE_FRENTE = new THREE.PlaneGeometry(2, 2, 1, 24);

/**
 * Chão de pontos, um por unidade, que somem longe do centro. É ele que mostra que a câmera andou.
 * O y de `posicao` é a altura do chão, e `tamanho` diz até onde vão os pontos ([18, 0, 18]).
 */
export const Piso: React.FC<Comum> = ({ posicao = [0, 0, 0], tamanho = [18, 0, 18], cor = tema.cores.grafite, visivel = true }) => {
  const raio = tamanho[0] / 2;
  return (
    <mesh visible={visivel} position={posicao} renderOrder={-2} geometry={umaVez('piso', [raio], () => pontosDoPiso(raio))}>
      <meshBasicMaterial vertexColors transparent depthWrite={false} color={cor} />
    </mesh>
  );
};

/**
 * Sombra de contato, que assenta a peça no chão. Passe a `posicao` e o `tamanho` da peça.
 *   chao    altura do chão. Sem ele, é a base da peça; se ela estiver acima, a sombra abre e clareia
 *   forca   de 0 a 1 (0.7)
 */
export const SombraPintada: React.FC<Comum & { chao?: number; forca?: number }> = ({
  posicao: [x, y, z] = [0, 0, 0],
  tamanho: [largura, altura, fundo] = [1, 1, 1],
  cor = '#000000',
  visivel = true,
  giro = [0, 0, 0],
  chao,
  forca = 0.7,
}) => {
  const base = y - altura / 2;
  const noAr = Math.max(0, base - (chao ?? base));
  const borda = Math.min(0.45, 0.12 + 0.12 * Math.min(largura, fundo)) + 0.3 * noAr;
  return (
    <mesh
      visible={visivel && forca > 0}
      position={[x, (chao ?? base) + 0.004, z]}
      rotation={[0, giro[1] * GRAU, 0]}
      renderOrder={-1}
      frustumCulled={false}
      geometry={DEITADO}
    >
      <shaderMaterial
        {...SOMBRA}
        uniforms={{
          metade: { value: [largura / 2 + 0.45 * borda, fundo / 2 + 0.45 * borda] },
          borda: { value: borda },
          forca: { value: forca / (1 + 0.9 * noAr) },
          cor: { value: new THREE.Color(cor) },
        }}
      />
    </mesh>
  );
};

/**
 * Luz que vaza de trás da peça, para o momento mais importante da cena. Passe a `posicao` e o
 * `tamanho` da peça.
 *   forca   de 0 a 1 (0.55)
 *   raio    até onde a luz chega; sem ele, um pouco além da peça
 *   chao    altura do que está em volta, por cima do qual a luz se espalha. Sem ele, é a base da peça
 */
export const Brilho: React.FC<Comum & { forca?: number; raio?: number; chao?: number }> = ({
  posicao = [0, 0, 0],
  tamanho: [x, y, z] = [1, 1, 1],
  cor = tema.cores.acerto,
  visivel = true,
  forca = 0.55,
  raio,
  chao,
}) => {
  // Metade da largura e da altura da peça na tela, com a câmera de sempre.
  const [largura, altura] = [0.354 * (x + z), 0.204 * (x + z) + 0.408 * y];
  return (
    <mesh visible={visivel && forca > 0} position={posicao} renderOrder={1} frustumCulled={false} geometry={DE_FRENTE}>
      <shaderMaterial
        {...BRILHO}
        uniforms={{
          raio: { value: raio ?? 1.35 * Math.hypot(largura, altura) },
          recuo: { value: 0.29 * (x + y + z) + 0.05 },
          chao: { value: chao === undefined ? 0.02 - y / 2 : chao + 0.02 - posicao[1] },
          forca: { value: forca },
          cor: { value: new THREE.Color(cor) },
        }}
      />
    </mesh>
  );
};

/**
 * Um número ou até duas palavras impressas na peça. Passe a `posicao` e o `tamanho` da peça.
 *   texto   o que vai escrito
 *   face    'direita', 'esquerda' ou 'cima'
 *   letra   tamanho da letra, em unidades; sem ele, a maior que cabe na face
 *   sobe    quanto o texto sobe a partir do meio da face
 */
export const TextoNaPeca: React.FC<
  Comum & { texto: string | number; face?: 'direita' | 'esquerda' | 'cima'; letra?: number; sobe?: number }
> = ({ tamanho = [1, 1, 1], cor = tema.cores.fundo, texto, face = 'direita', letra, sobe = 0, ...lugar }) => {
  const [x, y, z] = tamanho;
  const { mascara, largura } = textoEmTextura(`${texto}`);
  const rente = 0.003;
  const faces: Record<typeof face, { lados: [number, number]; onde: Vec3; vira: Vec3 }> = {
    direita: { lados: [z, y], onde: [x / 2 + rente, sobe, 0], vira: [0, Math.PI / 2, 0] },
    esquerda: { lados: [x, y], onde: [0, sobe, z / 2 + rente], vira: [0, 0, 0] },
    cima: { lados: [x, z], onde: [0, y / 2 + rente, -sobe], vira: [-Math.PI / 2, 0, 0] },
  };
  const { lados, onde, vira } = faces[face];
  const tamanhoDaLetra = letra ?? Math.min((0.86 * lados[0]) / largura, (0.86 * lados[1]) / LINHA);
  return (
    <Peca tamanho={tamanho} {...lugar}>
      <mesh
        geometry={PLANO}
        position={onde}
        rotation={vira}
        scale={[tamanhoDaLetra * largura, tamanhoDaLetra * LINHA, 1]}
        receiveShadow
      >
        <meshLambertMaterial color={cor} alphaMap={mascara} transparent depthWrite={false} />
      </mesh>
    </Peca>
  );
};
