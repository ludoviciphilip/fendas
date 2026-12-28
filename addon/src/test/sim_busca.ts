/**
 * A busca de lugar das estruturas raras com carregamento lento e com falha fingida: a região não pode ser
 * descartada, as áreas têm de ser soltas e a busca tem de acabar no prazo. Não constrói nada (tipo de
 * mentira). Roda dentro de `scriptevent fendas:simterreno` (`... busca` para só esta parte).
 */
import { system, world } from "@minecraft/server";
import { testeArea } from "../core/area";
import { LIMITE_BUSCA, esqueceTipoDeTeste, podeTentar, prazoDe, procuraSitio, registerStructureType, structureSites, testaRecusaAntiga, testaRegiao, testeBusca } from "../world/placement";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const TIPO = "teste_busca";
const TAM = 1500;

export async function simBusca(check: (nome: string, ok: boolean, extra?: string) => void): Promise<void> {
  let obras = 0;
  const registra = () => registerStructureType({
    id: TIPO,
    regionSize: TAM,
    triggerRadius: 1,
    minDistFromSpawn: 0,
    footprint: 8,
    semNivelar: true,
    // qualquer bioma do mundo de teste serve: o que se mede é o carregamento
    biomeSomente: ["minecraft"],
    aceitaBiomas: ["ocean", "river", "beach", "swamp", "frozen", "deep_dark", "mushroom_fields"],
    aguaMax: 1,
    mioloMax: [999, 999],
    tentativas: 2,
    recusa: () => undefined,
    build: function* () {
      obras++;
    },
  });
  registra();
  // a "semente" do teste: todo bioma fica um pouco ao lado de onde se procura
  testeBusca.biomas = ["minecraft:plains"];
  testeBusca.localizar = (de) => ({ x: de.x + 40, y: 64, z: de.z + 40 });
  testeArea.pedidas = new Set();
  const rx0 = Math.floor((TEST_ZONE_X + 40000) / TAM), rz0 = Math.floor((TEST_ZONE_Z - 30000) / TAM);
  const soltas = (quando: string) => {
    const presas = [...testeArea.pedidas!].filter((id) => world.tickingAreaManager.hasTickingArea(id));
    check(`${quando}: nenhuma área fica presa`, !presas.length, `${testeArea.pedidas!.size} pedidas; presas: ${presas.join(",") || "nenhuma"}`);
  };
  const meu = (rx: number, rz: number) => structureSites().find((s) => s.type === TIPO && s.rx === rx && s.rz === rz);
  try {
    // 1. falha em todo carregamento: a região continua valendo, com limite de tentativas
    testeArea.falha = (id) => id.startsWith("fendas_probe_");
    let r = await testaRegiao(TIPO, rx0, rz0);
    check("falha de carregamento não descarta a região", r?.status === "pending" && obras === 0, `status ${r?.status}`);
    check("depois de falhar, a geração natural espera antes de repetir", !podeTentar(`${TIPO}:${rx0},${rz0}`));
    soltas("com falha");

    // 2. o mesmo lugar, agora carregando devagar (7 s): constrói
    testeArea.falha = undefined;
    testeArea.atraso = 140;
    let t0 = system.currentTick;
    r = await testaRegiao(TIPO, rx0, rz0);
    check("carregamento lento (7 s): a obra sai na mesma região", r?.status === "done" && obras === 1, `status ${r?.status}, ${system.currentTick - t0} ticks`);
    soltas("com carregamento lento");
    testeArea.atraso = undefined;

    // 3. a primeira espera inteira da área falha (33 leituras): a segunda tentativa resolve
    let vez = 0;
    testeArea.falha = (id) => id.startsWith("fendas_probe_") && vez++ < 40;
    r = await testaRegiao(TIPO, rx0 + 2, rz0);
    check("falha passageira: tenta de novo e constrói", r?.status === "done", `status ${r?.status}`);
    testeArea.falha = undefined;

    // 4. recusa gravada pela versão anterior volta a ser examinada
    testaRecusaAntiga(TIPO, rx0 + 4, rz0);
    r = await testaRegiao(TIPO, rx0 + 4, rz0);
    check("região descartada pela versão anterior reabre", r?.status === "done", `status ${r?.status}`);

    // sem obras de pé, a busca tem de procurar
    esqueceTipoDeTeste(TIPO);
    registra();

    // 5. busca de um jogador com tudo falhando: acaba no prazo e nada vira "skipped"
    testeArea.falha = (id) => id.startsWith("fendas_probe_");
    const longe = { x: (rx0 + 20) * TAM + 750, z: rz0 * TAM + 750 };
    t0 = system.currentTick;
    let b = await procuraSitio(TIPO, longe, prazoDe(LIMITE_BUSCA));
    const levou = system.currentTick - t0;
    check("busca com tudo falhando termina em até 90 s", !b.center && levou <= 1800, `${Math.round(levou / 20)} s, motivo ${b.motivo}, ${b.regioes} região(ões)`);
    check("e nenhuma região foi descartada", !structureSites().some((s) => s.type === TIPO && s.status === "skipped"));
    check("o motivo dito é carga ou tempo, nunca terreno", b.motivo === "carga" || b.motivo === "tempo", b.motivo);
    soltas("depois da busca que falhou");
    testeArea.falha = undefined;

    // 6. sem o bioma: recusa de verdade, rápida e sem carregar terreno
    testeBusca.localizar = () => undefined;
    const antes = testeArea.pedidas.size;
    testeArea.pedidas.clear();
    t0 = system.currentTick;
    b = await procuraSitio(TIPO, { x: (rx0 + 40) * TAM + 750, z: rz0 * TAM + 750 }, prazoDe(LIMITE_BUSCA));
    check("sem o bioma por perto: diz isso no prazo e sem carregar terreno", b.motivo === "sem_bioma" && !testeArea.pedidas.size && system.currentTick - t0 <= 1800, `${b.motivo}, ${b.regioes} regiões em ${Math.round((system.currentTick - t0) / 20)} s; antes ${antes} áreas`);
    check("o registro fica como recusado", meu(rx0 + 40, rz0)?.status === "skipped");
  } finally {
    testeArea.falha = testeArea.atraso = testeArea.pedidas = undefined;
    testeBusca.localizar = testeBusca.biomas = undefined;
    esqueceTipoDeTeste(TIPO);
  }
}
