/** Técnicas da pólvora (0.16.13): mosquete, bacamarte, pistola e revólver. Efeitos: prefixo `tp_` (scripts/vfx_tiro_polvora.py). */
import { comeca, registra } from "./tiro_util";

/** corpo mínimo: toca o clipe e termina limpo */
const minimo = (id: string, dura: number) => (p: Parameters<typeof comeca>[0]) => {
  const u = comeca(p, id, { dura, preparo: 8 });
  u?.gesto();
  return !!u;
};

// EQUIPE: trocar `minimo(...)` pela técnica
registra("baioneta", "Use para fechar a distância: uma investida curta, uma estocada e um tiro à queima-roupa no mesmo inimigo. Para na parede e na beirada.", minimo("baioneta", 24));
// EQUIPE
registra("coice_chao", "Use quando estiver cercado: um tiro no chão joga você para o alto e derruba quem está em volta. A queda não machuca.", minimo("coice_chao", 20));
// EQUIPE
registra("tiro_quebra", "Use quando o inimigo estiver preparando um golpe: um tiro muito rápido o interrompe e abre a guarda dele. Os grandes só perdem postura.", minimo("tiro_quebra", 12));
// EQUIPE
registra("seis_nomes", "Use contra um grupo: passe a mira pelos inimigos para marcar até seis, e depois um tiro vai em cada marca. Com poucos inimigos, as marcas se repetem.", minimo("seis_nomes", 30));
