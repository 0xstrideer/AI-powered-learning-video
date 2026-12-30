import type { Cena } from '../tipos';
import { FichasQueSobram } from './objeto';

/** A busca abre uma ficha de cada vez, e o cartão desce de um em um. */
export const gancho: Cena = {
  planos: (t) => [{ em: t.inicio }],
  cartoes: (t) => [{ de: t.inicio, ate: t.fim, Conteudo: FichasQueSobram }],
  tons: ['erro'],
};
