// Sonhos: poucas frases na tela escura, logo DEPOIS que o jogo pulou a noite, para nunca atrapalhar quem quer dormir.
// A maioria é individual (povo e pistas que a pessoa conhece). Os compartilhados são raros e só saem se duas ou mais pessoas
// dormiram juntas; o jogo não avisa que foi igual, só deixa a dúvida.
import { ButtonState, InputButton, Player, system, world } from "@minecraft/server";
import { PlayerData, getData, markDirty } from "../core/data";
import { enemiesNear, log, msg, rand, showTitle } from "../core/util";
import { aprende, sabe } from "./pistas";

export interface Sonho {
  id: string;
  nome: string;
  cenas: string[];
  /** o que sobra no Diário */
  nota: string;
  povo?: string;
  /** só depois de conhecer esta pista */
  pista?: string;
  junto?: boolean;
  /** a lembrança aparece na página de uma história, e não na aba Sonhos */
  fora?: boolean;
}
export const SONHOS: Sonho[] = [
  { id: "h_mesa", povo: "herdeiro", nome: "O lugar a mais", cenas: ["Você está na casa onde cresceu.", "A mesa tem um lugar a mais.", "Ninguém pergunta para quem é."], nota: "A mesa de casa, com um lugar a mais. No sonho, achei normal. Foi acordar que me assustou." },
  { id: "h_horta", povo: "herdeiro", nome: "Terra morna", cenas: ["Você cava uma horta.", "A terra está morna.", "Você para de cavar e não sabe por quê."], nota: "Eu cavava uma horta e parei. Ainda sinto a terra morna debaixo das unhas." },
  { id: "s_mao", povo: "shadar", nome: "A mão leve", cenas: ["Uma cidade sem cor.", "Alguém segura a sua mão e diz o seu nome.", "A mão vai ficando leve."], nota: "Alguém segurava a minha mão, até não haver mais ninguém segurando. Não tive medo. Tive saudade." },
  { id: "s_prata", povo: "shadar", nome: "Uma marca a mais", cenas: ["Você conta as marcas de prata no braço.", "Há uma a mais.", "Ela ainda está quente."], nota: "Sonhei com uma marca que eu não tenho. Contei de novo ao acordar. Continuo sem ela, e sinto falta." },
  { id: "m_bando", povo: "mudapele", nome: "As pegadas", cenas: ["Você corre com o bando.", "Atrás de você há pegadas de todos os bichos.", "Na frente, só as suas."], nota: "Corri a noite toda. Atrás, pegadas de todos os bichos. Na frente, pegadas minhas, que eu ainda não tinha dado." },
  { id: "m_pele", povo: "mudapele", nome: "Cada um leva um pedaço", cenas: ["Uma pele enorme, estendida no chão.", "Cada um leva um pedaço.", "Ela não reclama. Só respira."], nota: "Uma pele do tamanho de um vale, e nós com facas pequenas. Ela respirava devagar, como quem espera a gente terminar." },
  { id: "f_baile", povo: "feerico", nome: "O baile", cenas: ["Um baile no orvalho. Todos se curvam diante do trono.", "Você pergunta o nome do rei.", "A música para."], nota: "Fiz uma pergunta num baile, e a música parou. Não lembro da pergunta. Lembro das caras." },
  { id: "f_favor", povo: "feerico", nome: "Um favor pequeno", cenas: ["Alguém lhe pede um favor pequeno.", "Você aceita.", "Ao acordar, falta uma palavra."], nota: "Aceitei um favor em sonho. Desde então procuro uma palavra que eu usava todo dia." },
  { id: "v_canto", povo: "ventano", nome: "O céu inteiro", cenas: ["O céu inteiro, sem nenhuma rachadura.", "Lá no alto, alguém canta.", "Uma corrente é puxada, e o canto para."], nota: "O céu era inteiro, e havia uma canção. Conheço a melodia. Em casa, sempre nos pediam para não assobiá-la." },
  { id: "v_avos", povo: "ventano", nome: "Todos olham para o chão", cenas: ["Seus avós pedem silêncio.", "Todos olham para o chão.", "Só você olha para cima."], nota: "Meus avós olhavam para o chão, todos ao mesmo tempo. Pela primeira vez pensei que fosse vergonha." },
  { id: "j_sopro", povo: "forjado", nome: "Ainda está ventando", cenas: ["Você não dorme. Só para por algumas horas.", "Mesmo assim, alguém sopra dentro do seu peito.", "Ainda está ventando."], nota: "Eu não durmo, então isto não foi um sonho. Alguém soprou aqui dentro. Registrei a hora: não havia hora." },
  { id: "j_porta", povo: "forjado", nome: "Guarde a porta", cenas: ["Uma ordem antiga: guarde a porta.", "Você obedece.", "Do lado de dentro, alguém chora baixinho."], nota: "Recebi a ordem de guardar uma porta. Nunca me disseram para qual lado." },
  { id: "p_estrelas", pista: "ceu:estrela", nome: "A contagem", cenas: ["Você conta as estrelas.", "Perde a conta e recomeça.", "Alguma coisa está contando você."], nota: "Contei estrelas dormindo, também. Só que, desta vez, alguém contava de volta." },
  { id: "p_batidas", pista: "lugar:mina_batidas", nome: "Três batidas", cenas: ["Três batidas na parede.", "Você responde.", "Demora, mas alguém agradece."], nota: "Três batidas, e eu respondi. Não devia ter respondido. Foi tão educado." },
  { id: "p_ouvido", pista: "lugar:castelo_carta", nome: "O ouvido na pedra", cenas: ["Um rei pede silêncio.", "Você encosta o ouvido na pedra.", "Do outro lado, alguém prende a respiração."], nota: "Encostei o ouvido no chão, como o rei. Acordei no chão do quarto, com o rosto frio." },
  { id: "p_seis", pista: "lugar:seis_portao", fora: true, nome: "Duas batidas", cenas: ["Você bate duas vezes numa porta.", "Lá dentro, alguém responde: \"já vai\".", "Você espera. Ninguém vem."], nota: "Bati na porta de uma casa que não existe, e alguém respondeu." },
  { id: "g_campo", junto: true, nome: "O campo escuro", cenas: ["Um campo escuro, sem vento.", "Há outras pessoas aqui. Todas olham para cima.", "O céu está fechado."], nota: "Um campo escuro, e eu não estava só. Reconheci alguém pelo jeito de ficar em pé. Queria perguntar, mas e se a resposta for sim?" },
  { id: "g_linha", junto: true, nome: "A linha de luz", cenas: ["Uma linha de luz atravessa o escuro.", "Ela fica um pouco mais larga.", "Você acorda antes de ver a cor."], nota: "Uma linha de luz, de um lado ao outro. Mais larga no fim do que no começo. Acordei com a certeza de que não fui a única pessoa a acordar." },
];
export const idSonho = (s: Sonho) => "sonho:" + s.id;

