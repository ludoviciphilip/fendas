/** Testes de câmera/game-feel com jogador simulado: scriptevent fendas:simcam */
import { ControlScheme, Entity, EquipmentSlot, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { direcaoTeste, posDaTrava, presetQueCabe, guinadaDaCamera, recuoDaTrava, setCameraTrava, viraParaAlvo } from "../combat/camera_acao";
import { botaoMira, lockTarget, toggleLock, toqueCancela, toqueComeca, toqueSolta, trocaAlvo, trocaPeloToque } from "../combat/lockon";
import { getRT } from "../combat/state";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { log } from "../core/util";
import { camAtual, vaiPara, getCameraMode, isCameraMode, reapplyCameraMode, setCameraMode, zefiraIntroCam, CameraMode } from "../core/camera";
import { onItemUse } from "../main";
import { dashFeel, dodgeFeel, feelEnabled, hitFeel, setFeelEnabled, HitKind } from "../combat/feel";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
let fails = 0;
function check(name: string, ok: boolean, extra = "") {
  if (!ok) fails++;
  log(`${ok ? "OK  " : "FALHA"} [câmera] ${name}${extra ? " — " + extra : ""}`);
}
/** chama fn e só falha se ela LANÇAR — nossas APIs engolem erro interno (ex.: setCamera em jogador simulado) e não devem derrubar o teste */
function noThrow(name: string, fn: () => void) {
  try {
    fn();
    check(name, true);
  } catch (e) {
    check(name, false, String(e));
  }
}

const RECEITA: Record<string, [string, number][]> = {
  cajado_aprendiz: [["minecraft:amethyst_shard", 1], ["minecraft:stick", 2]],
  selo_sagrado: [["minecraft:string", 1], ["minecraft:gold_nugget", 3], ["minecraft:gold_ingot", 1]],
  varinha_aprendiz: [["minecraft:amethyst_shard", 1], ["minecraft:feather", 1], ["minecraft:stick", 1]],
};
const MODES: CameraMode[] = ["acao", "vanilla"];
const KINDS: HitKind[] = ["light", "combo", "finisher", "heavy", "crit", "parry", "perfectDodge", "hurtBig"];

async function testaAcao(p: Player) {
  const r = getRT(p);
  // plataforma plana no ar: em terreno irregular, um bloco no meio esconde os alvos
  const b = { x: Math.floor(p.location.x), y: 200, z: Math.floor(p.location.z) };
  const chao = (bl: string) => p.dimension.runCommand(`fill ${b.x - 14} ${b.y - 1} ${b.z - 14} ${b.x + 14} ${b.y - 1} ${b.z + 14} ${bl}`);
  chao("stone");
  p.teleport({ x: b.x + 0.5, y: b.y, z: b.z + 0.5 });
  await wait(10);
  setCameraMode(p, "acao");
  const espera = async (nome: string, id: string, max = 30) => {
    let n = 0;
    while (camAtual.get(p.id) !== id && n < max) await wait((n++, 1));
    check(nome, camAtual.get(p.id) === id, `${camAtual.get(p.id)} em ${n} ticks`);
  };
  const some = () => p.dimension.getEntities({ location: p.location, maxDistance: 24, families: ["monster"] }).forEach((e) => e.remove());
  some();
  r.lastCombat = r.lastSwingTick = -9999;
  await espera("explorando", "fendas:acao_explora");
  check("transição aceita pelo jogo", vaiPara(p, "fendas:acao_luta", 0.6));
  await espera("sem luta, desfaz", "fendas:acao_explora");
  r.lastCombat = system.currentTick;
  await espera("lutando", "fendas:acao_luta");
  const l = p.location;
  const c = p.dimension.spawnEntity("fendas:rei_sitiado" as never, { x: l.x + 8, y: l.y, z: l.z });
  r.lastCombat = system.currentTick;
  await espera("chefe perto abre a câmera", "fendas:acao_chefe");
  // --- câmera presa no alvo ---
  c.addEffect("slowness", 400, { amplifier: 200 });
  p.addEffect("resistance", 400, { amplifier: 250 });
  (p as unknown as { lookAtEntity(e: Entity): void }).lookAtEntity(c);
  await wait(3);
  setCameraTrava(p, true);
  toggleLock(p);
  check("travou no chefe", lockTarget(p)?.id === c.id);
  await wait(30);
  check("parado: controle normal, para o mouse valer", p.getControlScheme() === ControlScheme.LockedPlayerRelativeStrafe, String(p.getControlScheme()));
  direcaoTeste.set(p.id, { x: 0, y: 1 });
  await wait(6);
  check("andando para o alvo: controle relativo à câmera", p.getControlScheme() === ControlScheme.CameraRelative, String(p.getControlScheme()));
  direcaoTeste.set(p.id, { x: 1, y: 0 });
  await wait(5);
  check("andando de lado: controle relativo à câmera", p.getControlScheme() === ControlScheme.CameraRelative, `${p.getControlScheme()}`);
  direcaoTeste.delete(p.id);
  await wait(10);
  const g = guinadaDaCamera(p) ?? NaN;
  const quer = (Math.atan2(-(c.location.x - p.location.x), c.location.z - p.location.z) * 180) / Math.PI;
  check("câmera olha para o alvo", Math.abs(((g - quer + 540) % 360) - 180) < 8, `${g.toFixed(0)} x ${quer.toFixed(0)}`);
  check("com chefe, a câmera presa também abre", recuoDaTrava(p) > 6, recuoDaTrava(p).toFixed(1));
  p.teleport(p.location, { rotation: { x: 0, y: g + 100 } });
  direcaoTeste.set(p.id, { x: 1, y: 0 });
  await wait(3);
  direcaoTeste.delete(p.id);
  const giros: number[] = [];
  for (let i = 0; i < 16; i++) {
    giros.push(p.getRotation().y);
    await wait(1);
  }
  const passos = giros.slice(1).map((y, i) => Math.abs(((y - giros[i] + 540) % 360) - 180));
  check("parou: vira para o alvo aos poucos", Math.max(...passos) < 60 && Math.abs(((p.getRotation().y - g + 540) % 360) - 180) < 8, passos.map((x) => x.toFixed(0)).join(" "));
  // folhas atrás do jogador
  const folhas = (bl: string) => p.dimension.runCommand(`fill ${b.x - 4} ${b.y} ${b.z - 3} ${b.x - 3} ${b.y + 5} ${b.z + 3} ${bl}`);
  folhas("oak_leaves");
  await wait(6);
  check("câmera presa não entra nas folhas", posDaTrava(p) > b.x - 2, (posDaTrava(p) - b.x).toFixed(1));
  check("câmera de ação aproxima com folhas atrás", presetQueCabe(p, "luta").includes("perto"), presetQueCabe(p, "luta"));
  folhas("air");
  await wait(2);
  check("sem folhas, volta à distância normal", presetQueCabe(p, "luta") === "fendas:acao_luta");
  // três alvos: chefe a leste (x+), um de cada lado
  const pl = p.location;
  const dir = p.dimension.spawnEntity("minecraft:zombie", { x: pl.x + 6, y: pl.y, z: pl.z + 5 });
  const esq = p.dimension.spawnEntity("minecraft:zombie", { x: pl.x + 6, y: pl.y, z: pl.z - 5 });
  for (const z of [dir, esq]) z.addEffect("slowness", 400, { amplifier: 200 });
  await wait(2);
  const onde = () => [p, c, dir, esq].map((e) => (e.isValid ? `${(e.location.x - pl.x).toFixed(1)},${(e.location.y - pl.y).toFixed(1)},${(e.location.z - pl.z).toFixed(1)}` : "sumiu")).join(" | ");
  check("troca para a direita", trocaAlvo(p, 1) && lockTarget(p)?.id === dir.id, onde());
  await wait(3);
  const meio = guinadaDaCamera(p) ?? 0;
  await wait(15);
  const fim = guinadaDaCamera(p) ?? 0;
  check("a câmera desliza até o novo alvo", Math.abs(meio - fim) > 3, `${meio.toFixed(0)} -> ${fim.toFixed(0)}`);
  check("troca para a esquerda volta ao chefe", trocaAlvo(p, -1) && lockTarget(p)?.id === c.id);
  check("de novo à esquerda", trocaAlvo(p, -1) && lockTarget(p)?.id === esq.id);
  const roda = new Set<string>();
  for (let i = 0; i < 3; i++) if (trocaAlvo(p, 0)) roda.add(lockTarget(p)!.id);
  check("a roda passa por todos e volta", roda.size === 3 && lockTarget(p)?.id === esq.id, `${roda.size} alvos`);
  // troca pelo toque: do mais perto ao mais longe, sem repetir até fechar a volta
  {
    const dist = (e: Entity) => Math.hypot(e.location.x - p.location.x, e.location.y - p.location.y, e.location.z - p.location.z);
    const outros = [c, dir].sort((a, b) => dist(a) - dist(b)).map((e) => e.id);
    const um = trocaPeloToque(p) && lockTarget(p)?.id;
    const dois = trocaPeloToque(p) && lockTarget(p)?.id;
    check("toque: vai para o mais perto, depois para o outro", um === outros[0] && dois === outros[1], [c, dir, esq].map((e) => dist(e).toFixed(1)).join(" "));
    trocaPeloToque(p);
    for (let i = 0; i < 3 && lockTarget(p)?.id !== esq.id; i++) trocaAlvo(p, 0);
  }
  toqueComeca(p);
  await wait(2);
  check("parado, o toque no agachar não troca", !toqueSolta(p) && lockTarget(p)?.id === esq.id);
  const sp = p as unknown as { moveRelative(x: number, y: number, v?: number): void; stopMoving(): void };
  sp.moveRelative(0, 1, 0.3);
  await wait(2);
  const mv = p.inputInfo.getMovementVector();
  if (Math.hypot(mv.x, mv.y) > 0.2) {
    toqueComeca(p);
    await wait(2);
    const foi = toqueSolta(p);
    await wait(7);
    check("andando, um toque troca", foi && lockTarget(p)?.id !== esq.id);
    const fica = lockTarget(p)?.id;
    toqueComeca(p);
    await wait(2);
    toqueSolta(p);
    await wait(2);
    toqueCancela(p);
    await wait(6);
    check("andando, toque seguido de ataque não troca", lockTarget(p)?.id === fica);
    const antes = lockTarget(p)?.id;
    toqueComeca(p);
    await wait(9);
    check("segurar não troca", !toqueSolta(p) && lockTarget(p)?.id === antes);
    toqueComeca(p);
    toqueCancela(p);
    check("com pulo ou ataque no meio, não troca", !toqueSolta(p) && lockTarget(p)?.id === antes);
    for (let i = 0; i < 3 && lockTarget(p)?.id !== esq.id; i++) trocaAlvo(p, 0);
  } else log("INFO [câmera] jogador simulado não informa o movimento; toque andando só no cliente");
  sp.stopMoving();
  await wait(30);
  check("parado e sem mouse, não troca sozinho", lockTarget(p)?.id === esq.id);
  const y0 = p.getRotation().y;
  for (let i = 1; i <= 6; i++) {
    p.setRotation({ x: 0, y: y0 + i * 8 });
    await wait(1);
  }
  check("puxão do mouse para a direita troca", lockTarget(p)?.id !== esq.id, lockTarget(p)?.typeId);
  const tq = lockTarget(p);
  await wait(30);
  const e2 = lockTarget(p);
  const yq = e2 ? (Math.atan2(-(e2.location.x - p.location.x), e2.location.z - p.location.z) * 180) / Math.PI : NaN;
  check("depois do puxão, fica no alvo e volta a encarar", e2?.id === tq?.id && Math.abs(((p.getRotation().y - yq + 540) % 360) - 180) < 15, `${p.getRotation().y.toFixed(0)} x ${yq.toFixed(0)}`);
  await wait(20);
  if (lockTarget(p)?.id !== dir.id) trocaAlvo(p, 1);
  dir.kill();
  await wait(5);
  check("guarda morto: a mira volta ao chefe, não ao outro guarda", lockTarget(p)?.id === c.id, lockTarget(p)?.typeId);
  // soltar a mira só com dois toques limpos
  const toca = async (golpe: boolean, dura = 2) => {
    toqueComeca(p);
    await wait(dura);
    if (golpe) toqueCancela(p);
    toqueSolta(p);
    await wait(2);
  };
  await toca(true);
  await toca(true);
  check("dois golpes pesados seguidos não soltam a mira", lockTarget(p)?.id === c.id);
  await toca(false, 9);
  await toca(false, 9);
  check("segurar duas vezes não solta a mira", lockTarget(p)?.id === c.id);
  botaoMira(p);
  await wait(14);
  check("botão da mira: um toque troca", lockTarget(p)?.id === esq.id, lockTarget(p)?.typeId);
  botaoMira(p);
  await wait(3);
  botaoMira(p);
  check("botão da mira: dois toques soltam", !lockTarget(p));
  await wait(12);
  botaoMira(p);
  check("botão da mira: um toque prende", !!lockTarget(p), lockTarget(p)?.typeId);
  await wait(12);
  if (lockTarget(p)?.id !== c.id) trocaAlvo(p, 1);
  esq.remove();
  check("volta ao chefe", lockTarget(p)?.id === c.id);
  await wait(16);
  p.teleport(p.location, { rotation: { x: 0, y: g + 120 } });
  await wait(2);
  viraParaAlvo(p);
  await wait(2);
  check("no golpe, o corpo vira para o alvo", Math.abs(((p.getRotation().y - g + 540) % 360) - 180) < 30, `${p.getRotation().y.toFixed(0)} x ${g.toFixed(0)}`);
  toggleLock(p);
  await wait(4);
  await wait(14);
  check("soltou: o mouse volta a virar o corpo", p.getControlScheme() === ControlScheme.LockedPlayerRelativeStrafe, String(p.getControlScheme()));
  check("soltou: controle volta ao normal", guinadaDaCamera(p) === undefined && p.getControlScheme() !== ControlScheme.CameraRelative, String(p.getControlScheme()));
  check("soltou: volta à câmera de ação", (camAtual.get(p.id) ?? "").startsWith("fendas:acao_"), camAtual.get(p.id));
  setCameraTrava(p, false);
  c.remove();
  some();
  await wait(70);
  r.lastCombat = system.currentTick;
  await espera("sem chefe, volta ao plano de luta", "fendas:acao_luta");
  p.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, new ItemStack("minecraft:iron_sword", 1));
  p.isSneaking = true;
  r.lastCombat = system.currentTick;
  await espera("golpe carregando fecha a câmera", "fendas:acao_carga");
  p.isSneaking = false;
  r.lastCombat = system.currentTick;
  await espera("soltou, volta à luta", "fendas:acao_luta");
  r.lastCombat = r.lastSwingTick = -9999;
  await espera("fim da luta, volta a explorar", "fendas:acao_explora");
  setCameraMode(p, "vanilla");
  await wait(8);
  check("no modo padrão a câmera de ação não mexe", !camAtual.has(p.id));
  chao("air");
}

