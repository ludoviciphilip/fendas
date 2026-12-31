/** Técnicas das cordas (0.16.13): arco curto, arco longo, arco de roldanas e besta. Efeitos: prefixo `tc_` (scripts/vfx_tiro_cordas.py). */
import { comeca, registra } from "./tiro_util";

/** corpo mínimo: toca o clipe e termina limpo */
const minimo = (id: string, dura: number) => (p: Parameters<typeof comeca>[0]) => {
  const u = comeca(p, id, { dura, preparo: 8 });
  u?.gesto();
  return !!u;
};

// EQUIPE: trocar `minimo(...)` pela técnica
registra("revoo_curto", "Use quando o inimigo chegar perto demais: você salta para trás e, no ar, solta três flechas em leque no alvo. Não pula para dentro de buraco nem de parede.", minimo("revoo_curto", 16));
// EQUIPE
registra("prego_longo", "Use para tirar um inimigo do caminho: depois de firmar a mira, uma flecha pesada o leva para trás e o prega na parede. Bater na parede fere mais; os grandes só sentem o golpe.", minimo("prego_longo", 28));
// EQUIPE
registra("quatro_voltas", "Use contra vários: a flecha salta de um inimigo a outro, até quatro, perdendo um pouco de força a cada salto.", minimo("quatro_voltas", 20));
// EQUIPE
registra("sentinela_manivela", "Use antes de a luta apertar: uma cópia da besta fica num tripé e atira sozinha por alguns segundos no inimigo mais perto ou no que você travou. Só uma de cada vez.", minimo("sentinela_manivela", 16));