const CHANCE = 0.35;
const CHANCE_JUNTO = 0.12;
const MAX_SECAS = 3; // depois de tantas noites sem sonhar, o próximo sono traz um
const CHANCE_DE_NOVO = 0.2; // sem sonho novo, um antigo pode voltar
const MAX_SECAS_DE_NOVO = 5;
const PASSO = 62; // ticks por frase
// O jogo soma telas escuras e fica com a que termina mais tarde: uma longa não pode ser encurtada.
// Por isso a do sonho é curta e renovada; para acordar, basta parar de renovar.
const RENOVA = 8;

const povoDe = (d: PlayerData) => d.race || "herdeiro";
export function sonhosDe(p: Player): Sonho[] {
  const d = getData(p);
  return SONHOS.filter((s) => !s.junto && !sabe(p, idSonho(s)) && (!s.povo || s.povo === povoDe(d)) && (!s.pista || sabe(p, s.pista)));
}

/** os que já teve e podem voltar */
export const repetidosDe = (p: Player): Sonho[] => SONHOS.filter((s) => !s.junto && !s.fora && sabe(p, idSonho(s)) && (!s.povo || s.povo === povoDe(getData(p))));

// ---------------- na tela ----------------
const sonhando = new Map<string, { fim: number; timers: number[] }>();
/** para o teste: quantas vezes a tela escura falhou */
export const falhas = { tela: 0 };
export const estaSonhando = (p: Player) => sonhando.has(p.id);
function acorda(id: string, p?: Player) {
  const s = sonhando.get(id);
  if (!s) return;
  sonhando.delete(id);
  for (const t of s.timers) system.clearRun(t);
  if (!p?.isValid) return;
  try {
    showTitle(p, " ", { fadeInDuration: 0, stayDuration: 1, fadeOutDuration: 0 });
  } catch {}
}
export function sonha(p: Player, s: Sonho) {
  if (sonhando.has(p.id)) return;
  const total = 14 + s.cenas.length * PASSO;
  const timers: number[] = [];
  sonhando.set(p.id, { fim: system.currentTick + total, timers });
  const escurece = (fadeInTime: number) => {
    if (!p.isValid) return;
    try {
      p.camera.fade({ fadeColor: { red: 0.01, green: 0.01, blue: 0.04 }, fadeTime: { fadeInTime, holdTime: 0.6, fadeOutTime: 0.5 } });
    } catch (e) {
      if (!falhas.tela++) log("sonho: tela falhou", String(e));
    }
  };
  escurece(0.4);
  timers.push(system.runInterval(() => escurece(0), RENOVA));
  try {
    p.playSound("beacon.ambient", { volume: 0.5, pitch: 0.5 });
  } catch {}
  s.cenas.forEach((c, i) => timers.push(system.runTimeout(() => p.isValid && showTitle(p, " ", { subtitle: `§7§o${c}`, fadeInDuration: 10, stayDuration: 40, fadeOutDuration: 10 }), 14 + i * PASSO)));
  timers.push(
    system.runTimeout(() => {
      for (const q of timers) system.clearRun(q);
      sonhando.delete(p.id);
      if (!p.isValid) return;
      if (s.junto) msg(p, "§7§oVocê acorda com a impressão de que não estava só.");
      if (!aprende(p, idSonho(s), s.nome) && !s.junto) msg(p, "§7§oEste sonho você já teve.");
    }, total)
  );
}

