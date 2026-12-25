/** /fendas:teste: guardar e devolver o personagem sem nunca sobrescrever, e o que cada botão prepara.
 *  scriptevent fendas:simcomandoteste (SÓ no mundo de teste) */
import { system } from "@minecraft/server";
import { semRequisito } from "../build/memory";
import { getData, markDirty } from "../core/data";
import { distXZ, log } from "../core/util";
import { familiaresTeste } from "../magia/familiares";
import { poderesDe } from "../races/poderes";
import { estadoDe } from "../races/provacoes";
import {
  chamaFamiliar,
  comecaProvacao,
  concluiProvacao,
  devolvePersonagem,
  guardaLugar,
  liberaPoderes,
  preparaLuta,
  temLugarGuardado,
  temPersonagemGuardado,
  trocaPovo,
  voltar,
} from "../ui/teste";
import { palco, wait } from "./sim_poderes_shadar";

async function run() {
  await palco("comandoteste", "herdeiro", 7500, async (T) => {
    const { check, p, C } = T;
    const d = () => getData(p);
    d().lvl = 7;
    d().provas = [];
    delete d().poderesLivres;
    delete d().familiares;
    markDirty(p);
    const retrato = () => JSON.stringify([d().lvl, d().race, d().provas, d().poderesLivres, d().familiares, d().bonus, d().pts]);
    const antes = retrato();
    const livre = semRequisito.has(p.id);
    try {
      check("nada guardado: voltar não faz nada", !voltar(p));
      guardaLugar(p);
      check("preparar para lutar", preparaLuta(p) && d().lvl === 20 && temPersonagemGuardado(p), `${d().lvl}`);
      check("liberar poderes", liberaPoderes(p) && d().poderesLivres === true);
      check("trocar de povo", trocaPovo(p, "shadar") && d().race === "shadar", d().race);
      const q = poderesDe("shadar").find((x) => x.ordem === 2)!;
      check("começar provação", comecaProvacao(p, q.id) && estadoDe(p)?.id === q.id, estadoDe(p)?.id ?? "nenhuma");
      concluiProvacao(p);
      check("concluir provação", !!d().provas?.includes(q.id));
      check("chamar familiar", chamaFamiliar(p, "lobo") && familiaresTeste.ativos.get(p.id)?.k === "lobo");
      p.teleport(T.em(8, 8));
      guardaLugar(p); // segunda viagem: não pode trocar o lugar guardado
      await wait(5);
      check("voltar", voltar(p));
      await wait(30);
      check("volta o personagem inteiro, do primeiro teste", retrato() === antes, `nível ${d().lvl}, povo ${d().race}`);
      check("volta ao primeiro lugar", distXZ(p.location, C) < 2, `${p.location.x.toFixed(1)} ${p.location.z.toFixed(1)}`);
      check("requisitos como estavam", semRequisito.has(p.id) === livre);
      check("nada fica guardado", !temPersonagemGuardado(p) && !temLugarGuardado(p) && !estadoDe(p) && !devolvePersonagem(p));
      await wait(25);
      check("o familiar de teste vai embora", !familiaresTeste.ativos.has(p.id));
    } finally {
      voltar(p);
      familiaresTeste.recolhe(p.id);
    }
    log("[simcomandoteste] fim");
  });
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simcomandoteste") void run();
});
