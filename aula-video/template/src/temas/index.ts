import * as THREE from 'three';
import { narrado } from '../tempo';
import type { Tom } from '../tipos';
import { escuro } from './escuro';

export type Tema = typeof escuro;

/** O nome é o do campo `estilo` do roteiro, e cada tema tem um arquivo com esse nome nesta pasta. */
const temas: Record<string, Tema> = { escuro };

function escolher(): Tema {
  const tema = temas[narrado.estilo];
  if (!tema) {
    throw new Error(
      `O estilo "${narrado.estilo}" ainda não existe. Use um destes no roteiro.json: ${Object.keys(temas).join(', ')}.`,
    );
  }
  return tema;
}

export const tema: Tema = escolher();

export function corDoTom(tom: Tom = 'destaque'): string {
  return tom === 'neutro' ? tema.cores.texto : tema.cores[tom];
}

/** A cor com menos luz, na mesma conta do 3D: com 0.56 sai a face da direita de uma peça. */
export function comLuz(cor: string, luz: number): string {
  return `#${new THREE.Color(cor).multiplyScalar(luz).getHexString()}`;
}
