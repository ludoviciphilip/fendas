/**
 * Base das transformações (docs/PODERES.md). Uma forma entra, se mantém e sai limpa em qualquer caso, e `encerraForma`
 * é a única saída. O que foi mexido no jogador fica anotado nele antes de mexer: se o servidor cair ou a pessoa sair no
 * meio, a volta dela desfaz tudo. Nunca toca no inventário.
 *
 * Importado cedo, por um ciclo com combat/combat.ts: nada daqui pode usar os imports no topo do módulo.
 */
import { nutricao } from "../core/sustento";
import { InputPermissionCategory, ItemStack, Player, system, world } from "@minecraft/server";
import { hurtHooks } from "../combat/combat";
import { health, inFendas, living, log, msg, now, vidaNoGolpe } from "../core/util";

/** `fendas:forma` no player.json: 0 = nenhuma, 1 fera, 2 asas, 3 miúda, 4 couraça, 5 pele-mãe, 6 a 15 livres */
export const VISUAL = { nenhuma: 0, fera: 1, asas: 2, miuda: 3, couraca: 4, peleMae: 5 } as const;

export type Motivo = "vontade" | "tempo" | "morte" | "saiu" | "dimensao" | "chefe" | "erro" | "troca" | "ataque" | "reinicio";

export interface Forma {
  id: string;
  nome: string;
  visual: number;
  /** ticks */
  dura: number;
  /** efeitos mantidos a forma inteira: [tipo, amplificador] */
  efeitos?: [string, number][];
  /** efeitos que a própria forma liga e desliga: o que havia antes é guardado e devolvido */
  guarda?: string[];
  /** vida a mais, em fração da vida máxima; entra como absorção, que não se cura de volta */
  vida?: number;
  /** multiplica o dano recebido */
  danoRecebido?: number;
  /** não usa item da mão (armas de tiro, catalisadores); Emblema, Diário, Fragmento e comida continuam */
  semArmas?: boolean;
  /** sem Cinzas nem magias */
  semTecnicas?: boolean;
  /** sem esquiva, investida, deslize nem escalada */
  semAcrobacia?: boolean;
  /** não sai do lugar quando apanha */
  firme?: boolean;
  /** o clique de atacar. true = a forma ficou com o golpe. Pode rodar dentro do evento de dano: mexer no mundo só em system.run */
  golpe?: (p: Player, pesado: boolean) => boolean;
  entra?: (p: Player) => void;
  tick?: (p: Player, passou: number) => void;
  sai?: (p: Player, motivo: Motivo) => void;
}
export interface Transformado {
  /** onde entrou: trocar de dimensão desfaz */
  dim: string;
  def: Forma;
  t0: number;
  ate: number;
}

/** o que fica anotado no jogador */
interface Anotado {
  id: string;
  dura: number;
  passou?: number;
  nossos: [string, number][];
  guarda: string[];
  antes: [string, number, number][];
}

const CHAVE = "fendas:forma_salva";
const registro = new Map<string, Forma>();
const ativas = new Map<string, Transformado>();

/** toda forma se registra no topo do módulo dela, para a limpeza depois de um reinício saber desfazer */
export function registraForma(def: Forma): Forma {
  registro.set(def.id, def);
  return def;
}
export const formaDe = (p: Player): Transformado | undefined => ativas.get(p.id);

/** um chefe segurando (ou uma cena) tira o movimento */
const preso = (p: Player) => !p.inputPermissions.isPermissionCategoryEnabled(InputPermissionCategory.Movement);

