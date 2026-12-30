const jaDados = new Set<string>();

/**
 * Recado para quem monta a aula: sai uma vez no console, e o `npm run verificar` e a prévia mostram.
 * Não muda nada na imagem.
 */
export function avisar(mensagem: string): void {
  if (jaDados.has(mensagem)) return;
  jaDados.add(mensagem);
  console.warn(`[aula-video] ${mensagem}`);
}
