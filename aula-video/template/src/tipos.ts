import type * as React from 'react';

// ---------------------------------------------------------------------------
// narrado.json: quem escreve é o narrar.py. Tempos em segundos absolutos.
// ---------------------------------------------------------------------------

export type TipoDeParte = 'gancho' | 'mapa' | 'bloco' | 'erro' | 'detalhe' | 'recapitulacao';

/** Palavra do `texto`, não da `fala`. */
export type Palavra = { texto: string; inicio: number; fim: number };

export type Frase = {
  texto: string;
  fala: string | null;
  destaque: string | null;
  /** "audio/p01-f01.wav" */
  audio: string | null;
  inicio: number;
  duracao: number;
  palavras: Palavra[];
};

export type Parte = {
  id: string;
  tipo: TipoDeParte;
  titulo: string;
  cena: string;
  inicio: number;
  fim: number;
  frases: Frase[];
};

export type Narrado = {
  tema: string;
  estilo: string;
  formato: string;
  voz: string;
  velocidade: number;
  duracao_alvo: number;
  /** "audio/aula.wav" */
  audio: string | null;
  duracao: number;
  partes: Parte[];
};

// ---------------------------------------------------------------------------
// Cenas: tudo daqui para baixo conta em quadros absolutos do vídeo.
// ---------------------------------------------------------------------------

export type Vec3 = [number, number, number];
export type Tom = 'destaque' | 'acerto' | 'erro' | 'neutro';
export type Caixa = { centro: Vec3; tamanho: Vec3 };

/** Nome da peça -> onde ela fica. */
export type Mapa = Record<string, Caixa>;

/** `fim` já é do próximo. */
export type Trecho = { inicio: number; fim: number };

export type TempoDaFrase = Trecho & {
  texto: string;
  destaque: string | null;
  palavras: (Trecho & { texto: string })[];
};

export type TempoDaParte = Trecho & {
  id: string;
  tipo: TipoDeParte;
  titulo: string;
  indice: number;
  frases: TempoDaFrase[];
};

/** Uma parada da câmera. */
export type Plano = {
  em: number;
  /** Peça, grupo de peças ou caixa. Sem foco, visão geral. */
  foco?: string | string[] | Caixa;
  /** Zoom em relação à visão geral. Sem ele, a câmera chega até o foco caber bem. */
  vezes?: number;
  /** 45 */
  azimute?: number;
  /** 35.26 */
  elevacao?: number;
  /** seg(0.9) */
  dura?: number;
};

export type DadosRotulo = {
  de: number;
  ate: number;
  /** Nome da peça (vale o topo dela), ponto fixo ou ponto que anda. */
  ancora: string | Vec3 | ((quadro: number) => Vec3);
  /** Sem `titulo`, sai só o selo: X com `tom: 'erro'`, visto com `tom: 'acerto'`. */
  titulo?: string;
  texto?: string;
  lado?: 'esquerda' | 'direita';
  tom?: Tom;
};

/** `Conteudo` usa <CartaoDado> ou <CertoErrado>. A entrada e a saída são por conta do Aula.tsx. */
export type Cartao = { de: number; ate: number; Conteudo: React.FC };

export type Cena = {
  planos: (t: TempoDaParte) => Plano[];
  rotulos?: (t: TempoDaParte) => DadosRotulo[];
  cartoes?: (t: TempoDaParte) => Cartao[];
  /** Cor da palavra em destaque na legenda, por frase. */
  tons?: Tom[];
  /** 3D que só existe nesta parte. */
  Efeito?: React.FC<{ t: TempoDaParte }>;
};

/** `montagem`, em cenas/index.ts */
export type Montagem = { mapa: Mapa; Objeto: React.FC; cenas: Record<string, Cena> };

export type EstadoCamera = {
  alvo: Vec3;
  /** Pixels por unidade. */
  zoom: number;
  azimute: number;
  elevacao: number;
  /** Altura da tela em que o alvo aparece. */
  centroY: number;
};
