/**
 * Postura dos inimigos (0.16.7): os números e as contas, sem nada do jogo, para combat.ts, as sims e a tabela usarem os mesmos.
 */

/** o que se perde por segundo; chefe e mini-chefe se refazem mais devagar, ou a barra grande nunca encheria */
export const RECUPERA = { comum: 10, chefe: 4 };

/** ticks caído ao quebrar, e quanto mais ele fica sem acumular depois de se levantar */
export const QUEDA = { dura: 40, respiro: 30 };

/** cada quebra seguida pede +50% da barra, até +150%; depois de 20 s sem quebrar volta um degrau a cada 10 s, aos poucos */
export const RESISTE = { passo: 0.5, max: 3, espera: 400, volta: 200 };

/** quanto a barra de um chefe cresce por pessoa extra (boss/coop.ts, `COOP.postura`); a recuperação dele cresce junto, ou
 *  o grupo, que soma postura, quebraria mais cedo que quem luta sozinho */
export const GRUPO_POSTURA = 1;
/** propriedade do chefe: o fator de grupo em vigor na barra dele e na recuperação; sem ela, 1 */
export const FATOR_GRUPO = "fendas:posturaGrupo";

/** quanto a barra de chefe e mini-chefe é maior que o `fendas:postmax` gravado nele (grupo e COOP continuam por cima) */
export const FATOR_CHEFE = { elite: 2, lendario: 1.5 };

/** golpe pesado: antes 35 + 2 por ponto de Força */
export const PESADO = { base: 36, porForca: 0.5, teto: 40, depois: 0.25 };
export const pesado = (forca: number) => PESADO.base + PESADO.porForca * Math.min(forca, PESADO.teto) + PESADO.depois * Math.max(0, forca - PESADO.teto);

/** espadona, foice e alabarda, nos golpes da própria arma */
export const DUAS_MAOS = { mult: 1.2, tipos: ["greatsword", "scythe", "halberd"] };
export const multDaArma = (tipo: string) => (DUAS_MAOS.tipos.includes(tipo) ? DUAS_MAOS.mult : 1);

/** artefato flutuante: tira esta parte da postura que tirava */
export const ARTEFATO = 0.5;

/** parry em chefe: esta parte da barra sem a resistência (comum quebra na hora) */
export const APARA_CHEFE = 1 / 3;

export interface EstadoPostura {
  post: number;
  postT: number;
  stunUntil: number;
  /** degraus de resistência na hora da última quebra, e quando ela foi */
  degraus?: number;
  quebrouEm?: number;
}

export function degraus(m: EstadoPostura, t: number): number {
  if (!m.degraus || m.quebrouEm === undefined) return 0;
  return Math.max(0, m.degraus - Math.max(0, t - m.quebrouEm - RESISTE.espera) / RESISTE.volta);
}

/** o limite deste inimigo agora */
export const limite = (base: number, m: EstadoPostura, t: number) => base * (1 + RESISTE.passo * degraus(m, t));

export function quebra(m: EstadoPostura, t: number) {
  m.degraus = Math.min(RESISTE.max, degraus(m, t) + 1);
  m.quebrouEm = t;
  m.post = 0;
  m.stunUntil = t + QUEDA.dura;
}

/** soma postura; devolve true se este golpe quebrou */
export function acumula(m: EstadoPostura, t: number, quanto: number, base: number, recupera: number): boolean {
  m.post = Math.max(0, m.post - ((t - m.postT) / 20) * recupera);
  m.postT = t;
  if (t < m.stunUntil) return false;
  // o instante de quem acabou de se levantar: só vale depois de uma quebra pela postura
  if (m.quebrouEm !== undefined && m.stunUntil === m.quebrouEm + QUEDA.dura && t < m.stunUntil + QUEDA.respiro) return false;
  m.post += quanto;
  if (m.post < limite(base, m, t)) return false;
  quebra(m, t);
  return true;
}
