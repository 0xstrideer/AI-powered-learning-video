import type { Montagem } from '../tipos';
import { mapa, Objeto } from './objeto';

/**
 * Uma cena por parte da aula. O nome é o `id` da parte no narrado.json, e o arquivo tem o mesmo nome:
 *
 *   import { bloco1 } from './bloco-1';
 *   cenas: { 'bloco-1': bloco1 }
 *
 * Parte sem cena também aparece, na visão geral, e o `npm run verificar` avisa.
 */
export const montagem: Montagem = {
  mapa,
  Objeto,
  cenas: {},
};
