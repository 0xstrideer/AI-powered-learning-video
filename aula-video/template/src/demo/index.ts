import type { Montagem } from '../tipos';
import { bloco } from './bloco';
import { gancho } from './gancho';
import { mapa, Objeto } from './objeto';
import { recapitulacao } from './recapitulacao';

export const montagem: Montagem = {
  mapa,
  Objeto,
  cenas: { gancho, bloco, recapitulacao },
};
