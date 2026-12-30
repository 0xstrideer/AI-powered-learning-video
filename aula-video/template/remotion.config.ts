import { Config } from '@remotion/cli/config';
import desempenho from './desempenho.json';

// Valem para o Studio e para quem chama o Remotion à mão. O renderizar.py passa as próprias opções.
Config.setEntryPoint('src/index.ts');
Config.setVideoImageFormat('jpeg');
Config.setJpegQuality(desempenho.jpeg);
// Sem placa de vídeo, troque por 'swangle'.
Config.setChromiumOpenGlRenderer('angle');
