import type { Vec3 } from '../tipos';

/** Os nomes e os usos estão no estilo.md, seção 3. */
export const escuro = {
  cores: {
    // tela
    fundo: '#0b0b0d',
    luz: '#20242d',
    superficie: '#14161b',
    contorno: '#343a45',
    texto: '#f6f4f1',
    apoio: '#a9aeb9',
    apagado: '#5b616e',
    destaque: '#e8825a',
    acerto: '#5ee0a4',
    erro: '#e5304b',
    gomoApagado: '#272b34',
    fundoErro: '#2b171d',
    fundoAcerto: '#182b25',
    // peças
    papel: '#d3d9e3',
    aco: '#8f98a8',
    grafite: '#4a5160',
    base: '#343a46',
    visto: '#59606e',
    fora: '#2a2f39',
  },
  /** Para separar grupos, nesta ordem e sempre com nome escrito. */
  grupos: ['#497ef7', '#f7d13f', '#45cae8', '#af7ac4'],
  fontes: { texto: 'Archivo', codigo: 'IBM Plex Mono' },
  /** Mancha clara atrás do palco, em px da tela. */
  clarao: { x: 540, y: 800, raioX: 760, raioY: 640 },
  /** Com `flat`, a face de cima sai na cor da tabela, a da direita com 56% e a da esquerda com 30%. */
  luz: {
    ambiente: 0.69,
    direta: 2.69,
    direcao: [4, 9.1, 0.9] as Vec3,
    /** Quanto a sombra tira da luz direta: 0 não aparece, 1 tira tudo. */
    sombra: 0.7,
  },
};
