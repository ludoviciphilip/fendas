/** Cabelos: propriedades, povos sem cabelo e saída da armadura sem mexer nela. Roda dentro de fendas:simarmaduras */
import { devolveTudo } from "../combat/state";
import { Player, system } from "@minecraft/server";
import { clipeDe } from "../combat/anim";
import { getData } from "../core/data";
import { activeLights } from "../core/light";
import { log } from "../core/util";
import { atualiza, kitArmaduras } from "../realm/armaduras";
import { comandoCabelo } from "../realm/cabelos";
import { CORES, CORTES } from "../realm/cabelos_dados";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
export async function simCabelos(p: Player): Promise<number> {
  let fails = 0;
  const check = (n: string, ok: boolean, x: unknown = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simcabelos]", n, String(x)));
  const d = getData(p), antes = { race: d.race, cabelo: d.cabelo, cor: d.cabeloCor };
  const le = () => `${p.getProperty("fendas:cabelo")}/${p.getProperty("fendas:cabelo_cor")}`;
  d.race = "shadar" as typeof d.race;
  let ruins = "";
  for (const c of CORTES) for (const k of CORES) {
    comandoCabelo(p, c.id, k.id);
    await wait(1);
    if (le() !== `${c.n}/${k.n}`) ruins += ` ${c.id}+${k.id}=${le()}`;
  }
  check(`${CORTES.length} cortes em ${CORES.length} cores`, !ruins, ruins);
  comandoCabelo(p, "nao_existe");
  check("corte desconhecido não muda nada", d.cabelo === CORTES[CORTES.length - 1].id, d.cabelo);
  comandoCabelo(p, "tranca", "ruivo");
  for (const [povo, n] of [["mudapele", 0], ["forjado", 0], ["ventano", 2], ["feerico", 2], ["herdeiro", 2]] as [string, number][]) {
    d.race = povo as typeof d.race;
    atualiza(p);
    await wait(2);
    check(`${povo}: ${n ? "mostra" : "não mostra"} o cabelo, e a escolha fica guardada`, p.getProperty("fendas:cabelo") === n && d.cabelo === "tranca", le());
  }
  kitArmaduras(p, "rei_sitiado", "f");
  await wait(6);
  check("armadura e cabelo convivem", p.getProperty("fendas:arm_elmo") === 26 && p.getProperty("fendas:cabelo") === 2, `${p.getProperty("fendas:arm_elmo")} ${le()}`);
  check("vestido longo troca o golpe pela versão de passo curto", clipeDe(p, "s_c1") === "s_c1_saia" && clipeDe(p, "hold_s_guard") === "hold_s_guard", clipeDe(p, "s_c1"));
  kitArmaduras(p, "cacador", "f");
  await wait(6);
  check("saia curta usa o golpe normal", clipeDe(p, "s_c1") === "s_c1", clipeDe(p, "s_c1"));
  kitArmaduras(p, "sol_morto", "f");
  await wait(30);
  check("a auréola ilumina em volta", activeLights() > 0, activeLights());
  comandoCabelo(p, "skin");
  await wait(2); // a propriedade só muda no tick seguinte
  check("volta para o da skin", p.getProperty("fendas:cabelo") === 0, le());
  const g = { lvl: d.lvl, pts: d.pts, bonus: { ...d.bonus } };
  Object.assign(d, { lvl: 10, pts: 3 });
  Object.assign(d.bonus, { int: 9, for: 6 });
  const livres = devolveTudo(p);
  check("respec devolve todos os pontos do nível", livres === 18 && d.pts === 18 && d.bonus.int === 0 && d.bonus.for === 0, livres);
  Object.assign(d, g);
  Object.assign(d, { race: antes.race, cabelo: antes.cabelo, cabeloCor: antes.cor, corpo: undefined, corte: undefined });
  atualiza(p);
  return fails;
}
