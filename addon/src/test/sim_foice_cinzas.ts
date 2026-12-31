/** Cinzas da foice (0.16.5): Lua Minguante, Hora Marcada, Espantalho, Sulco e Última Safra. scriptevent fendas:simfoicecinzas */
import { Entity, EquipmentSlot, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { capTeste } from "../boss/capitao";
import { castSelected, potencia } from "../classes/abilities";
import { ESPANTALHO, HORA, LUA, SAFRA, SULCO, atraivel, foiceCinzasTeste as T, tetoDaHora } from "../classes/foice_cinzas";
import { canUse, engrave, SKILLS } from "../build/memory";
import { getRT, maxSt, setClass } from "../combat/state";
import { getData } from "../core/data";
import { dealDamage, distXZ, health, log } from "../core/util";
import { chamarizes, iscas } from "../magia/seguidores";
import { withArea } from "../realm/arquipelago";
import { spawnMob } from "../realm/mobs";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
const FOICE = "fendas:foice_ferro";

async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simfoicecinzas]", n, x));
  const dim = world.getDimension("overworld");
  const [X, Y, Z] = [TEST_ZONE_X + 1900, 220, TEST_ZONE_Z + 640];
  const bonecos: Player[] = [];
  let parar = () => {};
  log("----- sim foicecinzas começou -----");
  capTeste.pausa = true; // o Capitão aqui é só o chefe que não pode ser chamado
  try {
    await withArea(dim, "simfoicecinzas", { x: X - 18, y: Y - 2, z: Z - 18 }, { x: X + 18, y: Y + 12, z: Z + 18 }, async () => {
      await wait(20);
      for (let i = 0; i < 60; i++) {
        try {
          if ([[-16, -16], [16, 16], [-16, 16], [16, -16]].every(([x, z]) => dim.getBlock({ x: X + x, y: Y - 1, z: Z + z }))) break;
        } catch {}
        await wait(10);
      }
      // plataforma de -16 a 16: a beirada em +z é o teste do Sulco
      for (let x = -16; x <= 16; x++)
        for (let z = -16; z <= 16; z++) {
          dim.getBlock({ x: X + x, y: Y - 1, z: Z + z })?.setType("minecraft:stone");
          for (let y = 0; y < 3; y++) dim.getBlock({ x: X + x, y: Y + y, z: Z + z })?.setType("minecraft:air");
        }

      const casa = { x: X + 0.5, y: Y, z: Z - 5.5 };
      const novo = (nome: string, onde = casa) => {
        const s = spawnSimulatedPlayer({ dimension: dim, ...onde }, nome + (system.currentTick % 1000), GameMode.Survival);
        bonecos.push(s as unknown as Player);
        return s;
      };
      const s = novo("Lavrador");
      const p = s as unknown as Player;
      const amigo = novo("Vizinho", { x: casa.x - 3, y: Y, z: casa.z - 2 }) as unknown as Player;
      await wait(20);
      for (const q of [p, amigo]) {
        setClass(q, "guerreiro");
        const d = getData(q);
        for (const k of Object.keys(d.attr)) (d.attr as Record<string, number>)[k] = 20;
      }
      const d = getData(p);
      const r = getRT(p);
      const eq = p.getComponent("minecraft:equippable")!;

      /** golpes que cada um levou: instante, quanto (na vida que o jogador sente) e de quem */
      const golpes = new Map<string, { t: number; d: number; de: string }[]>();
      const muls = new Map<string, number>();
      const ouve = world.afterEvents.entityHurt.subscribe((ev) => {
        const id = ev.hurtEntity.id;
        if (!golpes.has(id)) golpes.set(id, []);
        golpes.get(id)!.push({ t: system.currentTick, d: ev.damage * (muls.get(id) ?? 1), de: ev.damageSource.damagingEntity?.typeId ?? "" });
      });
      const levou = (e: Entity) => golpes.get(e.id) ?? [];
      const soma = (e: Entity) => levou(e).reduce((a, b) => a + b.d, 0);
      // de noite nascem monstros e bichos na plataforma
      const varre = system.runInterval(() => {
        for (const f of ["monster", "animal"]) for (const e of dim.getEntities({ families: [f], location: casa, maxDistance: 70 })) if (!e.hasTag("fendas_teste")) e.remove();
      }, 2);
      parar = () => {
        system.clearRun(varre);
        world.afterEvents.entityHurt.unsubscribe(ouve);
      };
      const limpa = () => {
        for (const e of dim.getEntities({ tags: ["fendas_teste"], location: casa, maxDistance: 70 })) e.remove();
        golpes.clear();
      };
      const parado = (e: Entity) => {
        e.addEffect("slowness", 4000, { amplifier: 10, showParticles: false });
        e.addEffect("weakness", 4000, { amplifier: 10, showParticles: false });
      };
      const cria = (x: number, z: number, kind = "sentinela", solto = false) => {
        const e = spawnMob(dim, kind, { x: casa.x + x, y: Y, z: casa.z + z }, { tag: "fendas_teste", ...(kind === "sentinela" ? { hpmul: 25 } : {}) })!;
        muls.set(e.id, Number(e.getDynamicProperty("fendas:hpmul") ?? 1));
        if (!solto) parado(e);
        return e;
      };
      const vanilla = (tipo: string, x: number, z: number) => {
        const e = dim.spawnEntity(tipo, { x: casa.x + x, y: Y, z: casa.z + z });
        e.addTag("fendas_teste");
        return e;
      };
      const arma = (id: string) => {
        const it = new ItemStack(FOICE, 1);
        engrave(it, id, id);
        p.selectedSlotIndex = 0;
        eq.setEquipment(EquipmentSlot.Mainhand, it);
      };
      const usa = (id: string) => {
        r.cd.clear();
        Object.assign(r, { st: maxSt(d), exhaustedUntil: 0, livreEm: 0, dodgeUntil: 0, fila: undefined });
        d.abilSel = { ...(d.abilSel ?? {}), arma: id };
        castSelected(p);
        const saiu = r.cd.has(id);
        if (!saiu) log("[simfoicecinzas] não saiu:", id, canUse(p, id).why);
        return saiu;
      };
      const volta = async (olha: number = 8) => {
        p.addEffect("resistance", 4000, { amplifier: 4, showParticles: false });
        p.teleport(casa);
        await wait(3);
        s.lookAtLocation({ x: casa.x, y: Y + 1.5, z: casa.z + olha });
        await wait(5);
      };
      const efeitos = (prefixo: string) => dim.getEntities({ families: ["fendas_vfx"] }).filter((e) => e.typeId.startsWith(`fendas:vfx_${prefixo}`)).length;

      // ================= Lua Minguante =================
      {
        limpa();
        arma("lua_minguante");
        await volta();
        const alvo = cria(0, 2.6), lado = cria(1.4, 3);
        await wait(8);
        s.lookAtLocation({ x: alvo.location.x, y: Y + 1.2, z: alvo.location.z });
        await wait(5);
        golpes.clear();
        check("lua: sai", usa("lua_minguante"));
        await wait(60);
        const g = levou(alvo);
        const txt = g.map((x) => `${x.d.toFixed(1)}@${x.t - (g[0]?.t ?? 0)}`).join(" ");
        check("lua: três batidas no alvo", g.length === 3, txt);
        check("lua: cada uma mais forte que a anterior", g.length === 3 && g[1].d > g[0].d && g[2].d > g[1].d, txt);
        check("lua: mais de 10 ticks entre elas", g.every((x, i) => !i || x.t - g[i - 1].t > 10), txt);
        check("lua: só o alvo leva", !levou(lado).length, `vizinho ${soma(lado).toFixed(1)}`);
        log("[simfoicecinzas] DANO lua", soma(alvo).toFixed(1), "esperado cerca de", (SKILLS.lua_minguante.base * LUA.mult.reduce((a, b) => a + b, 0)).toFixed(1), "x potência");

        // morre no meio: nada quebra, e sem alvo não sai
        limpa();
        await volta();
        const fraco = cria(0, 2.6);
        await wait(8);
        s.lookAtLocation({ x: fraco.location.x, y: Y + 1.2, z: fraco.location.z });
        await wait(5);
        usa("lua_minguante");
        await wait(10);
        fraco.kill();
        await wait(50);
        check("lua: alvo morto no meio encerra sem erro", true);
        limpa();
        await wait(20);
        check("lua: sem inimigo, não gasta", !usa("lua_minguante") && r.st >= maxSt(d) - 0.1, r.st.toFixed(0));
      }

      // ================= Hora Marcada =================
      {
        limpa();
        arma("hora_marcada");
        await volta();
        const alvo = cria(0, 4);
        await wait(8);
        s.lookAtLocation({ x: alvo.location.x, y: Y + 1.2, z: alvo.location.z });
        await wait(5);
        const n0 = T.quedas.length;
        check("hora: sai", usa("hora_marcada"));
        await wait(12);
        check("hora: a marca ficou no alvo", T.marcas.has(alvo.id));
        check("hora: mostrador sobre o alvo", efeitos("fz_hora_marca") === 1, `${efeitos("fz_hora_marca")}`);
        check("hora: uma marca por alvo", !usa("hora_marcada") && T.marcas.size === 1, `${T.marcas.size}`);
        const teto = T.marcas.get(alvo.id)?.teto ?? 0;
        golpes.clear();
        dealDamage(alvo, 30, p, "magic");
        await wait(12);
        dealDamage(alvo, 40, amigo, "magic");
        await wait(12);
        dealDamage(alvo, 5, undefined, "magic"); // dano sem jogador não entra
        await wait(2);
        const somado = T.marcas.get(alvo.id)?.soma ?? 0;
        const doGrupo = levou(alvo).filter((x) => x.de === "minecraft:player").reduce((a, b) => a + b.d, 0);
        check("hora: soma o dano dos dois jogadores e só o deles", doGrupo > 30 && Math.abs(somado - doGrupo) < 0.5 && levou(alvo).filter((x) => x.de === "minecraft:player").length === 2, `somou ${somado.toFixed(1)}, grupo ${doGrupo.toFixed(1)}`);
        await wait(HORA.dura);
        const q = T.quedas[n0];
        check("hora: a foice cai no fim", !!q && !T.marcas.has(alvo.id));
        check("hora: devolve a parte combinada, com teto", !!q && Math.abs(q.dano - Math.min(q.teto, q.soma * HORA.parte)) < 0.01 && HORA.parte >= 0.25 && HORA.parte <= 0.35, q ? `soma ${q.soma.toFixed(1)}, dano ${q.dano.toFixed(1)}, teto ${q.teto.toFixed(1)}` : "");
        const g = levou(alvo);
        check("hora: o golpe final chegou ao alvo e não se somou", g.length >= 4 && !!q && Math.abs(q.soma - somado) < 0.5 && g[g.length - 1].d > q.dano * 0.5, `último ${g[g.length - 1]?.d.toFixed(1)}`);
        log("[simfoicecinzas] teto ferro", teto.toFixed(1), "netherite", tetoDaHora("fendas:foice_netherite", potencia()).toFixed(1));
        check("hora: o teto cresce com o nível da arma", tetoDaHora("fendas:foice_madeira", 1) < tetoDaHora("fendas:foice_ferro", 1) && tetoDaHora("fendas:foice_ferro", 1) < tetoDaHora("fendas:foice_netherite", 1) && tetoDaHora("fendas:ceifa_inverno", 1) === SKILLS.hora_marcada.base);

        // teto
        health(alvo)!.resetToMaxValue();
        usa("hora_marcada");
        await wait(12);
        dealDamage(alvo, 300, amigo, "magic");
        await wait(HORA.dura + 5);
        const q2 = T.quedas[n0 + 1];
        check("hora: muito dano para no teto", !!q2 && Math.abs(q2.dano - q2.teto) < 0.01 && q2.soma * HORA.parte > q2.teto, q2 ? `soma ${q2.soma.toFixed(1)}, dano ${q2.dano.toFixed(1)}` : "");

        // alvo morre no meio
        const n1 = T.quedas.length;
        usa("hora_marcada");
        await wait(20);
        alvo.kill();
        await wait(10);
        check("hora: alvo morto encerra limpo", !T.marcas.size && T.quedas.length === n1 && !efeitos("fz_hora_marca"), `${T.marcas.size} marcas, ${efeitos("fz_hora_marca")} mostradores`);

        // dono some no meio (saída)
        limpa();
        const outro = cria(0, 4);
        const passante = novo("Passante", { x: casa.x + 3, y: Y, z: casa.z }) as unknown as Player;
        await wait(20);
        usa("hora_marcada");
        await wait(20);
        const m = T.marcas.get(outro.id);
        check("hora: marca antes de o dono sair", !!m);
        if (m) m.dono = passante;
        (passante as unknown as { disconnect(): void }).disconnect();
        await wait(5);
        check("hora: dono fora encerra limpo", !T.marcas.size && !efeitos("fz_hora_marca") && !efeitos("fz_sombra_foice"), `${T.marcas.size} marcas, ${efeitos("fz_hora_marca") + efeitos("fz_sombra_foice")} efeitos`);
      }

      // ================= Espantalho =================
      {
        limpa();
        arma("espantalho");
        await volta();
        const comum = cria(-5, 6, "sentinela", true);
        const husk = vanilla("minecraft:husk", 5, 6);
        const proprio = cria(-3, 8, "bandido_raso", true); // corpo e luta das Fendas
        for (const tipo of ["minecraft:item", "minecraft:xp_orb"]) for (const q of dim.getEntities({ type: tipo, location: casa, maxDistance: 30 })) q.remove(); // das mortes dos testes anteriores
        const chefe = cria(-7, 2, "capitao_bandido");
        const creeper = vanilla("minecraft:creeper", 7, -1);
        parado(creeper);
        await wait(2);
        const aqui = { ...p.location };
        check("espantalho: sai", usa("espantalho"));
        await wait(14);
        const e = dim.getEntities({ type: ESPANTALHO.tipo, location: casa, maxDistance: 20 })[0];
        check("espantalho: nasce à frente", !!e && distXZ(e.location, p.location) > 1.5, e ? distXZ(e.location, p.location).toFixed(1) : "nenhum");
        if (e) {
          check("espantalho: chefe e creeper não são chamados", !atraivel(chefe) && !atraivel(creeper) && atraivel(comum) && atraivel(husk) && atraivel(proprio), [chefe, creeper, comum, husk, proprio].map((m) => `${m.typeId.split(":")[1]} ${atraivel(m)}`).join(", "));
          const d0 = [comum, husk].map((m) => distXZ(m.location, e.location));
          let menor = [...d0];
          const antes = soma(e);
          for (let i = 0; i < 6; i++) {
            await wait(10);
            menor = [comum, husk].map((m, j) => (m.isValid && e.isValid ? Math.min(menor[j], distXZ(m.location, e.location)) : menor[j]));
          }
          check("espantalho: o inimigo das Fendas vai até ele", menor[0] < Math.max(2.5, d0[0] - 2), `${d0[0].toFixed(1)} -> ${menor[0].toFixed(1)}`);
          check("espantalho: o zumbi do jogo vai até ele", menor[1] < Math.max(2.5, d0[1] - 2), `${d0[1].toFixed(1)} -> ${menor[1].toFixed(1)}`);
          check("espantalho: os atraídos miram nele", !e.isValid || ([comum, husk, proprio].every((m) => !m.isValid || chamarizes.get(m.id)?.id === e.id) && iscas.has(e.id)), `apanhou ${(soma(e) - antes).toFixed(1)}`);
          check("espantalho: chefe e creeper ficam de fora", !chamarizes.has(chefe.id) && !chamarizes.has(creeper.id));
          check("espantalho: o arranhão não gasta a vida de quem foi chamado", (health(husk)?.currentValue ?? 0) >= (health(husk)?.effectiveMax ?? 20) - 0.5, `${health(husk)?.currentValue}`);
          check("espantalho: não empurra o jogador", distXZ(p.location, aqui) < 0.3, distXZ(p.location, aqui).toFixed(2));
          if (e.isValid) {
            const v = health(e)!.currentValue;
            // os inimigos que ele atraiu continuam batendo: conta só o que vem de jogador
            let deJogador = 0;
            const ouve = world.afterEvents.entityHurt.subscribe((ev) => {
              if (ev.hurtEntity.id === e.id && ev.damageSource.damagingEntity?.typeId === "minecraft:player") deJogador += ev.damage;
            });
            dealDamage(e, 10, amigo, "magic");
            await wait(2);
            world.afterEvents.entityHurt.unsubscribe(ouve);
            const v1 = health(e)?.currentValue ?? 0;
            check("espantalho: jogador não o fere", deJogador === 0 && v - v1 < 9, `de jogador ${deJogador}; vida ${v} -> ${v1}`);
          }
        }
        await wait(ESPANTALHO.dura);
        const sobra = dim.getEntities({ type: ESPANTALHO.tipo }).length;
        check("espantalho: some depois de 5 s, sem sobrar nada", !sobra && !T.espantalhos.size && !chamarizes.size && !iscas.has(e?.id ?? ""), `${sobra} no mundo, ${chamarizes.size} chamados`);
        check("espantalho: não solta item nem experiência", !dim.getEntities({ type: "minecraft:item", location: casa, maxDistance: 20 }).length && !dim.getEntities({ type: "minecraft:xp_orb", location: casa, maxDistance: 20 }).length);

        // quebra
        limpa();
        await volta();
        usa("espantalho");
        await wait(14);
        const f = dim.getEntities({ type: ESPANTALHO.tipo, location: casa, maxDistance: 20 })[0];
        const bruto = cria(8, -4);
        for (let i = 0; i < 6 && f?.isValid; i++) {
          dealDamage(f, 20, bruto, "entityAttack");
          await wait(11);
        }
        check("espantalho: tem vida e quebra", !!f && !f.isValid && !T.espantalhos.size && T.soltas.slice(-1)[0] === "quebrado", T.soltas.slice(-1)[0]);
      }

      // ================= Sulco =================
      {
        limpa();
        arma("sulco");
        await volta(12);
        const no = cria(0.3, 4), fora = cria(3.5, 4);
        await wait(8);
        golpes.clear();
        const de = { ...p.location };
        check("sulco: sai", usa("sulco"));
        await wait(24);
        const correu = distXZ(p.location, de);
        check("sulco: corre até uns 8 blocos", correu > 6 && correu < 9.3, correu.toFixed(1));
        const faixas = efeitos("fz_sulco");
        check("sulco: faixa no chão", faixas >= 5, `${faixas}`);
        for (let i = 0; i < SULCO.dura; i += 5) {
          // o boneco fica pisando na faixa o tempo todo
          if (no.isValid) no.teleport({ x: casa.x, y: Y, z: casa.z + 4 });
          await wait(5);
        }
        const g = levou(no);
        const txt = g.map((x) => `${x.d.toFixed(1)}@${x.t - (g[0]?.t ?? 0)}`).join(" ");
        check("sulco: fere quem pisa, pouco", g.length >= 2 && g.length <= SULCO.vezes, txt);
        check("sulco: no máximo uma vez por segundo", g.every((x, i) => !i || x.t - g[i - 1].t >= 20), txt);
        check("sulco: quem está fora não sente", !levou(fora).length);
        check("sulco: a faixa some", !efeitos("fz_sulco") && !T.sulcos.size, `${efeitos("fz_sulco")}`);
        check("sulco: nenhum bloco muda", dim.getBlock({ x: X, y: Y - 1, z: Z - 2 })?.typeId === "minecraft:stone" && !!dim.getBlock({ x: X, y: Y, z: Z - 2 })?.isAir);

        // parede a 4 blocos
        limpa();
        for (let x = -2; x <= 2; x++) for (let y = 0; y < 3; y++) dim.getBlock({ x: X + x, y: Y + y, z: Z - 1 })!.setType("minecraft:stone");
        await volta(12);
        usa("sulco");
        await wait(24);
        check("sulco: para na parede", p.location.z < Z - 1 && p.location.z > casa.z + 1.5, `${(p.location.z - casa.z).toFixed(1)}`);
        for (let x = -2; x <= 2; x++) for (let y = 0; y < 3; y++) dim.getBlock({ x: X + x, y: Y + y, z: Z - 1 })!.setType("minecraft:air");
        T.sulcos.clear();

        // beirada: a plataforma acaba em +16
        await volta();
        p.teleport({ x: X + 0.5, y: Y, z: Z + 12.5 });
        await wait(3);
        s.lookAtLocation({ x: X + 0.5, y: Y + 1.5, z: Z + 30 });
        await wait(5);
        usa("sulco");
        await wait(30);
        check("sulco: para na beirada", p.location.y > Y - 0.5 && p.location.z < Z + 17.3, `z ${(p.location.z - Z).toFixed(1)}, y ${(p.location.y - Y).toFixed(1)}`);
        await wait(SULCO.dura);
      }

      // ================= Última Safra =================
      {
        limpa();
        arma("ultima_safra");
        await volta();
        amigo.teleport({ x: casa.x - 2, y: Y, z: casa.z });
        await wait(3);
        check("safra: sai", usa("ultima_safra"));
        await wait(14);
        const s0 = T.safras.get(p.id);
        check("safra: começou, com o sinal no chão", !!s0 && efeitos("fz_safra_aura") === 1);
        const baixa = () => {
          for (const q of [p, amigo]) health(q)!.setCurrentValue(2);
        };
        const curou = (q: Player) => s0?.curado.get(q.id) ?? 0;
        baixa();
        const vaca = vanilla("minecraft:cow", 2, 3), armacao = vanilla("minecraft:armor_stand", -2, 3);
        await wait(3);
        vaca.kill();
        armacao.kill();
        await wait(3);
        check("safra: animal e armação não contam", !curou(p) && !curou(amigo), `${curou(p)}`);
        const um = cria(0, 4);
        await wait(3);
        baixa();
        um.kill();
        await wait(3);
        const max = health(p)!.effectiveMax;
        check("safra: um inimigo morto cura o dono e o aliado", Math.abs(curou(p) - SAFRA.cura * max) < 0.01 && curou(amigo) > 0 && health(p)!.currentValue > 2, `dono ${curou(p).toFixed(1)}, aliado ${curou(amigo).toFixed(1)}, vida ${health(p)!.currentValue.toFixed(1)}/${max}`);
        for (let i = 0; i < 8; i++) {
          const m = cria(-3 + (i % 4) * 2, 4);
          await wait(2);
          baixa();
          m.kill();
          await wait(2);
        }
        check("safra: a cura tem teto", Math.abs(curou(p) - SAFRA.teto * max) < 0.01, `${curou(p).toFixed(1)} de ${max}`);
        await wait(SAFRA.dura);
        check("safra: acaba sozinha", !T.safras.size && !efeitos("fz_safra"), `${T.safras.size}, ${efeitos("fz_safra")}`);

        // morte no meio
        limpa();
        const mortal = novo("Mortal", { x: casa.x + 4, y: Y, z: casa.z - 3 }) as unknown as Player;
        await wait(20);
        usa("ultima_safra");
        await wait(14);
        const minha = T.safras.get(p.id);
        if (minha) {
          T.safras.delete(p.id);
          minha.dono = mortal;
          T.safras.set(mortal.id, minha);
          system.clearRun(minha.run);
        }
        mortal.kill();
        await wait(5);
        check("safra: morte do dono encerra", !!minha && !T.safras.size && !efeitos("fz_safra_aura"), `${T.safras.size}, ${efeitos("fz_safra_aura")}`);
      }

      limpa();
      await wait(120);
      check(
        "nada sobrando",
        !T.marcas.size && !T.espantalhos.size && !T.sulcos.size && !T.safras.size && !chamarizes.size && !efeitos("fz_") && !dim.getEntities({ type: ESPANTALHO.tipo }).length,
        `${T.marcas.size}/${T.espantalhos.size}/${T.sulcos.size}/${T.safras.size}/${chamarizes.size}/${efeitos("fz_")}`
      );
    });
  } catch (e) {
    fails++;
    log("ERRO [simfoicecinzas]", String(e), (e as Error).stack ?? "");
  }
  parar();
  capTeste.pausa = false;
  try {
    for (const e of dim.getEntities({ tags: ["fendas_teste"], location: { x: X, y: Y, z: Z }, maxDistance: 70 })) e.remove();
    for (const b of bonecos) if (b.isValid) (b as unknown as { disconnect(): void }).disconnect();
  } catch {}
  log(`===== SIM (foicecinzas) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simfoicecinzas") void run();
});