async function run() {
  fails = 0;
  log("===== SIM CÂMERA/FEEL =====");
  const ow = world.getDimension("overworld");
  const sp = world.getDefaultSpawnLocation();
  const p: Player = spawnSimulatedPlayer({ dimension: ow, x: sp.x + 0.5, y: 120, z: sp.z + 0.5 }, "Camera" + (system.currentTick % 1000), GameMode.Survival);
  await wait(20);
  try {
    check("só duas câmeras valem", isCameraMode("acao") && isCameraMode("vanilla") && !isCameraMode("ombro"));
    p.setDynamicProperty("fendas:camMode", "batalha");
    check("quem usava uma câmera antiga fica na de ação", getCameraMode(p) === "acao", getCameraMode(p));
    p.isSneaking = true;
    onItemUse(p, "fendas:diario");
    check("Agachar + Diário vai para a clássica", getCameraMode(p) === "vanilla", getCameraMode(p));
    onItemUse(p, "fendas:diario");
    check("e volta para a de ação", getCameraMode(p) === "acao", getCameraMode(p));
    p.isSneaking = false;
    const inv = p.getComponent("minecraft:inventory")!.container!;
    for (const id of ["cajado_aprendiz", "selo_sagrado", "varinha_aprendiz"]) {
      const quer = RECEITA[id];
      inv.clearAll();
      for (const [i, n] of quer) inv.addItem(new ItemStack(i, n));
      const r = p.runCommand(`recipe give @s fendas:${id}`);
      check(`receita registrada: ${id}`, r.successCount > 0);
    }

    for (const m of MODES) {
      noThrow(`setCameraMode(${m}) não lança`, () => setCameraMode(p, m));
    }
    noThrow("reapplyCameraMode não lança", () => reapplyCameraMode(p));
    check("getCameraMode lê o último modo salvo", getCameraMode(p) === "vanilla", getCameraMode(p));

    await testaAcao(p);
    for (const k of KINDS) {
      noThrow(`hitFeel(${k}) não lança`, () => hitFeel(p, k));
    }
    noThrow("dodgeFeel não lança", () => dodgeFeel(p));
    noThrow("dashFeel não lança", () => dashFeel(p));

    noThrow("setFeelEnabled(false) não lança", () => setFeelEnabled(p, false));
    check("feelEnabled reflete o toggle", feelEnabled(p) === false);
    noThrow("hitFeel com feel desligado não lança", () => hitFeel(p, "heavy"));
    setFeelEnabled(p, true);

    noThrow("zefiraIntroCam não lança", () => zefiraIntroCam([p], { x: sp.x + 10, y: sp.y, z: sp.z + 10 }, { seconds: 1 }));
    await wait(30); // espera a restauração agendada rodar sem lançar em segundo plano
  } catch (e) {
    check("exceção não tratada no cenário", false, String(e));
  }
  try {
    (p as any).disconnect?.();
  } catch {}
  log(fails ? `===== SIM CÂMERA/FEEL: ${fails} FALHA(S) =====` : "===== SIM CÂMERA/FEEL OK =====");
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simcam") void run();
});
