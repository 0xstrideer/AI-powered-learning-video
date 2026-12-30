import { cancelRender, continueRender, delayRender, registerRoot } from 'remotion';
import { carregarFontes } from './fontes';
import { Root } from './Root';

// A aula só é montada com as fontes prontas. Além do texto, há peças que escrevem em textura, e
// textura desenhada com a fonte errada fica errada até o fim.
const espera = delayRender('Carregando as fontes');
carregarFontes()
  .then(() => {
    registerRoot(Root);
    continueRender(espera);
  })
  .catch((erro) => cancelRender(erro));