// ---------------- quem dormiu ----------------
/** decide os sonhos de quem acordou junto; `sorte` só para teste */
export function noite(ps: Player[], sorte: () => number = () => rand.next()): Map<string, Sonho> {
  const out = new Map<string, Sonho>();
  const calmos = ps.filter((p) => p.isValid && !enemiesNear(p.dimension, p.location, 16).length);
  if (calmos.length > 1 && sorte() < CHANCE_JUNTO) {
    // só um sonho que ninguém do quarto conhece: se alguém já viu, a surpresa se perde
    const s = SONHOS.find((q) => q.junto && calmos.every((p) => !sabe(p, idSonho(q))));
    if (s) for (const p of calmos) out.set(p.id, s);
  }
  for (const p of calmos) {
    const d = getData(p);
    if (!out.has(p.id)) {
      const novos = sonhosDe(p);
      const L = novos.length ? novos : repetidosDe(p);
      const [max, chance] = novos.length ? [MAX_SECAS, CHANCE] : [MAX_SECAS_DE_NOVO, CHANCE_DE_NOVO];
      if (L.length && ((d.noitesSecas ?? 0) >= max || sorte() < chance)) out.set(p.id, L[Math.min(L.length - 1, Math.floor(sorte() * L.length))]);
    }
    d.noitesSecas = out.has(p.id) ? 0 : (d.noitesSecas ?? 0) + 1;
    markDirty(p);
  }
  return out;
}
const dormindo = new Map<string, { t: number; abs: number }>();
let acordaram: { p: Player; t: number }[] = [];
function tick() {
  const t = system.currentTick;
  const abs = world.getAbsoluteTime();
  for (const p of world.getAllPlayers()) {
    const s = dormindo.get(p.id);
    if (p.isSleeping) {
      if (!s) dormindo.set(p.id, { t, abs });
    } else if (s) {
      dormindo.delete(p.id);
      // a noite foi pulada: o relógio do mundo andou bem mais do que o tempo na cama
      if (abs - s.abs > t - s.t + 200) acordaram.push({ p, t });
    }
    if (sonhando.has(p.id) && p.isSneaking) acorda(p.id, p);
  }
  if (acordaram.length && t - acordaram[0].t >= 12) {
    const ps = acordaram.map((q) => q.p).filter((p) => p.isValid);
    acordaram = [];
    const r = noite(ps);
    log("noite:", ps.length, "dormiram,", r.size, "sonharam");
    for (const p of ps) {
      const s = r.get(p.id);
      if (s) sonha(p, s);
    }
  }
}
/** comando de teste: um sonho agora; "junto" faz o compartilhado com quem estiver perto */
export function sonhaJa(p: Player, tipo?: string) {
  if (tipo === "junto") {
    const s = rand.pick(SONHOS.filter((q) => q.junto));
    for (const q of p.dimension.getPlayers({ location: p.location, maxDistance: 16 })) sonha(q, s);
  } else sonha(p, sonhosDe(p)[0] ?? SONHOS.find((s) => s.povo === povoDe(getData(p)))!);
}
export function startSonhos() {
  system.runInterval(() => {
    try {
      tick();
    } catch (e) {
      log("sonhos falharam", String(e));
    }
  }, 4);
  // o toque rápido cabe entre duas checagens do tick
  world.afterEvents.playerButtonInput.subscribe((ev) => {
    if (ev.button === InputButton.Sneak && ev.newButtonState === ButtonState.Pressed && sonhando.has(ev.player.id)) acorda(ev.player.id, ev.player);
  });
  world.afterEvents.entityHurt.subscribe((ev) => {
    if (sonhando.has(ev.hurtEntity.id)) acorda(ev.hurtEntity.id, ev.hurtEntity as Player);
  });
  world.afterEvents.playerLeave.subscribe((ev) => {
    acorda(ev.playerId);
    dormindo.delete(ev.playerId);
  });
}
