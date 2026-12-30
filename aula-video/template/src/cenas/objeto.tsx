import type * as React from 'react';
import type { Mapa } from '../tipos';

/**
 * O objeto da aula: a maquete que é montada, usada ou consertada do primeiro ao último quadro.
 *
 * `mapa` diz onde cada peça fica depois de pronta. É por esses nomes que as cenas pedem a câmera
 * (`foco: 'caixa'`) e prendem rótulos (`ancora: 'caixa'`).
 */
export const mapa: Mapa = {};

/**
 * Fica montado o vídeo todo. Cada peça tira o próprio estado do quadro e dos tempos da aula:
 *
 *   const inicio = aula.parte('bloco-1').frases[2].inicio;
 *   const fecha = progresso(useCurrentFrame(), inicio, inicio + seg(0.8));
 *
 * Peça que ainda não entrou fica com `visivel={false}`.
 */
export const Objeto: React.FC = () => null;
