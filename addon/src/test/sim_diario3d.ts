/** 0.15.60: Diário e Emblema em 3D. Confere os sinais que movem o modelo na mão e que as regras seguem iguais.
 * scriptevent fendas:simdiario3d (SÓ no mundo de teste). O desenho e o movimento só o cliente mostra. */
import { EquipmentSlot, ItemStack, system } from "@minecraft/server";
import { abilitiesFor, handSet, selectedFor } from "../classes/abilities";
import { ACTS, type ActName } from "../combat/anim";
import { getRT, maxMp, maxSt } from "../combat/state";
import { getData } from "../core/data";
import { estaConjurando } from "../magia/conjuracao";
import { onItemUse } from "../main";
import { ESPERA, diario3dTeste } from "../ui/diario3d";
import { palco, wait } from "./sim_poderes_shadar";

async function run() {
  await palco("diario3d", "herdeiro", 12200, async (T) => {
    const { check, p, C } = T;
    const act = () => Number(p.getProperty("fendas:act"));
    const vez = () => Number(p.getProperty("fendas:act_n"));
    const n = (nome: ActName) => ACTS.indexOf(nome);
    const mao = (id: string) => p.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, new ItemStack(id, 1));
    const verdadeira = diario3dTeste.janela;
    let janelas = 0;
    let fecha = () => {};
    diario3dTeste.janela = () => {
      janelas++;
      return new Promise<void>((r) => (fecha = r));
    };
    try {
      await T.poe(T.eu, 0, 0);
      await T.olha({ x: C.x, y: C.y + 1.6, z: C.z + 12 });
      mao("fendas:diario");
      await wait(4);

      onItemUse(p, "fendas:diario");
      onItemUse(p, "fendas:diario"); // o segundo clique, ainda abrindo
      await wait(2);
      check("usar grava o gesto de abrir", act() === n("di_abre"), `${act()}`);
      check("a janela espera a capa abrir", janelas === 0, `${janelas}`);
      await wait(ESPERA + 2);
      check("dois usos seguidos abrem uma janela só", janelas === 1, `${janelas}`);
      onItemUse(p, "fendas:diario");
      await wait(ESPERA + 2);
      check("usar com a janela aberta não abre outra", janelas === 1 && act() === n("di_abre"), `${janelas} ${act()}`);
      fecha();
      await wait(3);
      check("o livro fecha quando a janela termina", act() === n("di_fecha"), `${act()}`);

      // janela que termina em erro
      diario3dTeste.janela = () => {
        janelas++;
        return Promise.reject(new Error("teste"));
      };
      onItemUse(p, "fendas:diario");
      await wait(ESPERA + 4);
      check("erro na janela também fecha o livro", janelas === 2 && act() === n("di_fecha"), `${janelas} ${act()}`);
      onItemUse(p, "fendas:diario");
      await wait(ESPERA + 4);
      check("depois do erro dá para abrir de novo", janelas === 3, `${janelas}`);

      // agachado: troca a câmera, sem abrir
      const antes = vez();
      p.isSneaking = true;
      await wait(3);
      onItemUse(p, "fendas:diario");
      await wait(ESPERA + 4);
      check("agachado não abre nem grava gesto", janelas === 3 && vez() === antes && act() === n("di_fecha"), `${janelas} ${act()}`);
      onItemUse(p, "fendas:diario"); // devolve a câmera
      p.isSneaking = false;
      await wait(3);

      // a janela de verdade, que o jogador simulado não responde: não pode sobrar erro nem trava
      diario3dTeste.janela = verdadeira;
      onItemUse(p, "fendas:diario");
      await wait(ESPERA + 20);
      check("com a janela de verdade o sim segue", p.isValid, `${act()}`);

      // ---- emblema ----
      mao("fendas:emblema");
      await T.alvo(0, 3); // um alvo à frente, para a técnica ter em quem sair
      await T.olha({ x: C.x, y: C.y + 1.2, z: C.z + 3 });
      await wait(4);
      const r = getRT(p);
      r.cd.clear();
      Object.assign(r, { mp: maxMp(getData(p)), st: maxSt(getData(p)), exhaustedUntil: 0 });
      const a = selectedFor(p, handSet(p));
      check("o emblema tem uma habilidade", !!a, `${abilitiesFor(p).map((x) => x.id).join()}`);
      const v = vez();
      onItemUse(p, "fendas:emblema");
      // sem esperar nenhum tick: a habilidade já saiu (recarga marcada ou ritual começado)
      check("a habilidade sai no mesmo tick", !!a && (r.cd.has(a.id) || estaConjurando(p)), `${a?.id} ${system.currentTick}`);
      await wait(2);
      check("o emblema grava o gesto", act() === n("em_usa") && vez() !== v, `${act()} ${v}->${vez()}`);
    } finally {
      diario3dTeste.janela = verdadeira;
    }
  });
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simdiario3d") void run();
});
