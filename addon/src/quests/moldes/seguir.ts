/**
 * Molde SEGUIR: alguém (ou uma luz) vai de marco em marco e espera quem o alcança. Com `comMagia`, só vale chegar usando a
 * magia emprestada. Quem se perde reencontra o alvo no último marco; nada corre contra o relógio.
 */
import { Entity, Vector3, system } from "@minecraft/server";
import { ganchos } from "../../magia/ganchos_adivinha";
import { Molde, Tentativa, diz, soma } from "../etapas";
import { P3, SEM_LUGAR, acertou, acha, boneco, brilho, lider, meio, mira, molde, move, plano, ponto, quadro, toca } from "./comum";

export interface Seguir {
  texto: string;
  nome: string;
  marcos: P3[];
  comMagia?: boolean;
  chegada: number;
  /** tipo de entidade que foge (padrão: uma pessoa) */
  figura?: string;
  /** a magia vale se foi usada depois do último ponto, sem pressa */
  lembra?: boolean;
  /** o Fio do Destino aponta para quem foge */
  fio?: boolean;
  /** some da vista e grita: acha-se pelo som, e a magia se lança olhando para ele */
  voz?: string[];
  /** fala quando se chega sem a magia */
  recusa?: string;
}

/** para onde o Fio do Destino aponta, por pessoa, enquanto a lição dura */
const alvoDoFio = new Map<string, Vector3>();
let fioLigado = false;
function ligaFio() {
  if (fioLigado) return;
  fioLigado = true;
  const antes = ganchos.prova;
  ganchos.prova = (p) => alvoDoFio.get(p.id) ?? antes?.(p);
}

export function seguir(k: Seguir): Molde {
  return molde({
    id: "seguir",
    texto: k.texto,
    meta: k.marcos.length,
    monta(t) {
      if (!acha(t, { chao: [{ d: 0, w: 0 }, ...k.marcos] })) return SEM_LUGAR;
      if (k.fio) ligaFio();
      t.m.npc = foge(t, meio(ponto(quadro(t), k.marcos[0])));
    },
    sai: (_t, q) => void alvoDoFio.delete(q.id),
    usou(t, q) {
      q.m.lancou = system.currentTick;
      if (!k.voz || t.n >= k.marcos.length) return;
      const e: Entity = t.m.npc;
      if (!mira(q.p, { ...e.location, y: e.location.y + 1 }, 20, 16)) return diz(t, "§7A magia foi para o lado errado. Ouça de onde vem a voz.", q);
      avanca(t, e.location);
    },
    passo(t, q, s) {
      if (t.n >= k.marcos.length) return;
      let npc: Entity = t.m.npc;
      const onde = meio(ponto(quadro(t), k.marcos[Math.floor(t.n)]));
      if (lider(t, q)) {
        if (!npc.isValid) npc = t.m.npc = foge(t, onde);
        if (!k.voz) brilho(t, { ...onde, y: onde.y + 2.4 }, [0.7, 0.6, 1, 0.9]);
        else if (s.agora >= (t.m.grita ??= s.agora + 30)) {
          t.m.grita = s.agora + 70;
          const i = (t.m.vozes = (t.m.vozes ?? 0) + 1) % k.voz.length;
          toca(t, "mob.villager.haggle", onde, 1.5, 1.5);
          diz(t, `§5"${k.voz[i]}"`);
        }
      }
      if (k.voz) return;
      if (k.fio) alvoDoFio.set(q.id, { ...onde });
      if (plano(s.pos, onde) > k.chegada || Math.abs(s.pos.y - onde.y) > 2) return;
      if (k.comMagia && !(q.m.lancou && (k.lembra || s.agora - q.m.lancou <= 50))) {
        if (s.agora >= (q.m.falou ?? 0)) {
          q.m.falou = s.agora + 80;
          diz(t, k.recusa ?? "§7Ele finge que não viu. Aqui não se chega andando.", q);
        }
        return;
      }
      q.m.lancou = 0;
      avanca(t, onde);
    },
  });
  function foge(t: Tentativa, onde: Vector3): Entity {
    const e = boneco(t, onde, k.nome, k.figura ?? "fendas:npc");
    if (k.voz)
      try {
        e.addEffect("invisibility", t.missao.molde.dura + 200, { showParticles: false });
        e.nameTag = "";
      } catch {}
    return e;
  }
  function avanca(t: Tentativa, onde: Vector3) {
    soma(t);
    acertou(t, onde);
    for (const q of t.gente.values()) q.m.lancou = 0;
    if (t.n >= k.marcos.length) return;
    const prox = meio(ponto(quadro(t), k.marcos[Math.floor(t.n)]));
    move(t, t.m.npc, prox);
    toca(t, "mob.endermen.portal", prox, 1.3, k.voz ? 0.3 : 1);
  }
}
