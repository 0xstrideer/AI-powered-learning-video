import { readdirSync, readFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { createElement, type FC } from 'react';
import * as THREE from 'three';
import desempenho from '../desempenho.json';
import { montagem } from '../src/cenas';
import { Cabecalho } from '../src/componentes/Cabecalho';
import { Legenda } from '../src/componentes/Legenda';
import { Rotulo } from '../src/componentes/Rotulo';
import {
  areaCoberta,
  cartoesDaAula,
  janelaEm,
  pontoDaAncora,
  posicaoDoRotulo,
  type RotuloPronto,
  rotulosDaAula,
  seTocam,
  silhueta,
} from '../src/layout';
import { LIVRE, PALCO, type Ponto, type Retangulo } from '../src/medidas';
import { aula, parteEm, seg, telas } from '../src/tempo';
import type { Caixa, Vec3 } from '../src/tipos';
import { aplicarCamera, aproximacao, caixasDoMapa, cameraEm, planoEm, type PlanoPronto, planosDaAula, projetar } from '../src/tres-d/camera';
import { type MaqueteMontada, montarHtml, montarMaquete } from './cena';
import { explicar } from './explicar';

const erros: string[] = [];
const avisos: string[] = [];
const jaDitos = new Set<string>();

/** O mesmo problema costuma se repetir em vários quadros. Com a mesma `chave`, só sai o primeiro. */
function anotar(lista: string[], texto: string, chave = texto): void {
  if (jaDitos.has(chave)) return;
  jaDitos.add(chave);
  lista.push(texto);
}

const noQuadro = (quadro: number) => `Parte "${parteEm(quadro).id}", quadro ${quadro}`;
const decimal = (numero: number) => numero.toFixed(1).replace('.', ',');

function comecoMeioEFim(de: number, ate: number): number[] {
  return ate < de ? [] : [...new Set([de, Math.floor((de + ate) / 2), ate])];
}

export function conferir(): { erros: string[]; avisos: string[]; resumo: string } {
  const conferencias = [
    conferirTempos,
    conferirCenas,
    conferirCodigo,
    conferirProjecao,
    conferirPlanos,
    conferirRotulos,
    conferirTextos,
    conferirMaquete,
  ];
  for (const conferencia of conferencias) {
    try {
      conferencia();
    } catch (erro) {
      anotar(erros, explicar(erro));
    }
  }
  const contar = (lista: () => unknown[]) => {
    try {
      return lista().length;
    } catch {
      return '?';
    }
  };
  const resumo =
    `Partes: ${aula.partes.length}. Quadros: ${aula.total}. Planos: ${contar(planosDaAula)}. ` +
    `Rótulos e selos: ${contar(rotulosDaAula)}. Cartões: ${contar(cartoesDaAula)}.`;
  return { erros, avisos, resumo };
}

// ---------------------------------------------------------------------------
// Dados e código
// ---------------------------------------------------------------------------

function conferirTempos(): void {
  let fim = 0;
  for (const parte of aula.partes) {
    if (parte.inicio !== fim || parte.fim <= parte.inicio) {
      anotar(erros, `A parte "${parte.id}" vai do quadro ${parte.inicio} ao ${parte.fim}, e devia começar no ${fim}. Rode o narrar.py de novo.`);
    }
    fim = parte.fim;
  }
  if (fim !== aula.total) {
    anotar(erros, `As partes somam ${fim} quadros, e o vídeo tem ${aula.total}. Rode o narrar.py de novo.`);
  }
  if (new Set(aula.partes.map((parte) => parte.id)).size < aula.partes.length) {
    anotar(erros, 'Há duas partes com o mesmo id no narrado.json. Rode o narrar.py de novo.');
  }
}

function conferirCenas(): void {
  const { cenas, mapa } = montagem;
  for (const id of Object.keys(cenas)) {
    if (!aula.partes.some((parte) => parte.id === id)) {
      const existem = aula.partes.map((parte) => parte.id).join(', ');
      anotar(erros, `cenas/index.ts tem a cena "${id}", e a aula não tem essa parte. As que existem: ${existem}.`);
    }
  }
  for (const { id, frases } of aula.partes) {
    if (!cenas[id]) {
      anotar(avisos, `A parte "${id}" está sem cena e vai aparecer na visão geral. Crie src/cenas/${id}.tsx e junte em src/cenas/index.ts.`);
    } else if ((cenas[id].tons?.length ?? 0) > frases.length) {
      anotar(avisos, `A cena "${id}" tem mais cores em \`tons\` do que frases. É uma cor por frase, na ordem.`);
    }
  }
  if (!Object.keys(mapa).length) {
    anotar(avisos, 'O mapa de peças está vazio, então não há o que a câmera enquadrar. Preencha `mapa` em src/cenas/objeto.tsx.');
  }
  for (const [nome, { centro, tamanho }] of Object.entries(mapa)) {
    if (![...centro, ...tamanho].every(Number.isFinite) || tamanho.some((lado) => lado < 0)) {
      anotar(erros, `A peça "${nome}" tem no mapa uma medida que não é número ou é negativa.`);
    }
  }
}

/** O que muda de um quadro para outro só pode vir do número do quadro, e nada pode vir da internet. */
const PROIBIDOS: [RegExp, string][] = [
  [/\bMath\.random\b/, "o sorteio muda a cada quadro. Use random('nome'), do Remotion"],
  [/\b(Date\.now|new Date|performance\.now)\b/, 'o relógio não anda junto com o vídeo. Use useCurrentFrame()'],
  [/\buseFrame\b/, 'no render ele não roda na ordem. Use useCurrentFrame()'],
  [/\b(setTimeout|setInterval|requestAnimationFrame)\b/, 'o render não espera. Use useCurrentFrame()'],
  [/["'`(]https?:\/\/(?!www\.w3\.org)/, 'nada pode vir da internet no render. Ponha o arquivo em public/ e use staticFile()'],
];

function conferirCodigo(): void {
  const pasta = resolve(__dirname, '../src/cenas');
  for (const nome of readdirSync(pasta, { recursive: true, encoding: 'utf-8' })) {
    if (!/\.tsx?$/.test(nome)) continue;
    readFileSync(join(pasta, nome), 'utf-8')
      .split('\n')
      .forEach((linha, i) => {
        if (/^\s*(\/\/|\/?\*)/.test(linha)) return;
        for (const [padrao, motivo] of PROIBIDOS) {
          const achado = linha.match(padrao)?.[0];
          if (achado) anotar(erros, `src/cenas/${nome.replaceAll('\\', '/')}, linha ${i + 1}: tem "${achado}", e ${motivo}.`);
        }
      });
  }
}

// ---------------------------------------------------------------------------
// Câmera
// ---------------------------------------------------------------------------

/** O rótulo usa `projetar`, e o 3D usa a câmera do three. Os dois têm de cair no mesmo pixel. */
function conferirProjecao(): void {
  const camera = new THREE.OrthographicCamera();
  const pontos: Vec3[] = [
    [0, 0, 0],
    ...caixasDoMapa().map(({ centro, tamanho }) => centro.map((v, i) => v + tamanho[i] / 2) as Vec3),
  ];
  const quadros = planosDaAula().flatMap((plano) => [plano.em, Math.floor((plano.em + plano.chega) / 2), plano.chega]);
  for (const quadro of new Set([...quadros, aula.total - 1])) {
    const estado = cameraEm(quadro);
    aplicarCamera(camera, estado);
    for (const ponto of pontos) {
      const conta = projetar(ponto, estado);
      const tela = new THREE.Vector3(...ponto).project(camera);
      const x = PALCO.x + ((tela.x + 1) / 2) * PALCO.largura;
      const y = PALCO.y + ((1 - tela.y) / 2) * PALCO.altura;
      if (!(Math.hypot(x - conta.x, y - conta.y) < 0.05)) {
        anotar(erros, `${noQuadro(quadro)}: os rótulos e o 3D não estão na mesma câmera. Confira src/tres-d/camera.ts.`, 'projecao');
      }
    }
  }
}

function retanguloDe(caixas: Caixa[], quadro: number): Retangulo {
  const cantos = caixas.flatMap((caixa) => silhueta(caixa, cameraEm(quadro)));
  const xs = cantos.map((canto) => canto.x);
  const ys = cantos.map((canto) => canto.y);
  const [x, y] = [Math.min(...xs), Math.min(...ys)];
  return { x, y, largura: Math.max(...xs) - x, altura: Math.max(...ys) - y };
}

/** Quantos px o retângulo passa do espaço livre naquele quadro. */
function sobraDe({ x, y, largura, altura }: Retangulo, quadro: number): number {
  const { topo, base } = janelaEm(quadro);
  return Math.max(LIVRE.x - x, x + largura - (LIVRE.x + LIVRE.largura), topo - y, y + altura - base);
}

function nomeDoFoco(plano: PlanoPronto): string {
  const nomes = plano.foco.map((caixa) => Object.entries(montagem.mapa).find(([, outra]) => outra === caixa)?.[0]);
  return nomes.every((nome) => nome !== undefined) ? `"${nomes.join('", "')}"` : 'a caixa pedida';
}

const fimDoPlano = (i: number) => (planosDaAula()[i + 1]?.em ?? aula.total) - 1;

function conferirPlanos(): void {
  planosDaAula().forEach((plano, i) => {
    // Sem foco e com `vezes`, a pessoa pediu para cortar a maquete.
    if (!plano.foco.length && plano.vezes !== undefined) return;
    const oQue = plano.foco.length ? nomeDoFoco(plano) : 'a maquete inteira';
    for (const quadro of comecoMeioEFim(plano.chega, fimDoPlano(i))) {
      const tela = retanguloDe(plano.foco.length ? plano.foco : caixasDoMapa(), quadro);
      const sobra = sobraDe(tela, quadro);
      // Escrito assim para pegar também o que não é número.
      if (sobra <= 2) continue;
      const cabe = aproximacao(plano, quadro) * Math.min(LIVRE.largura / tela.largura, janelaEm(quadro).altura / tela.altura);
      anotar(
        erros,
        `${noQuadro(quadro)}: ${oQue} passa ${Math.ceil(sobra)} px do espaço livre. ` +
          `Use \`vezes: ${Math.floor(cabe * 20) / 20}\` ou menos, ou um foco menor.`,
        `plano-${i}`,
      );
    }
    const vezes = aproximacao(plano, plano.chega);
    if (plano.foco.length && vezes > 1.05 && vezes < 1.45) {
      anotar(avisos, `${noQuadro(plano.chega)}: a câmera aproxima só ${decimal(vezes)} vez até ${oQue}, e isso parece erro. Passe de 1,5 ou fique na visão geral.`);
    }
  });
}

// ---------------------------------------------------------------------------
// Rótulos
// ---------------------------------------------------------------------------

const nomeDoRotulo = ({ selo, dados }: RotuloPronto) =>
  selo ? `o selo de ${dados.tom === 'erro' ? 'erro' : 'certo'}` : `o rótulo "${dados.titulo}"`;

function conferirRotulos(): void {
  const rotulos = rotulosDaAula();
  rotulos.forEach((rotulo, i) => {
    const { dados, de, ate, selo, parte, largura, altura } = rotulo;
    const nome = nomeDoRotulo(rotulo);
    if (selo && dados.tom !== 'acerto' && dados.tom !== 'erro') {
      anotar(erros, `Parte "${parte.id}": há um rótulo sem \`titulo\` e sem \`tom\`. Escreva o título ou diga se o selo é de 'acerto' ou de 'erro'.`);
    }
    for (const quadro of comecoMeioEFim(de, ate - 1)) {
      const { ancora, caixa } = posicaoDoRotulo(rotulo, quadro);
      if (!(sobraDe({ ...ancora, largura: 0, altura: 0 }, quadro) <= 2)) {
        anotar(erros, `${noQuadro(quadro)}: ${nome} aponta para fora do espaço livre. Espere a câmera chegar ou mude a âncora.`, `ancora-${i}`);
      }
      if (!(sobraDe(caixa, quadro) <= 1)) {
        anotar(erros, `${noQuadro(quadro)}: ${nome} não cabe no espaço livre.`, `caixa-${i}`);
      }
      for (const outro of rotulos.slice(i + 1)) {
        if (quadro < outro.de || quadro >= outro.ate) continue;
        if (seTocam(caixa, posicaoDoRotulo(outro, quadro).caixa)) {
          anotar(erros, `${noQuadro(quadro)}: ${nome} e ${nomeDoRotulo(outro)} se encostam. Mostre um por vez ou mude o \`lado\`.`, `encosta-${i}-${outro.chave}`);
        }
      }
    }
    if (selo) return;

    const meio = Math.floor((de + ate) / 2);
    const { caixa } = posicaoDoRotulo(rotulo, meio);
    const cobre = planoEm(meio).foco.reduce((soma, peca) => soma + areaCoberta(silhueta(peca, cameraEm(meio)), caixa), 0);
    if (cobre > 0.35 * largura * altura) {
      anotar(avisos, `${noQuadro(meio)}: ${nome} fica em cima da peça em foco. Mude o \`lado\` ou diminua \`vezes\`.`);
    }
    const letras = `${dados.titulo}${dados.texto ?? ''}`.length;
    const pede = Math.max(1, 0.3 + letras / 15);
    const fica = (ate - de) / aula.fps - 10 / 30;
    if (fica < pede) {
      anotar(avisos, `${noQuadro(de)}: ${nome} fica ${decimal(fica)} s no ar e pede ${decimal(pede)} s de leitura.`);
    }
    const juntos = rotulos.filter((outro) => !outro.selo && outro.de <= meio && meio < outro.ate).length;
    const limite = parte.tipo === 'recapitulacao' ? 5 : 1;
    if (juntos > limite) {
      anotar(avisos, `${noQuadro(meio)}: são ${juntos} rótulos ao mesmo tempo, e nesta parte o limite é ${limite}.`, `juntos-${parte.id}`);
    }
  });
}

// ---------------------------------------------------------------------------
// Textos em HTML: montar mostra se quebra e se algum texto encolheu demais
// ---------------------------------------------------------------------------

function conferirTexto(quadro: number, conteudo: FC | ReturnType<typeof createElement>, lista: string[], nome: string): void {
  const avisar = console.warn;
  console.warn = (mensagem: unknown) => {
    const texto = String(mensagem).replace('[aula-video] ', '');
    // O mesmo texto pode encolher mais num quadro que em outro: sem os números, a chave é uma só.
    anotar(lista, `${noQuadro(quadro)}: ${texto}`, texto.replace(/\d+/g, ''));
  };
  try {
    montarHtml(quadro, typeof conteudo === 'function' ? createElement(conteudo) : conteudo);
  } catch (erro) {
    const motivo = explicar(erro);
    anotar(erros, `${noQuadro(quadro)}: ${nome} quebrou. ${motivo}`, motivo);
  } finally {
    console.warn = avisar;
  }
}

function conferirTextos(): void {
  // Tema, título e legenda são do roteiro que a pessoa aprovou. Por isso só avisam.
  for (const parte of aula.partes) conferirTexto(parte.fim - 1, Cabecalho, avisos, 'o cabeçalho');
  for (const tela of telas) conferirTexto(tela.fim - 1, Legenda, avisos, 'a legenda');
  for (const { id, indice, frases } of aula.partes) {
    frases.forEach(({ texto, destaque }, i) => {
      const achado = telas.some((tela) => tela.parte === indice && tela.frase === i && tela.abre !== null);
      if (destaque && !achado) anotar(avisos, `Parte "${id}": o destaque "${destaque}" não foi achado em "${texto}".`);
    });
  }
  for (const rotulo of rotulosDaAula()) {
    const quadro = Math.floor((rotulo.de + rotulo.ate) / 2);
    conferirTexto(quadro, createElement(Rotulo, { rotulo }), erros, nomeDoRotulo(rotulo));
  }
  for (const { Conteudo, entra, sai } of cartoesDaAula()) {
    // O número muda no meio do caminho, então vale montar todos os quadros. É rápido.
    for (let quadro = entra ?? 0; quadro < (sai ?? aula.total); quadro++) {
      conferirTexto(quadro, Conteudo, erros, 'um cartão');
    }
    const fica = ((sai ?? aula.total) - (entra ?? 0)) / aula.fps;
    if (fica < 1) anotar(avisos, `${noQuadro(entra ?? 0)}: um cartão fica só ${decimal(fica)} s no ar. Não dá tempo de ler.`);
  }
}

// ---------------------------------------------------------------------------
// Maquete
// ---------------------------------------------------------------------------

function quadrosDeAmostra(): number[] {
  const quadros = [0, aula.total - 1];
  planosDaAula().forEach((plano, i) => quadros.push(...comecoMeioEFim(plano.chega, fimDoPlano(i))));
  for (const { de, ate } of rotulosDaAula()) quadros.push(...comecoMeioEFim(de + seg(10 / 30), ate - 1));
  for (const { frases } of aula.partes) {
    for (const { palavras, fim } of frases) quadros.push(...palavras.map((palavra) => palavra.inicio), fim);
  }
  return [...new Set(quadros.map(Math.round))].filter((quadro) => quadro >= 0 && quadro < aula.total).sort((a, b) => b - a);
}

function conferirMaquete(): void {
  const planos = planosDaAula();
  const apareceu = planos.map((plano) => plano.foco.map(() => false));
  const tapados = new Map(rotulosDaAula().map((rotulo) => [rotulo, true]));

  // Anda de trás para a frente: no render, as abas também abrem fora de ordem.
  let viajante: MaqueteMontada | null = null;
  for (const quadro of quadrosDeAmostra()) {
    let maquete: MaqueteMontada;
    try {
      maquete = montarMaquete(quadro);
      if (viajante) viajante.irPara(quadro);
      else viajante = montarMaquete(quadro);
    } catch (erro) {
      const motivo = explicar(erro);
      anotar(erros, `${noQuadro(quadro)}: o 3D quebrou. ${motivo}`, motivo);
      viajante = null;
      continue;
    }

    conferirRetratos(quadro, maquete.retrato(), viajante.retrato());

    const { desenhos, triangulos } = maquete.custo();
    if (desenhos > desempenho.maxDesenhos || triangulos > desempenho.maxTriangulos) {
      anotar(
        avisos,
        `${noQuadro(quadro)}: a cena está pesada, com ${desenhos} desenhos (limite ${desempenho.maxDesenhos}) e ${triangulos} triângulos ` +
          `(limite ${desempenho.maxTriangulos}). Junte peças iguais numa Grade ou esconda o que não aparece.`,
        `pesada-${parteEm(quadro).id}`,
      );
    }

    const plano = planos.indexOf(planoEm(quadro));
    if (quadro >= planos[plano].chega) {
      planos[plano].foco.forEach((caixa, k) => {
        apareceu[plano][k] ||= seVe(maquete, caixa, quadro);
      });
    }
    for (const rotulo of tapados.keys()) {
      if (quadro < rotulo.de || quadro >= rotulo.ate) continue;
      if (ancoraAparece(maquete, rotulo, quadro)) tapados.set(rotulo, false);
    }
    maquete.desmontar();
  }

  apareceu.forEach((caixas, i) =>
    caixas.forEach((aparece, k) => {
      if (aparece || fimDoPlano(i) < planos[i].chega) return;
      const nome = nomeDoFoco({ ...planos[i], foco: [planos[i].foco[k]] });
      anotar(avisos, `${noQuadro(planos[i].chega)}: a câmera vai até ${nome}, e nada aparece ali. Ou a peça ainda não entrou, ou outra está na frente, ou o \`mapa\` está errado.`);
    }),
  );
  for (const [rotulo, tapado] of tapados) {
    if (tapado) anotar(avisos, `${noQuadro(rotulo.de)}: ${nomeDoRotulo(rotulo)} aponta para um lugar onde não aparece peça. Confira a âncora.`);
  }
}

/** Montar direto num quadro ou chegar nele vindo de outro tem de dar a mesma imagem. */
function conferirRetratos(quadro: number, direto: ReturnType<MaqueteMontada['retrato']>, vindo: ReturnType<MaqueteMontada['retrato']>): void {
  const semNumero = direto.find(({ valores }) => !valores.every(Number.isFinite));
  if (semNumero) {
    anotar(erros, `${noQuadro(quadro)}: a peça ${semNumero.nome} tem posição, tamanho ou cor que não é número.`, `nan-${semNumero.nome}`);
    return;
  }
  const diferente = direto.find(({ valores }, i) => {
    const outros = vindo[i]?.valores;
    return outros?.length !== valores.length || valores.some((valor, k) => Math.abs(valor - outros[k]) > 1e-4);
  });
  if (diferente || direto.length !== vindo.length) {
    anotar(
      erros,
      `${noQuadro(quadro)}: a maquete muda conforme o quadro que veio antes${diferente ? ` (peça ${diferente.nome})` : ''}. ` +
        'Tire tudo de useCurrentFrame(), sem guardar nada de um quadro para outro nem sortear.',
      'memoria',
    );
  }
}

/** Algum pedaço da peça aparece? Olha do meio para fora, em pontos espalhados pelo contorno dela. */
function seVe(maquete: MaqueteMontada, caixa: Caixa, quadro: number): boolean {
  const { x, y, largura, altura } = retanguloDe([caixa], quadro);
  const passos = [0.5, 0.4, 0.6, 0.3, 0.7, 0.2, 0.8, 0.1, 0.9];
  const perto = new THREE.Box3().setFromCenterAndSize(new THREE.Vector3(...caixa.centro), new THREE.Vector3(...caixa.tamanho));
  const chao = perto.min.y + 0.2 * caixa.tamanho[1];
  perto.expandByScalar(0.15);
  // Embaixo, o que aparece pode ser a base onde a peça se apoia. Em cima, a peça em destaque sobe até 0,9.
  perto.min.y = chao;
  perto.max.y += 1;
  return passos.some((v) =>
    passos.some((u) => {
      const ponto = maquete.tocar({ x: x + u * largura, y: y + v * altura });
      return ponto !== null && perto.containsPoint(ponto);
    }),
  );
}

/** Há peça debaixo do anel do rótulo? */
function ancoraAparece(maquete: MaqueteMontada, rotulo: RotuloPronto, quadro: number): boolean {
  const ancora = new THREE.Vector3(...pontoDaAncora(rotulo, quadro));
  const { x, y } = posicaoDoRotulo(rotulo, quadro).ancora;
  const pontos: Ponto[] = [{ x, y }];
  for (let i = 0; i < 8; i++) {
    const angulo = (i * Math.PI) / 4;
    pontos.push({ x: x + 13 * Math.cos(angulo), y: y + 13 * Math.sin(angulo) });
  }
  return pontos.some((ponto) => (maquete.tocar(ponto)?.distanceTo(ancora) ?? Infinity) < 0.6);
}