export function transforma(p: Player, def: Forma): boolean {
  if (ativas.has(p.id) || !living(p) || preso(p) || p.isGliding || p.getComponent("minecraft:riding")) {
    msg(p, "§7Não dá para mudar de pele agora.");
    return false;
  }
  registro.set(def.id, def);
  limpaSobra(p); // uma anotação esquecida seria sobrescrita, e os efeitos dela ficariam para sempre
  try {
    const nossos: [string, number][] = [...(def.efeitos ?? [])];
    if (def.vida) nossos.push(["absorption", Math.max(0, Math.round(((health(p)?.effectiveMax ?? 20) * def.vida) / 4) - 1)]);
    const a: Anotado = { id: def.id, dura: def.dura, nossos, guarda: def.guarda ?? [], antes: [] };
    for (const tipo of [...nossos.map((n) => n[0]), ...a.guarda]) {
      const e = p.getEffect(tipo);
      if (e) a.antes.push([tipo, e.amplifier, e.duration]);
    }
    p.setDynamicProperty(CHAVE, JSON.stringify(a)); // antes de mexer
    ativas.set(p.id, { def, t0: now(), ate: now() + def.dura, dim: p.dimension.id });
    for (const [tipo, amp] of nossos) {
      // efeito mais forte que o nosso fica como está
      if ((p.getEffect(tipo)?.amplifier ?? -1) <= amp) p.addEffect(tipo, def.dura, { amplifier: amp, showParticles: false });
    }
    p.setProperty("fendas:forma", def.visual);
    def.entra?.(p);
    return true;
  } catch (e) {
    log("forma: falhou ao entrar", def.id, p.name, String(e));
    encerraForma(p, "erro");
    return false;
  }
}

/** desfaz o que está anotado no jogador; na morte os efeitos já se foram e nada volta */
function desfaz(p: Player, motivo: Motivo, passou: number) {
  const bruto = p.getDynamicProperty(CHAVE);
  if (typeof bruto !== "string") return;
  let a: Anotado | undefined;
  try {
    a = JSON.parse(bruto) as Anotado;
  } catch (e) {
    log("forma: anotação ilegível", p.name, bruto, String(e));
  }
  if (a && motivo !== "morte") {
    for (const [tipo, amp] of a.nossos) {
      const e = p.getEffect(tipo);
      if (e && e.amplifier === amp && e.duration <= a.dura) p.removeEffect(tipo);
    }
    for (const tipo of a.guarda) p.removeEffect(tipo);
    for (const [tipo, amp, dur] of a.antes) {
      const resta = dur - passou;
      if (resta > 0 && (p.getEffect(tipo)?.amplifier ?? -1) <= amp) p.addEffect(tipo, resta, { amplifier: amp, showParticles: false });
    }
  }
  p.setProperty("fendas:forma", VISUAL.nenhuma);
  p.setDynamicProperty(CHAVE, undefined); // por último: se algo acima falhar, a varredura tenta de novo
  try {
    if (a) registro.get(a.id)?.sai?.(p, motivo);
  } catch (e) {
    log("forma: falhou ao sair", a?.id, p.name, String(e));
  }
}

/** a única saída. Pode ser chamada quantas vezes for. */
export function encerraForma(p: Player, motivo: Motivo): void {
  const F = ativas.get(p.id);
  if (!F) return;
  ativas.delete(p.id); // primeiro: nada abaixo pode deixar a forma presa
  if (!p.isValid) return; // saiu: a anotação fica e a volta desfaz
  try {
    desfaz(p, motivo, now() - F.t0);
  } catch (e) {
    log("forma: falhou ao desfazer", F.def.id, p.name, motivo, String(e));
  }
}

/** sobra de um reinício ou de quem saiu transformado */
export function limpaSobra(p: Player) {
  if (ativas.has(p.id) || !p.isValid) return;
  try {
    const bruto = p.getDynamicProperty(CHAVE);
    if (typeof bruto !== "string") {
      if (p.getProperty("fendas:forma")) p.setProperty("fendas:forma", VISUAL.nenhuma);
      return;
    }
    let passou = 0;
    try {
      passou = (JSON.parse(bruto) as Anotado).passou ?? 0;
    } catch (e) {
      log("forma: anotação ilegível", p.name, String(e));
    }
    desfaz(p, "reinicio", passou);
  } catch (e) {
    log("forma: falhou ao limpar sobra", p.name, String(e));
  }
}

/** teste: esquece a forma sem desfazer nada, como um reinício do servidor */
export const formasTeste = { esquece: (p: Player) => void ativas.delete(p.id) };

/** o clique de atacar de quem está transformado (combat/combat.ts) */
export function golpeDeForma(p: Player, pesado: boolean): boolean {
  const F = ativas.get(p.id);
  if (!F?.def.golpe) return false;
  try {
    return F.def.golpe(p, pesado);
  } catch (e) {
    log("forma: golpe falhou", F.def.id, p.name, String(e));
    system.run(() => encerraForma(p, "erro"));
    return true;
  }
}

