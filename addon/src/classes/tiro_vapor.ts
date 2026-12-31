/** Técnicas do vapor (0.16.13): rifle de bobina, repetidor, arpão e morteiro. Efeitos: prefixo `tv_` (scripts/vfx_tiro_vapor.py). */
import { comeca, registra } from "./tiro_util";

/** corpo mínimo: toca o clipe e termina limpo */
const minimo = (id: string, dura: number) => (p: Parameters<typeof comeca>[0]) => {
  const u = comeca(p, id, { dura, preparo: 8 });
  u?.gesto();
  return !!u;
};

// EQUIPE: trocar `minimo(...)` pela técnica
registra("bobina_presa", "Use antes de descarregar o rifle: a bobina fica presa no inimigo, e cada tiro seu que o acerta solta um raio nos vizinhos. Se ele estiver sozinho, apanha um pouco mais.", minimo("bobina_presa", 20));
// EQUIPE
registra("caldeira", "Use quando puder ficar em cima do inimigo: o repetidor atira cada vez mais rápido, com você andando devagar, e termina num jato de vapor que empurra.", minimo("caldeira", 24));
// EQUIPE
registra("arrastao", "Use para juntar um grupo: o cabo gira e puxa os inimigos leves à sua frente para perto de você.", minimo("arrastao", 20));
// EQUIPE
registra("tres_passos", "Use contra quem está longe ou em fila: três granadas caem cada vez mais adiante, ou no inimigo travado e depois dele.", minimo("tres_passos", 20));
