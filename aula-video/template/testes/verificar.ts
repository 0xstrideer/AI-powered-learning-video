// Confere a aula sem abrir navegador: `npm run verificar`.
// Erro precisa de conserto, e o programa sai com 1. Aviso é para olhar com atenção na prévia.

// O three avisa que um jeito antigo de carregá-lo vai acabar. Não é assunto de quem monta a aula.
process.noDeprecation = true;

async function principal(): Promise<number> {
  const { explicar } = await import('./explicar');
  let resultado: { erros: string[]; avisos: string[]; resumo: string };
  try {
    // Carregar já roda o código das cenas, então um engano nelas pode aparecer aqui. O Root vem primeiro,
    // como no index.ts: o que só quebra naquela ordem tem de quebrar aqui, e não na nuvem.
    await import('../src/Root');
    const { conferir } = await import('./conferencias');
    resultado = conferir();
  } catch (erro) {
    resultado = { erros: [explicar(erro)], avisos: [], resumo: 'A conferência parou no primeiro erro.' };
  }

  const { erros, avisos, resumo } = resultado;
  for (const aviso of avisos) console.log(`Aviso: ${aviso}`);
  for (const erro of erros) console.log(`Erro: ${erro}`);
  const contar = (quantos: number, nome: string) => `${quantos} ${nome}${quantos === 1 ? '' : 's'}`;
  const limpo = !erros.length && !avisos.length;
  console.log(`\n${resumo}\n${limpo ? 'Tudo certo' : `${contar(erros.length, 'erro')} e ${contar(avisos.length, 'aviso')}`}.`);
  return erros.length ? 1 : 0;
}

principal().then((codigo) => process.exit(codigo));