const USAVEIS = new Set(["fendas:emblema", "fendas:diario", "fendas:grimorio", "fendas:fragmento_fenda"]);
export function podeUsar(p: Player, item: ItemStack): boolean {
  return !ativas.get(p.id)?.def.semArmas || USAVEIS.has(item.typeId) || nutricao(item) > 0; // o jogo não informa a comida dele mesmo: core/sustento tem a tabela
}

// ------------------------------------------------------------------ manutenção
system.runInterval(() => {
  if (!ativas.size) return;
  const t = now();
  for (const p of world.getAllPlayers()) {
    const F = ativas.get(p.id);
    if (!F) continue;
    try {
      if (!living(p)) encerraForma(p, "morte");
      else if (p.dimension.id !== F.dim) encerraForma(p, "dimensao"); // o evento do jogo pode não chegar
      else if (preso(p)) encerraForma(p, "chefe");
      else if (t >= F.ate) encerraForma(p, "tempo");
      else {
        // leite ou outra limpeza não desmancha a forma (a vida a mais, uma vez gasta ou tirada, não volta)
        if (t % 20 === 0) for (const [tipo, amp] of F.def.efeitos ?? []) if (!p.getEffect(tipo)) p.addEffect(tipo, F.ate - t, { amplifier: amp, showParticles: false });
        F.def.tick?.(p, t - F.t0);
      }
    } catch (e) {
      log("forma: erro na manutenção", F.def.id, p.name, String(e));
      encerraForma(p, "erro");
    }
  }
}, 1);
system.runInterval(() => {
  for (const p of world.getAllPlayers()) {
    limpaSobra(p);
    // no meio da troca de dimensão o jogo perde a mudança, e a pessoa ficaria com cara de fera sem ser
    try {
      if (!ativas.has(p.id) && p.getProperty("fendas:forma") !== VISUAL.nenhuma) p.setProperty("fendas:forma", VISUAL.nenhuma);
    } catch (e) {
      log("forma: não limpei o visual", p.name, String(e));
    }
  }
}, 20);

world.afterEvents.entityDie.subscribe((ev) => {
  if (ev.deadEntity?.typeId === "minecraft:player") encerraForma(ev.deadEntity as Player, "morte");
});
world.afterEvents.playerDimensionChange.subscribe((ev) => encerraForma(ev.player, "dimensao"));
// o evento de saída não deixa mexer no mundo: só anota quanto passou
world.beforeEvents.playerLeave.subscribe((ev) => {
  const p = ev.player;
  const F = ativas.get(p.id);
  if (!F) return;
  ativas.delete(p.id);
  try {
    const bruto = p.getDynamicProperty(CHAVE);
    if (typeof bruto === "string") p.setDynamicProperty(CHAVE, JSON.stringify({ ...JSON.parse(bruto), passou: now() - F.t0 }));
  } catch (e) {
    log("forma: não anotei a saída", p.name, String(e));
  }
});
world.afterEvents.playerSpawn.subscribe((ev) => system.runTimeout(() => limpaSobra(ev.player), 2));
world.beforeEvents.itemUse.subscribe((ev) => {
  const p = ev.source;
  if (!ativas.has(p.id) || podeUsar(p, ev.itemStack)) return;
  ev.cancel = true;
  system.run(() => msg(p, `§7Na forma ${ativas.get(p.id)?.def.nome ?? "atual"} as mãos não seguram isso. §fUse o Emblema§7 para voltar.`));
});
world.afterEvents.entityHurt.subscribe((ev) => {
  const p = ev.hurtEntity;
  if (p.typeId !== "minecraft:player" || !ativas.get(p.id)?.def.firme) return;
  // o empurrão chega um tick depois do dano
  system.runTimeout(() => {
    if (p.isValid) (p as Player).clearVelocity();
  }, 1);
});

system.run(() =>
  hurtHooks.push((ev) => {
    const p = ev.hurtEntity as Player;
    const F = p.typeId === "minecraft:player" ? ativas.get(p.id) : undefined;
    if (!F) return;
    if (F.def.danoRecebido) ev.damage *= F.def.danoRecebido;
    // nas Fendas o golpe mortal vira resgate (combat.ts): a forma acaba como numa morte, mas os efeitos voltam
    if (inFendas(p) && ev.damage >= vidaNoGolpe(p)) system.run(() => encerraForma(p, "erro"));
  })
);
