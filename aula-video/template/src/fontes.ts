// Só o index.ts importa este arquivo: fora do navegador não há fontes, e o verificar.ts pararia aqui.
import '@fontsource/archivo/500.css';
import '@fontsource/archivo/600.css';
import '@fontsource/archivo/700.css';
import '@fontsource/archivo/800.css';
import '@fontsource/ibm-plex-mono/600.css';

const USADAS = ['500 32px Archivo', '600 32px Archivo', '700 32px Archivo', '800 32px Archivo', '600 32px "IBM Plex Mono"'];

/**
 * Cada peso vem em vários arquivos, e o navegador só busca o das letras que aparecem. Estas duas
 * trazem o português e os outros alfabetos latinos.
 */
const AMOSTRA = 'aā';

export async function carregarFontes(): Promise<void> {
  const carregadas = await Promise.all(USADAS.map((fonte) => document.fonts.load(fonte, AMOSTRA)));
  const faltou = USADAS.filter((_, i) => carregadas[i].length === 0);
  if (faltou.length) {
    throw new Error(`Estas fontes não carregaram: ${faltou.join(', ')}. Rode "npm ci" na pasta do projeto e tente de novo.`);
  }
}
