/**
 * Barreiras e efeitos longos no próprio jogador (core/camadas.ts): o número que cada propriedade mostra.
 * Usa um jogador de mentira, não precisa de mundo. Disparo: scriptevent fendas:simcorpo
 */
import { Player, system } from "@minecraft/server";
import {
  BARREIRA, BARREIRA_ARCANA, BARREIRA_BOLHA, BARREIRA_JURA, EFEITOS, EFEITOS_CORPO, EfeitoCorpo, acende, apaga, barreira, conta, limpaCorpo, valorNoCorpo,
} from "../core/camadas";
import { log } from "../core/util";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));

async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x: unknown = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simcorpo]", n, String(x)));
  log("----- sim corpo começou -----");
  const props: Record<string, number> = {};
  const gravados: number[] = [];
  const p = { id: `corpo${system.currentTick}`, isValid: true, getProperty: (k: string) => props[k] ?? 0, setProperty: (k: string, v: number) => void (k === EFEITOS && gravados.push(v), (props[k] = v)) } as unknown as Player;
  const E = EFEITOS_CORPO;
  try {
    // cada efeito ocupa o seu lugar no número, e todos juntos cabem na faixa da propriedade (0..65535)
    const nomes = Object.keys(E) as EfeitoCorpo[];
    const CONTAGEM: Partial<Record<EfeitoCorpo, number>> = { ossos: 5, hino: 6, passaro: 3 };
    for (const n of nomes) acende(p, n, 200, { valor: CONTAGEM[n] ?? 1 });
    const v = props[EFEITOS];
    const lido = (n: EfeitoCorpo) => Math.floor(v / E[n]) % (CONTAGEM[n] ? 8 : 2);
    check("todos juntos, cada um lido de volta", v <= 65535 && nomes.every((n) => lido(n) === (CONTAGEM[n] ?? 1)), v);
    limpaCorpo(p);
    check("limpar apaga tudo", props[EFEITOS] === 0, props[EFEITOS]);

    // barreira e bênção ao mesmo tempo
    barreira(p, "placas", BARREIRA_ARCANA + 1);
    acende(p, "forca", 200);
    check("barreira e bênção convivem", props[BARREIRA] === 6 && props[EFEITOS] === E.forca, `${props[BARREIRA]} ${props[EFEITOS]}`);
    barreira(p, "veu", 0);
    check("a saída de outra barreira não apaga a atual", props[BARREIRA] === 6, props[BARREIRA]);
    barreira(p, "placas", BARREIRA_JURA + 2);
    check("Juramento rachado é o 10", props[BARREIRA] === 10, props[BARREIRA]);
    barreira(p, "bolha", BARREIRA_BOLHA);
    barreira(p, "placas", 0);
    check("a bolha toma o lugar e fica", props[BARREIRA] === BARREIRA_BOLHA, props[BARREIRA]);
    barreira(p, "bolha", 0);
    check("barreira apagada", props[BARREIRA] === 0);
    apaga(p, "forca");
    check("apagar um efeito", props[EFEITOS] === 0, props[EFEITOS]);

    // prazo e condição
    let vale = true;
    acende(p, "egide", 6);
    acende(p, "pedrinhas", 200, { enquanto: () => vale });
    await wait(9);
    check("o prazo apaga só o que venceu", props[EFEITOS] === E.pedrinhas, props[EFEITOS]);
    vale = false;
    await wait(3);
    check("acabado o motivo, apaga", props[EFEITOS] === 0, props[EFEITOS]);

    // acender de novo: apaga por um tick, para o desenho recomeçar
    acende(p, "pressa", 40);
    await wait(3);
    gravados.length = 0;
    acende(p, "pressa", 40);
    await wait(3);
    check("relançar pisca e volta", gravados[0] === 0 && props[EFEITOS] === E.pressa, gravados.slice(0, 3).join(","));
    acende(p, "ossos", 200, { valor: 5 });
    conta(p, "ossos", 3);
    check("um osso a menos sem recomeçar", props[EFEITOS] === E.pressa + 3 && valorNoCorpo(p.id) === E.pressa + 3, props[EFEITOS]);
  } finally {
    limpaCorpo(p);
    barreira(p, "veu", 0);
  }
  log(`===== SIM (corpo) FIM: ${fails ? `${fails} FALHA(S)` : "tudo OK"} =====`);
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simcorpo") run().catch((e) => log("FALHA [simcorpo] erro:", String(e), (e as Error).stack ?? ""));
});
