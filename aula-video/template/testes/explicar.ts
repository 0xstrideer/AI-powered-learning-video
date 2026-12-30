/** A mensagem do erro e a linha da cena em que ele aconteceu. */
export function explicar(erro: unknown): string {
  if (!(erro instanceof Error)) return String(erro);
  const cedo = erro.message.match(/^Cannot access '(.+)' before initialization$/)?.[1];
  const lugares = (erro.stack ?? '')
    .split('\n')
    .filter((linha) => !linha.includes('node_modules'))
    // A lista também traz o arquivo que exporta o valor. O que interessa é quem tentou usar.
    .filter((linha) => !cedo || !(linha.includes(`Object.${cedo} `) || linha.includes(`[as ${cedo}]`)))
    .map((linha) => linha.match(/[\\/](src[\\/][^():]+:\d+):\d+\)?$/)?.[1].replaceAll('\\', '/'))
    .filter((lugar) => lugar !== undefined);
  // Os erros escritos no template já dizem o que fazer. Só os inesperados precisam da linha dele.
  const inesperado = erro.constructor !== Error;
  const lugar = lugares.find((l) => l.startsWith('src/cenas/')) ?? (inesperado ? lugares[0] : undefined);
  const mensagem = cedo
    ? `"${cedo}" foi usado antes de existir. Declare antes de usar ou, se vem de outro arquivo, use só dentro de uma função.`
    : erro.message;
  return lugar ? `${mensagem} (${lugar})` : mensagem;
}
