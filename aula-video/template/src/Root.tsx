import type * as React from 'react';
import { Composition } from 'remotion';
import { Aula } from './Aula';
import { TELA } from './medidas';
import { aula } from './tempo';

export const Root: React.FC = () => (
  <Composition
    id="Aula"
    component={Aula}
    width={TELA.largura}
    height={TELA.altura}
    fps={aula.fps}
    durationInFrames={aula.total}
  />
);
