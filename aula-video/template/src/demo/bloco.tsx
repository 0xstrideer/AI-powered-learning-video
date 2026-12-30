import { quandoDiz } from '../tempo';
import type { Cena } from '../tipos';
import { caixaDaFicha, FICHA, ficha, FichasQueSobram, PROCURADA, q, SUBIDA } from './objeto';

/** A ficha do meio abre e responde; metade das outras desce, e depois metade das que sobraram. */
export const bloco: Cena = {
  planos: (t) => {
    const [x, y, z] = caixaDaFicha(33, SUBIDA).centro;
    return [
      // Mira um pouco à frente da ficha: ela fica à esquerda do meio, e sobra lugar para o rótulo.
      { em: t.inicio, foco: { centro: [x + 0.23, y, z], tamanho: [0.55, FICHA[1], FICHA[2]] }, vezes: 2.25, dura: q(27) },
      { em: quandoDiz(t, 'metade') - q(3), foco: caixaDaFicha(PROCURADA, 0.55), vezes: 2.45, dura: q(18) },
    ];
  },
  rotulos: (t) => [
    {
      de: t.inicio + q(27),
      ate: quandoDiz(t, 'metade') + q(1),
      // O canto de cima da ficha, do lado direito da tela, acompanhando a subida.
      ancora: (quadro) => [caixaDaFicha(33).centro[0], 1.3 + ficha(33, quadro).sobe, 0.02 - FICHA[2] / 2],
      titulo: 'Em ordem',
      texto: '46 vem depois',
    },
  ],
  cartoes: (t) => [{ de: t.inicio, ate: t.fim, Conteudo: FichasQueSobram }],
  tons: ['destaque', 'destaque'],
};
