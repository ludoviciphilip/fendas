import { marcasDe } from "./core/marcas";
import "./classes/abilities"; // primeiro de todos: por outro caminho, magia/passivas carrega antes de combat/combat e o mod não liga
import { defineBotaoMira, medeAtaque } from "./combat/lockon";
import { mostraEncantos } from "./combat/encantos";
import { startSustento } from "./core/sustento";
import { startPocoes } from "./magia/pocoes";
import { startEncantador } from "./realm/encantador";
import { devolveTudo } from "./combat/state";
import { comandoCabelo } from "./realm/cabelos";
import { recomeca } from "./races/poderes";
import { esqueceAparencia } from "./ui/criador";
import { aplicaCabelo } from "./realm/cabelos";
import { aplicaCorpo } from "./realm/corpos";
import {
  ItemStack,
  CommandPermissionLevel,
  CustomCommandParamType,
  CustomCommandStatus,
  EquipmentSlot,
  Player,
  system,
  world, Vector3 } from "@minecraft/server";
import { DIM_ARQ, DIM_EXP, isOverworld, alive, log, msg, norm, sub, showTitle, sound } from "./core/util";
import { aceitaRecomeco, flushDirty, forget, getData, markDirty, saveData } from "./core/data";
import { startCombat } from "./combat/combat";
import { startProjectiles } from "./combat/projectiles";
import { startVfx } from "./combat/vfx";
import { runVitrine, startVitrine } from "./test/vitrine";
import { startSoulbound } from "./core/soulbound";
import { startOficios } from "./oficios/oficios";
import { alternaCamera, startCameraSystem } from "./core/camera";
import { startCameraArma } from "./combat/camera_arma";
import { alternaCameraTrava, medeMouse, startCameraAcao } from "./combat/camera_acao";
import { startLockOn } from "./combat/lockon";
import { playAct, sinalDoGesto } from "./combat/anim";
import { applyVigor, dropRT, getRT, maxMp, maxSt, addXp, xpToNext } from "./combat/state";
import { startXp } from "./combat/xp";
import { startWeaponFx } from "./combat/weaponfx";
import { PROPRIAS, SKILLS, MAX_STONES, ashSkill, engrave, learn, migrate, missingReq, semRequisito } from "./build/memory";
import { habilidadeDoPergaminho } from "./build/pergaminho";
import { actNow } from "./combat/anim";
import { startLights } from "./core/light";
import { startSantuarioNpcs } from "./realm/santuario_npcs";
import { startAto1 } from "./quests/ato1";
import { startReactions } from "./combat/reactions";
import "./classes/cinzas";
import "./classes/cinzas2";
import "./classes/cinzas3";
import "./classes/cinzas4";
import "./classes/cinzas5";
import "./classes/arsenal";
import { agachaUsa, startTrocaTecnica } from "./combat/troca_tecnica";
import "./magia/varinhas";
import { VARINHAS, makeVarinha } from "./magia/varinhas_dados";
import "./classes/espadona";
import "./classes/curtas";
import "./classes/foice";
import "./classes/foice_lendarias"; // 0.16.4: Última Colheita e Três Badaladas
import "./classes/foice_cinzas";
import "./classes/luvas";
import "./magia/fatuo";
import "./magia/sapo";
import "./magia/nuvem";
import "./magia/constelacao";
import "./magia/livro";
import "./magia/sombra";
import "./magia/sementes";
import "./magia/sarca";
import "./magia/elementos"; // antes de ui/menu: a loja lê os nomes ao carregar
import "./magia/bardo_cancoes";
import "./magia/luz_sombra";
import "./magia/bencaos";
import "./magia/barreiras_magias";
import "./magia/veu";
import "./magia/selos";
import "./magia/continuas";
import { arenaTempo } from "./magia/tempo";
import "./magia/vida";
import "./magia/ilusao";
import "./magia/transmutacao";
import "./magia/adivinhacao";
import "./combat/vulto";
import { startNecromancia } from "./magia/necromancia";
import { clicaGatilho, startDistancia } from "./combat/distancia";
import { FLECHAS, TIROS, ehFogo } from "./combat/tiro_dados";
import "./classes/proprias";
import "./classes/tiro_cordas"; // 0.16.13: técnicas próprias das armas à distância, um arquivo por equipe
import "./classes/tiro_polvora";
import "./classes/tiro_vapor";
import { TECNICAS_TIRO } from "./build/tecnicas_tiro";
import { ABILITIES, castSelected, cycleAbility, handSet, nativeUse, startAbilities } from "./classes/abilities";
import { startMobs } from "./realm/mobs";
import { startFaixas } from "./realm/faixas";
import { ALTAR_POS, BOARD_POS, SHOP_POS, goArq, goHome, reskinArchipelago, startLairs, startRealm } from "./realm/arquipelago";
import { isBellAt, startBoss, summonZefira } from "./boss/zefira";
import { mesmaExpedicao, startExpeditions } from "./dungeon/expedicao";
import { ensureDaily, startQuests } from "./quests/quests";
import { startChains } from "./quests/chains";
import { startFeitosTiro } from "./quests/feitos_tiro";
import { NOMADE_TIPOS, invocaNomade, startNomades } from "./quests/nomades";
import { invocaAndarilho, startAndarilho } from "./quests/andarilho";
import { startMagos } from "./world/magos";
import { startPlacement } from "./world/placement";
import { ferreiro, kitArmaduras, startArmaduras } from "./realm/armaduras";
import { startTrajes } from "./realm/trajes";
import "./magia/lua_viuva";
import "./magia/rainha_lua";
import "./magia/lua_ceu";
import { startBossNames } from "./boss/bossnames";
import { allVillages, rebuildVillage, startVillages } from "./world/villages";
import { startEnemyAi, startEnemySpawning, spawnTestEnemy, ENEMY_KINDS } from "./world/enemies";
import { startAmbient } from "./world/ambient";
import { startStructureSystems } from "./world/dungeons";
import { startPistasMundo } from "./quests/pistas_mundo";
import { startHistoria1 } from "./quests/historia1";
import { sonhaJa, startSonhos } from "./quests/sonhos";
import { ENSAIO, abreVotacao, startVotacao } from "./quests/votacao";
import "./world/castles";
import { startAcademia } from "./world/academia";
import { startEnsino } from "./world/academia_ensino";
import { startConcede } from "./quests/concede";
import { startMissoes } from "./quests/etapas";
import "./quests/moldes/travessia";
import "./quests/moldes/licoes";
import "./quests/moldes/licoes_casas";
import { startCovenLicoes } from "./world/coven_licoes";
import { startAbadia } from "./world/abadia";
import { startEnsinoAbadia } from "./world/abadia_ensino";
import { startCasasBruxa } from "./world/casas_bruxa";
import { startCoven } from "./world/coven";
import { startAnfiteatro } from "./world/anfiteatro";
import { startObraDePoder } from "./world/lugares_poder_obra";
import { startLaboratorio } from "./world/laboratorio";
import { startIrmas } from "./boss/irmas";
import { startExperimento } from "./boss/experimento";
import { startReitor } from "./boss/reitor";
import { startAtor } from "./boss/ator";
import { startLugaresDeEnsino } from "./world/alq";
import { startAlquimia } from "./quests/alquimia";
import { startBruxas } from "./quests/bruxas";
import { chegadaDe, structureSites, procuraSitio, constroiParaTeste, podeForcar, prazoDe, LIMITE_BUSCA, Busca, Prazo, structureGroup, registeredTypeIds, findSafeStandY, SiteRecord } from "./world/placement";
import { ashMenu, adminRaceMenu, altarMenu, classMenu, firstRaceMenu, aposPovo, openDiario, questList, shopMenu, starterKit } from "./ui/menu";
import { usaDiario } from "./ui/diario3d";
import { runSelfTest } from "./test/selftest";
import "./races/poderes_mudapele"; // um arquivo por povo (races/poderes.ts)
import "./races/poderes_shadar";
import "./races/poderes_feerico";
import "./races/poderes_ventano";
import "./races/poderes_forjado";
import "./races/poderes_herdeiro";
import { arena, avisaCorpo, criador, criadorTeste } from "./ui/criador";
import { contem, nevoaTeste } from "./boss/nevoa";
import "./magia/realidade"; // depois dos povos (usa poderes_shadar)
import { magiasDeTeste } from "./magia/kit_teste";
import { maestriaDeTeste } from "./ui/maestria";
import "./realm/armaduras_magia";
import "./magia/reflexo";
import "./magia/combinadas";
import "./magia/artefatos"; // depois de realidade: a mão de mana fica com o clique primeiro
import "./magia/bardo";
import { ARTEFATOS, makeArtefato } from "./magia/artefatos_dados";
import { familiarDeTeste, paginaDeFamiliares, startFamiliares } from "./magia/familiares";
import { zera as zeraProvacao } from "./races/provacoes"; // as provações das vilas; depois dos povos
import { testeGanchos } from "./ui/teste"; // registra o /fendas:teste
import { abreGrimorio, grimorioGanchos } from "./ui/grimorio";
import { usaPagina } from "./magia/grimorio";
import { definePvp, podeFerir, pvpGanchos } from "./combat/pvp";
import { startVassouras } from "./magia/vassouras";
import { daVassouras } from "./magia/vassouras_dados";
import { startFavores, textoDaLua } from "./magia/favores";
grimorioGanchos.lua = textoDaLua;
import { startLugaresPoder } from "./world/lugares_poder";
import { startGuardioes } from "./world/guardioes";
import { startCaldeirao } from "./magia/caldeirao";
import "./magia/caldeirao_tela";
import { vantagemDeBruxa } from "./magia/caldeirao_vantagem";
import { bruxaGancho, startPreparos } from "./magia/preparos_efeitos"; // por último: no alto, puxava combat.ts antes da hora
import "./combat/numeros"; // 0.16.1: número de dano (opção do jogador)
import { startGuarda } from "./combat/guarda"; // 0.16.7: escudos
import { startGuardadas } from "./quests/guardadas"; // 0.16.19

// ---------------- registro (startup) ----------------
system.beforeEvents.startup.subscribe((ev) => {
  const cr = ev.customCommandRegistry;
  cr.registerCommand(
    { name: "fendas:menu", description: "Abre o Diário do Andarilho", permissionLevel: CommandPermissionLevel.Any },
    (origin) => {
      const p = origin.sourceEntity;
      if (p?.typeId === "minecraft:player") system.run(() => void openDiario(p as Player));
      return { status: CustomCommandStatus.Success };
    }
  );
  cr.registerCommand(
    { name: "fendas:arquipelago", description: "Viaja ao Arquipélago Celeste (admin)", permissionLevel: CommandPermissionLevel.GameDirectors, cheatsRequired: false },
    (origin) => {
      const p = origin.sourceEntity;
      if (p?.typeId === "minecraft:player") system.run(() => void goArq(p as Player));
      return { status: CustomCommandStatus.Success };
    }
  );
  cr.registerCommand(
    {
      name: "fendas:vitrine",
      description: "Mostra os efeitos visuais do Fendas",
      permissionLevel: CommandPermissionLevel.GameDirectors,
      cheatsRequired: false,
      optionalParameters: [{ name: "efeito", type: CustomCommandParamType.String }],
    },
    (origin, efeito?: string) => {
      const p = origin.sourceEntity;
      if (p?.typeId === "minecraft:player") system.run(() => runVitrine(p as Player, efeito ?? ""));
      return { status: CustomCommandStatus.Success };
    }
  );
  // ---- comandos de teste (operadores; funcionam sem cheats) ----
  const asPlayer = (origin: { sourceEntity?: { typeId: string } }, fn: (p: Player) => void) => {
    const p = origin.sourceEntity;
    if (p?.typeId !== "minecraft:player") return { status: CustomCommandStatus.Failure, message: "Use dentro do jogo." };
    system.run(() => fn(p as Player));
    return { status: CustomCommandStatus.Success };
  };
  cr.registerCommand(
    {
      name: "fendas:nivel",
      description: "Define seu nível do Fendas (admin, teste)",
      permissionLevel: CommandPermissionLevel.GameDirectors,
      cheatsRequired: false,
      mandatoryParameters: [{ name: "nivel", type: CustomCommandParamType.Integer }],
    },
    (origin, lvl: number) =>
      asPlayer(origin, (p) => {
        const d = getData(p);
        const target = Math.max(1, Math.min(999, Math.floor(lvl)));
        if (target <= d.lvl) {
          d.lvl = target;
          d.xp = 0;
          d.pts = Math.max(0, 2 * (target - 1) - Object.values(d.bonus).reduce((s, v) => s + v, 0));
          markDirty(p);
          applyVigor(p);
          msg(p, `§eNível definido: ${target}`);
          return;
        }
        let need = -d.xp;
        for (let l = d.lvl; l < target; l++) need += xpToNext(l);
        const rest = d.rest;
        d.rest = 0;
        addXp(p, need, "admin");
        d.rest = rest;
        markDirty(p);
      })
  );
  cr.registerCommand(
    {
      name: "fendas:recarregar",
      description: "Zera recargas e enche stamina/mana (admin, teste)",
      permissionLevel: CommandPermissionLevel.GameDirectors,
      cheatsRequired: false,
    },
    (origin) =>
      asPlayer(origin, (p) => {
        const r = getRT(p);
        const d = getData(p);
        r.cd.clear();
        r.st = maxSt(d);
        r.mp = maxMp(d);
        r.exhaustedUntil = 0;
        p.onScreenDisplay.setActionBar("§aRecargas zeradas, stamina e mana cheias");
      })
  );
  cr.registerCommand(
    { name: "fendas:classe", description: "Troca de classe de graça (admin, teste)", permissionLevel: CommandPermissionLevel.GameDirectors, cheatsRequired: false },
    (origin) => asPlayer(origin, (p) => void classMenu(p, true))
  );
  cr.registerCommand(
    { name: "fendas:raca", description: "Troca de povo de graça (admin, teste)", permissionLevel: CommandPermissionLevel.GameDirectors, cheatsRequired: false },
    (origin) => asPlayer(origin, (p) => void adminRaceMenu(p))
  );
  cr.registerCommand(
    {
      name: "fendas:pvp",
      description: "Liga ou desliga o seu PvP (ferir e ser ferido por jogadores)",
      permissionLevel: CommandPermissionLevel.Any,
      cheatsRequired: false,
      optionalParameters: [{ name: "estado", type: CustomCommandParamType.String }],
    },
    (origin, estado?: string) => {
      const q = estado?.toLowerCase();
      if (q !== undefined && q !== "liga" && q !== "desliga") return { status: CustomCommandStatus.Failure, message: "Use /fendas:pvp, /fendas:pvp liga ou /fendas:pvp desliga." };
      return asPlayer(origin, (p) => void definePvp(p, q === undefined ? undefined : q === "liga"));
    }
  );
  cr.registerCommand(
    { name: "fendas:camera", description: "Troca entre a câmera clássica e a de ação", permissionLevel: CommandPermissionLevel.Any, cheatsRequired: false },
    (origin) => asPlayer(origin, (p) => void alternaCamera(p))
  );
  cr.registerCommand(
    { name: "fendas:cameratrava", description: "Câmera presa no alvo travado (liga e desliga)", permissionLevel: CommandPermissionLevel.Any, cheatsRequired: false },
    (origin) => asPlayer(origin, (p) => alternaCameraTrava(p))
  );
  cr.registerCommand(
    { name: "fendas:testemouse", description: "Mede se o mouse chega ao servidor com a câmera presa (diagnóstico)", permissionLevel: CommandPermissionLevel.GameDirectors, cheatsRequired: false },
    (origin) => asPlayer(origin, (p) => medeMouse(p))
  );
  cr.registerCommand(
    { name: "fendas:animteste", description: "Testa as animações próprias (diagnóstico)", permissionLevel: CommandPermissionLevel.GameDirectors, cheatsRequired: false },
    (origin) =>
      asPlayer(origin, (p) => {
        const run = (c: string) => () => void p.runCommand(c);
        // v0.7.1: 6 s por pose, marcada como "ação" para a postura automática não atropelar
        const pose = (k: string) => () => {
          actNow.set(p.id, { name: `calib_${k}`, start: system.currentTick, until: system.currentTick + 125 });
          p.runCommand(`playanimation @s animation.fendas.calib_${k} none 0.1 "query.anim_time > 5.8" fendas_act`);
          showTitle(p, `§e${k.toUpperCase()}`, { fadeInDuration: 0, stayDuration: 100, fadeOutDuration: 10, subtitle: "§7para onde a lâmina aponta?" });
        };
        const seq: [string, () => void][] = [
          ["§eA§f arma no ombro?", pose("a")],
          ["§eB§f arma no ombro?", pose("b")],
          ["§eC§f arma no ombro?", pose("c")],
          ["§eD§f arma no ombro?", pose("d")],
          ["§eE§f arma no ombro?", pose("e")],
          ["§eF§f arma no ombro?", pose("f")],
        ];
        seq.forEach(([label, fn], i) =>
          system.runTimeout(() => {
            try {
              p.sendMessage(`§7[${i + 1}/${seq.length}] ${label}`);
              fn();
            } catch (e) {
              p.sendMessage(`§c  erro: ${String(e)}`);
            }
          }, 20 + i * 130)
        );
        p.sendMessage("§7Segure uma espada, fique parado em 3ª pessoa e me diga, em cada letra (A–F), para onde a lâmina aponta.");
      })
  );
  cr.registerCommand(
    {
      name: "fendas:cinzas",
      description: "Entrega as Cinzas de um tipo de arma, já gravadas (admin, teste)",
      permissionLevel: CommandPermissionLevel.GameDirectors,
      cheatsRequired: false,
      optionalParameters: [{ name: "tipo", type: CustomCommandParamType.String }],
    },
    (origin, tipo?: string) => asPlayer(origin, (p) => kitCinzas(p, tipo))
  );
  cr.registerCommand(
    {
      name: "fendas:tecnicas",
      description: "Entrega as 12 armas à distância e libera as técnicas delas (admin, teste)",
      permissionLevel: CommandPermissionLevel.GameDirectors,
      cheatsRequired: false,
    },
    (origin) => asPlayer(origin, (p) => kitTecnicas(p))
  );
  cr.registerCommand(
    {
      name: "fendas:arsenal",
      description: "Entrega todas as armas especiais, katanas, espadonas e foices (admin, teste)",
      permissionLevel: CommandPermissionLevel.GameDirectors,
      cheatsRequired: false,
    },
    (origin) => asPlayer(origin, (p) => kitArsenal(p))
  );
  cr.registerCommand(
    {
      name: "fendas:armaduras",
      description: "Veste um conjunto, ou libera as aparências e entrega materiais (admin, teste)",
      permissionLevel: CommandPermissionLevel.GameDirectors,
      cheatsRequired: false,
      optionalParameters: [
        { name: "conjunto", type: CustomCommandParamType.String },
        { name: "corte", type: CustomCommandParamType.String },
      ],
    },
    (origin, id?: string, corte?: string) => asPlayer(origin, (p) => kitArmaduras(p, id, corte))
  );
  cr.registerCommand(
    {
      name: "fendas:cabelo",
      description: "Troca o cabelo 3D: corte e cor (sem nada, abre a janela)",
      permissionLevel: CommandPermissionLevel.GameDirectors,
      cheatsRequired: false,
      optionalParameters: [
        { name: "corte", type: CustomCommandParamType.String },
        { name: "cor", type: CustomCommandParamType.String },
      ],
    },
    (origin, corte?: string, cor?: string) => asPlayer(origin, (p) => comandoCabelo(p, corte, cor))
  );
  cr.registerCommand(
    { name: "fendas:novo", description: "Apaga o SEU personagem e volta à escolha de povo; os itens ficam (admin, teste)", permissionLevel: CommandPermissionLevel.GameDirectors, cheatsRequired: false },
    (origin) => asPlayer(origin, (p) => void personagemNovo(p))
  );
  cr.registerCommand(
    {
      name: "fendas:respec",
      description: "Devolve todos os pontos de atributo gastos (admin, teste)",
      permissionLevel: CommandPermissionLevel.GameDirectors,
      cheatsRequired: false,
    },
    (origin) => asPlayer(origin, (p) => msg(p, `§e${devolveTudo(p)} pontos livres. §7Distribua no Diário, em Atributos. Para trocar de origem: /fendas:classe`))
  );
  cr.registerCommand(
    { name: "fendas:familiar", description: "Abre a página dos seus familiares", permissionLevel: CommandPermissionLevel.Any, cheatsRequired: false },
    (origin) => asPlayer(origin, (p) => void paginaDeFamiliares(p))
  );
  cr.registerCommand(
    {
      name: "fendas:familiarteste",
      description: "Põe um familiar selvagem na sua frente: lobo, lume, vigia, gralha ou passaro (admin, teste)",
      permissionLevel: CommandPermissionLevel.GameDirectors,
      cheatsRequired: false,
      mandatoryParameters: [{ name: "nome", type: CustomCommandParamType.String }],
    },
    (origin, nome: string) => asPlayer(origin, (p) => familiarDeTeste(p, nome))
  );
  cr.registerCommand(
    {
      name: "fendas:botaomira",
      description: "Reserva um espaço da barra (1 a 9) como botão da mira; 0 desliga",
      permissionLevel: CommandPermissionLevel.Any,
      cheatsRequired: false,
      mandatoryParameters: [{ name: "espaco", type: CustomCommandParamType.Integer }],
    },
    (origin, n: number) => asPlayer(origin, (p) => defineBotaoMira(p, n))
  );
  cr.registerCommand(
    { name: "fendas:medeataque", description: "Mede o botão de ataque segurado (teste)", permissionLevel: CommandPermissionLevel.GameDirectors, cheatsRequired: false },
    (origin) => asPlayer(origin, (p) => medeAtaque(p))
  );
  cr.registerCommand(
    { name: "fendas:encantos", description: "Entrega uma arma por encantamento (admin, teste)", permissionLevel: CommandPermissionLevel.GameDirectors, cheatsRequired: false },
    (origin) => asPlayer(origin, (p) => mostraEncantos(p))
  );
  cr.registerCommand(
    {
      name: "fendas:tiro",
      description: "Entrega os arcos com as Cinzas novas, as armas de fogo e a munição (admin, teste)",
      permissionLevel: CommandPermissionLevel.GameDirectors,
      cheatsRequired: false,
    },
    (origin) => asPlayer(origin, (p) => kitTiro(p))
  );
  cr.registerCommand(
    {
      name: "fendas:magias",
      description: "Aprende e memoriza um domínio de magia inteiro; volta desfaz (admin, teste)",
      permissionLevel: CommandPermissionLevel.GameDirectors,
      cheatsRequired: false,
      optionalParameters: ["dominio", "e_mais", "e_outro"].map((name) => ({ name, type: CustomCommandParamType.String })),
    },
    (origin, ...dominios: (string | undefined)[]) => asPlayer(origin, (p) => void magiasDeTeste(p, dominios.filter(Boolean).join(" ")))
  );
  cr.registerCommand(
    {
      name: "fendas:maestria",
      description: "Põe uma magia, ou tudo, num nível de maestria de 1 a 5 (admin, teste)",
      permissionLevel: CommandPermissionLevel.GameDirectors,
      cheatsRequired: false,
      optionalParameters: [
        { name: "magia", type: CustomCommandParamType.String },
        { name: "nivel", type: CustomCommandParamType.Integer },
      ],
    },
    (origin, magia?: string, nivel?: number) => asPlayer(origin, (p) => maestriaDeTeste(p, magia, nivel))
  );
  cr.registerCommand(
    {
      name: "fendas:livre",
      description: "Liga ou desliga o uso de técnicas e magias sem os atributos (admin, teste)",
      permissionLevel: CommandPermissionLevel.GameDirectors,
      cheatsRequired: false,
    },
    (origin) =>
      asPlayer(origin, (p) => {
        const liga = !semRequisito.delete(p.id);
        if (liga) semRequisito.add(p.id);
        msg(p, liga ? "§aRequisitos de atributo liberados até o servidor reiniciar." : "§eRequisitos de atributo valendo de novo.");
      })
  );
  cr.registerCommand(
    {
      name: "fendas:xp",
      description: "Dá XP do Fendas (admin)",
      permissionLevel: CommandPermissionLevel.GameDirectors,
      cheatsRequired: false,
      mandatoryParameters: [{ name: "quantidade", type: CustomCommandParamType.Integer }],
    },
    (origin, amount: number) => {
      const p = origin.sourceEntity;
      if (p?.typeId === "minecraft:player") system.run(() => addXp(p as Player, amount, "admin"));
      return { status: CustomCommandStatus.Success };
    }
  );
  cr.registerCommand(
    {
      name: "fendas:reskin",
      description: "Reconverte os blocos antigos do Arquipélago para o palete celeste (admin)",
      permissionLevel: CommandPermissionLevel.Admin,
      cheatsRequired: false,
    },
    (origin) => {
      const p = origin.sourceEntity;
      const say = (s: string) => {
        log(s);
        if (p?.typeId === "minecraft:player") msg(p as Player, s);
      };
      system.run(() => void reskinArchipelago(say));
      return { status: CustomCommandStatus.Success };
    }
  );
  // ---- comandos de playtest do Mundo Vivo v0.11 (ver docs/relatorio QA siminimigos/simdungeon) ----
  cr.registerCommand(
    {
      name: "fendas:locais",
      description: "Lista sítios de estruturas gerados e candidatos (admin, teste)",
      permissionLevel: CommandPermissionLevel.GameDirectors,
      cheatsRequired: false,
      optionalParameters: [{ name: "tipo", type: CustomCommandParamType.String }],
    },
    (origin, tipo?: string) => {
      const p = origin.sourceEntity;
      if (p?.typeId !== "minecraft:player") return { status: CustomCommandStatus.Failure, message: "Use dentro do jogo." };
      system.run(() => void listarLocais(p as Player, tipo ?? ""));
      return { status: CustomCommandStatus.Success };
    }
  );
  cr.registerCommand(
    {
      name: "fendas:irpara",
      description: "Teleporta pro sítio mais próximo do tipo (gera se só for candidato) (admin, teste)",
      permissionLevel: CommandPermissionLevel.GameDirectors,
      cheatsRequired: false,
      mandatoryParameters: [{ name: "tipo", type: CustomCommandParamType.String }],
      optionalParameters: [{ name: "forcar", type: CustomCommandParamType.String }],
    },
    (origin, tipo: string, forcar?: string) => {
      const p = origin.sourceEntity;
      if (p?.typeId !== "minecraft:player") return { status: CustomCommandStatus.Failure, message: "Use dentro do jogo." };
      system.run(() => void irParaLocal(p as Player, tipo, forcar === "forcar"));
      return { status: CustomCommandStatus.Success };
    }
  );
  cr.registerCommand(
    {
      name: "fendas:votar",
      description: "Ensaio da votação com quem estiver perto; vale até com uma pessoa e não muda nada (admin, teste)",
      permissionLevel: CommandPermissionLevel.GameDirectors,
      cheatsRequired: false,
    },
    (origin) => {
      const p = origin.sourceEntity;
      if (p?.typeId !== "minecraft:player") return { status: CustomCommandStatus.Failure, message: "Use dentro do jogo." };
      system.run(() => void abreVotacao(p as Player, ENSAIO));
      return { status: CustomCommandStatus.Success };
    }
  );
  cr.registerCommand(
    {
      name: "fendas:sonhar",
      description: "Mostra um sonho agora; com \"junto\", o compartilhado para quem estiver perto (admin, teste)",
      permissionLevel: CommandPermissionLevel.GameDirectors,
      cheatsRequired: false,
      optionalParameters: [{ name: "tipo", type: CustomCommandParamType.String }],
    },
    (origin, tipo?: string) => {
      const p = origin.sourceEntity;
      if (p?.typeId !== "minecraft:player") return { status: CustomCommandStatus.Failure, message: "Use dentro do jogo." };
      system.run(() => sonhaJa(p as Player, tipo));
      return { status: CustomCommandStatus.Success };
    }
  );
  cr.registerCommand(
    {
      name: "fendas:reconstruir",
      description: "Refaz a vila em que você está com o visual atual. APAGA o que houver dentro dela (admin)",
      permissionLevel: CommandPermissionLevel.GameDirectors,
      cheatsRequired: false,
    },
    (origin) => {
      const p = origin.sourceEntity;
      if (p?.typeId !== "minecraft:player") return { status: CustomCommandStatus.Failure, message: "Use dentro do jogo." };
      system.run(() => void reconstruirVila(p as Player));
      return { status: CustomCommandStatus.Success };
    }
  );
  cr.registerCommand(
    {
      name: "fendas:invocar",
      description: "Invoca um dos 12 inimigos do Mundo Vivo na sua frente (admin, teste)",
      permissionLevel: CommandPermissionLevel.GameDirectors,
      cheatsRequired: false,
      mandatoryParameters: [{ name: "inimigo", type: CustomCommandParamType.String }],
    },
    (origin, inimigo: string) => {
      const p = origin.sourceEntity;
      if (p?.typeId !== "minecraft:player") return { status: CustomCommandStatus.Failure, message: "Use dentro do jogo." };
      system.run(() => invocarInimigo(p as Player, inimigo));
      return { status: CustomCommandStatus.Success };
    }
  );
});

// ---------------- jogadores ----------------
function onJoin(p: Player) {
  const d = getData(p);
  const hours = (Date.now() - d.lastSeen) / 3.6e6;
  if (hours > 0.25) {
    d.rest = Math.min(1500, d.rest + Math.floor(hours * 50));
    markDirty(p);
  }
  const r = getRT(p);
  r.st = maxSt(d);
  r.mp = maxMp(d);
  r.vigorApplied = -1;
  applyVigor(p);
  ensureDaily(p);
  starterKit(p);
  migrate(p); // v0.8: classes → origem + memória
  aplicaCorpo(p);
  system.runTimeout(() => p.isValid && avisaCorpo(p), 100);
  if (d.rest > 0) msg(p, `§dXP de descanso: +${Math.floor(d.rest)} §7(dobra o XP ganho até acabar)`);
}

/** /fendas:novo: tudo do personagem volta ao começo, menos a mochila */
export async function personagemNovo(p: Player): Promise<void> {
  zeraProvacao(p);
  aceitaRecomeco(p);
  recomeca(p, true);
  esqueceAparencia(p);
  aplicaCorpo(p);
  aplicaCabelo(p);
  msg(p, "§ePersonagem novo. §7Escolha o povo; se fechar a janela, use o Emblema.");
  await firstRaceMenu(p);
}

/** kit de teste: as sete Cinzas já gravadas em armas e as duas técnicas aprendidas */
export const KIT_CINZAS: [string, string][] = [
  ["giro_lamina", "minecraft:iron_axe"],
  ["investida", "fendas:adaga_ferro"],
  ["pisotao", "fendas:alabarda_ferro"],
  ["fio_execucao", "minecraft:iron_sword"],
  ["fenda_terrestre", "fendas:maca_ferro"],
  ["lanca_gancho", "fendas:gale_spear"],
  ["passo_fantasma", "minecraft:iron_sword"],
  ["grito_guerra", "fendas:maca_ferro"],
  ["contra_golpe", "minecraft:iron_sword"],
  ["machado_giratorio", "minecraft:iron_axe"],
  ["furia_lenhador", "minecraft:iron_axe"],
  ["danca_sombras", "fendas:adaga_ferro"],
  ["marca_carrasco", "fendas:adaga_ferro"],
  ["lua_cheia", "fendas:alabarda_ferro"],
  ["salto_dragao", "fendas:alabarda_ferro"],
  ["corte_lunar", "minecraft:iron_sword"],
  ["sino_quebrado", "fendas:maca_ferro"],
  ["mil_estocadas", "fendas:gale_spear"],
  ["mare_alta", "minecraft:trident"],
  ["jardim_laminas", "minecraft:iron_sword"],
  ["valsa_aco", "minecraft:iron_sword"],
  ["racha_couraca", "minecraft:iron_axe"],
  ["ciclone_rubro", "minecraft:iron_axe"],
  ["colheita_vermelha", "minecraft:iron_axe"],
  ["leque_punhais", "fendas:adaga_ferro"],
  ["veu_fumaca", "fendas:adaga_ferro"],
  ["veneno_antigo", "fendas:adaga_ferro"],
  ["foice_lancada", "fendas:ceifa_inverno"],
  ["lua_minguante", "fendas:foice_ferro"],
  ["hora_marcada", "fendas:foice_diamante"],
  ["espantalho", "fendas:foice_ferro"],
  ["sulco", "fendas:foice_ferro"],
  ["ultima_safra", "fendas:foice_ferro"],
  ["moinho_aco", "fendas:alabarda_ferro"],
  ["estandarte", "fendas:alabarda_ferro"],
  ["ceifa_reunida", "fendas:alabarda_ferro"],
  ["martelo_juizo", "fendas:maca_ferro"],
  ["pele_ferro", "fendas:maca_ferro"],
  ["abalo", "fendas:maca_ferro"],
  ["lanca_relampago", "fendas:gale_spear"],
  ["voo_andorinha", "fendas:gale_spear"],
  ["muralha", "fendas:espadona_ferro"],
  ["rebatida", "fendas:espadona_ferro"],
  ["enterro", "fendas:espadona_ferro"],
  ["teimosia", "fendas:espadona_ferro"],
  ["horizonte", "fendas:espadona_ferro"],
  ["ariete", "fendas:espadona_ferro"],
  ["quebra_guarda", "fendas:espada_curta_ferro"],
  ["vaivem", "fendas:espada_curta_ferro"],
  ["duelo", "fendas:espada_curta_ferro"],
  ["tesoura", "fendas:espada_curta_ferro"],
  ["ultima_legua", "fendas:espada_curta_ferro"],
  ["arremesso_volta", "fendas:machadinha_ferro"],
  ["lenha_seca", "fendas:machadinha_ferro"],
  ["rasteira", "fendas:machadinha_ferro"],
  ["ricochete", "fendas:machadinha_ferro"],
  ["cravada", "fendas:machadinha_ferro"],
  ["rajada", "fendas:luvas_ferro"],
  ["gancho_ceu", "fendas:luvas_ferro"],
  ["tremor", "fendas:luvas_ferro"],
  ["agarrao", "fendas:luvas_ferro"],
  ["ossos_ferro", "fendas:luvas_ferro"],
  ["saque_relampago", "fendas:katana_ferro"],
  ["flores_aco", "fendas:noctambula"],
  ["agua_corrente", "fendas:katana_ferro"],
  ["pacto_rubro", "fendas:katana_ferro"],
  ["ultimo_clique", "fendas:katana_ferro"],
  ["corta_flechas", "fendas:katana_ferro"],
  ["olho_mar", "minecraft:trident"],
  ["arpao", "minecraft:trident"],
  ["chamado_tormenta", "minecraft:trident"],
  ["abraco_mare", "minecraft:trident"],
  ["tiro_certeiro", "fendas:mosquete"],
  ["bala_explosiva", "fendas:bacamarte"],
  ["mao_ligeira", "fendas:pistola"],
  ["coronhada", "fendas:rifle_bobina"],
  ["chuva_chumbo", "fendas:repetidor"],
];
export const CINZAS_ARCO = ["chuva_flechas", "flecha_estelar", "leque_flechas", "flecha_ancora", "salto_falcao", "olho_falcao", "cao_caca", "flecha_partida"];
export function kitArsenal(p: Player) {
  const inv = p.getComponent("minecraft:inventory")!.container;
  semRequisito.add(p.id);
  for (const [id, n] of [...Object.values(PROPRIAS).map((x) => [x.item, 1]), ["fendas:katana_ferro", 1], ["fendas:katana_diamante", 1], ["fendas:espadona_ferro", 1], ["fendas:espadona_diamante", 1], ["fendas:espada_curta_ferro", 1], ["fendas:machadinha_ferro", 1], ["fendas:luvas_ferro", 1], ["minecraft:trident", 1], ["fendas:arco_roldanas", 1], ["fendas:besta_manivela", 1], ["fendas:revolver_engrenagens", 1], ["fendas:arpao_vapor", 1], ["fendas:morteiro_mao", 1], ["fendas:flecha_fogo", 16], ["fendas:flecha_gelo", 16], ["fendas:flecha_fumaca", 16], ["minecraft:arrow", 64], ["fendas:bala_chumbo", 64]] as [string, number][]) {
    const resto = inv.addItem(new ItemStack(id, n));
    if (resto) p.dimension.spawnItem(resto, p.location);
  }
  // foices (0.16.2): o item entra no jogo com o modelo; até lá, a falta dele não derruba o resto do kit
  for (const id of ["fendas:foice_ferro", "fendas:foice_diamante", "fendas:colheita_estrelas", "fendas:ultimo_sineiro"]) {
    try {
      if (Object.values(PROPRIAS).some((x) => x.item === id)) continue; // as lendárias já vieram com as próprias
      const resto = inv.addItem(new ItemStack(id, 1));
      if (resto) p.dimension.spawnItem(resto, p.location);
    } catch (e) {
      log("arsenal: foice ainda sem item", id, String(e));
    }
  }
  daVassouras(p);
  for (const it of [new ItemStack("fendas:cajado_aprendiz", 1), ...VARINHAS.map((v) => makeVarinha(v.id)), ...ARTEFATOS.map((a) => makeArtefato(a.id))]) {
    const resto = it && inv.addItem(it);
    if (resto) p.dimension.spawnItem(resto, p.location);
  }
  msg(p, "§eArsenal entregue. §7Botão direito mirando o chão ou o inimigo usa a técnica da arma; no arco e no Órgão, agachar + usar.");
}
export function kitTiro(p: Player) {
  const inv = p.getComponent("minecraft:inventory")!.container;
  const guarda = (it: ItemStack) => {
    const resto = inv.addItem(it);
    if (resto) p.dimension.spawnItem(resto, p.location);
  };
  semRequisito.add(p.id);
  for (const id of [...Object.keys(TIROS).filter(ehFogo), "fendas:arco_roldanas"]) guarda(new ItemStack(id, 1));
  for (const id of Object.keys(FLECHAS).filter((id) => id !== "minecraft:arrow")) guarda(new ItemStack(id, 16));
  CINZAS_ARCO.forEach((id, i) => {
    const it = new ItemStack(["fendas:arco_longo", "fendas:arco_curto", "minecraft:bow"][i % 3], 1);
    engrave(it, id, ABILITIES.get(id)?.name ?? id);
    guarda(it);
  });
  for (const [id, n] of [["minecraft:arrow", 64], ["fendas:bala_chumbo", 64], ["fendas:celula_raio", 32]] as [string, number][]) guarda(new ItemStack(id, n));
  msg(p, "§eArcos, armas de fogo e munição entregues. Agachar + usar solta a Cinza do arco.");
}
const KIT_TIPOS: Record<string, string> = { espada: "sword", machado: "axe", adaga: "dagger", alabarda: "halberd", maca: "mace", lanca: "spear", katana: "katana", espadona: "greatsword", foice: "scythe", curta: "shortsword", machadinha: "hatchet", luvas: "gauntlet", tridente: "trident", fogo: "gun", qualquer: "melee" };
/** as 12 armas das técnicas próprias, com munição, e tudo liberado para este personagem até sair */
export function kitTecnicas(p: Player) {
  const inv = p.getComponent("minecraft:inventory")!.container;
  semRequisito.add(p.id);
  const itens: [string, number][] = [...Object.values(TECNICAS_TIRO).map((t): [string, number] => [t.arma, 1]), ["minecraft:arrow", 64], ["fendas:bala_chumbo", 64], ["fendas:celula_raio", 32]];
  for (const [id, n] of itens) {
    const resto = inv.addItem(new ItemStack(id, n));
    if (resto) p.dimension.spawnItem(resto, p.location);
  }
  msg(p, "§eAs doze armas e a munição. §7Agachar + usar solta a técnica.");
}
/** um tipo de arma por vez: todas juntas não cabem no inventário */
export function kitCinzas(p: Player, tipo = "") {
  const t = tipo.toLowerCase().normalize("NFD").replace(/[^a-z]/g, "");
  if (t === "arco") return kitTiro(p);
  const nomes = Object.keys(KIT_TIPOS).concat("arco").join(", ");
  if (t && !KIT_TIPOS[t]) return msg(p, `§cTipo desconhecido. §7Use: §f${nomes}`);
  const quer = KIT_TIPOS[t] ?? "melee";
  const inv = p.getComponent("minecraft:inventory")!.container;
  const guarda = (it: ItemStack) => {
    const resto = inv.addItem(it);
    if (resto) p.dimension.spawnItem(resto, p.location);
  };
  semRequisito.add(p.id);
  for (const [id, arma] of KIT_CINZAS) {
    if (SKILLS[id].weapon !== quer) continue;
    const it = new ItemStack(arma, 1);
    engrave(it, id, ABILITIES.get(id)?.name ?? id);
    guarda(it);
  }
  if (quer === "gun") for (const [id, n] of [["fendas:bala_chumbo", 64], ["fendas:celula_raio", 32]] as [string, number][]) guarda(new ItemStack(id, n));
  for (const id of ["lamina_vendaval", "investida_perfurante"]) {
    if (SKILLS[id].weapon !== quer) continue;
    learn(p, id);
    const nome = ABILITIES.get(id)?.name ?? id;
    if (!getData(p).equip!.includes(id)) msg(p, `§7${nome}: equipe em §fDiário → Habilidades e Memória§7.`);
  }
  msg(p, t ? "§eCinzas entregues, já gravadas nas armas." : `§eCinzas de qualquer arma entregues. §7Para as outras, §f/fendas:cinzas <tipo>§7: ${nomes}`);
  msg(p, "§7Requisitos de atributo liberados até o servidor reiniciar. §f/fendas:livre§7 liga e desliga.");
}

const techAt = new Map<string, number>();
export function tryTech(p: Player): boolean {
  const hs = handSet(p);
  if (!hs || !getData(p).cls) return false;
  // arma (sem arco/lança/tridente) ou mão vazia com catalisador na secundária: nenhum dos dois dispara itemUse
  const empty = !p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand);
  if (!(hs.set === "arma" && !nativeUse(p, hs.kind)) && !(empty && (hs.set === "cajado" || hs.set === "selo"))) return false;
  if ((techAt.get(p.id) ?? 0) > system.currentTick) return true;
  techAt.set(p.id, system.currentTick + 6);
  system.run(() => (p.isSneaking ? cycleAbility(p) : castSelected(p)));
  return true;
}

const ehTiro = (id: string) => !!TIROS[id] || id === "minecraft:bow" || id === "minecraft:crossbow";
startTrocaTecnica();
export function onItemUse(p: Player, typeId: string) {
  const d = getData(p);
  switch (typeId) {
    case "fendas:emblema":
      if (!d.race) void firstRaceMenu(p);
      else if (!d.cls) void aposPovo(p);
      else {
        sinalDoGesto(p, "em_usa"); // só o modelo na mão; a técnica sai no mesmo tick
        if (p.isSneaking) cycleAbility(p); // só troca se tiver técnica de punho além da racial
        else castSelected(p);
      }
      break;
    case "fendas:diario":
      if (p.isSneaking) alternaCamera(p);
      else void usaDiario(p);
      break;
    case "fendas:grimorio":
      void abreGrimorio(p);
      break;
    case "fendas:pagina_perdida":
      usaPagina(p);
      break;
    case "fendas:pergaminho": {
      const inv = p.getComponent("minecraft:inventory")?.container;
      const it = inv?.getItem(p.selectedSlotIndex);
      const id = habilidadeDoPergaminho(p, it);
      if (!id || !ABILITIES.get(id)) {
        if (it?.typeId === "fendas:pergaminho") msg(p, "§7Você já conhece tudo o que este pergaminho poderia ensinar.");
        break;
      }
      if (learn(p, id)) {
        if (it!.amount > 1) {
          it!.amount--;
          inv!.setItem(p.selectedSlotIndex, it);
        } else inv!.setItem(p.selectedSlotIndex, undefined);
        showTitle(p, "§eHabilidade aprendida", { subtitle: `§f${ABILITIES.get(id)!.name}`, fadeInDuration: 5, stayDuration: 40, fadeOutDuration: 10 });
        sound(p.dimension, "random.levelup", p.location, 0.6, 1.4);
        const miss = missingReq(p, id);
        if (miss.length) msg(p, `§7Para usar: §c${miss.join(", ")}`);
        else msg(p, "§7Gerencie suas habilidades ativas no §fDiário → Habilidades e Memória§7.");
      } else msg(p, "§7Você já conhece essa habilidade.");
      break;
    }
    case "fendas:cajado_aprendiz":
    case "fendas:cajado_erudito":
    case "fendas:cajado_tormenta":
    case "fendas:cajado_ventania":
    case "fendas:cajado_ossos":
    case "fendas:cajado_familiares":
    case "fendas:varinha_aprendiz":
    case "fendas:varinha_lua":
    case "fendas:varinha_bruxa":
    case "fendas:varinha_estrelas":
    case "fendas:selo_sagrado":
    case "fendas:selo_aurora":
    case "fendas:selo_eclipse":
    case "fendas:violino_tempestade":
    case "fendas:tambores_tempestade":
    case "fendas:sinos_carrilhao":
    case "fendas:harpa_fiandeira":
      // v0.10.1: catalisador lança e troca as habilidades da SUA escola (agachado = troca)
      if (!d.cls) void classMenu(p);
      else if (p.isSneaking) cycleAbility(p);
      else castSelected(p);
      break;
    default: {
      // armas (vanilla ou do Fendas): usar = técnica; agachar + usar = troca.
      // Arco, arma de fogo, lança e tridente já usam o clique: a técnica sai com agachar + usar. Troca: combat/troca_tecnica.ts.
      const hs = handSet(p);
      if (hs?.set !== "arma" || !d.cls) break;
      if (nativeUse(p, hs.kind)) {
        if (p.isSneaking) ehTiro(typeId) ? agachaUsa(p, typeId) : castSelected(p);
        else if (ehFogo(typeId)) clicaGatilho(p, typeId);
      } else tryTech(p);
      break;
    }
    case "fendas:cinza_guerra": {
      const it = p.getComponent("minecraft:inventory")?.container?.getItem(p.selectedSlotIndex);
      const id = ashSkill(it);
      if (id && ABILITIES.get(id)) void ashMenu(p, id);
      break;
    }
    case "fendas:pedra_memoria": {
      const dd = getData(p);
      if ((dd.memStones ?? 0) >= MAX_STONES) {
        msg(p, "§7Sua memória já está no limite das Pedras.");
        break;
      }
      const inv = p.getComponent("minecraft:inventory")?.container;
      const it = inv?.getItem(p.selectedSlotIndex);
      if (!it || it.typeId !== "fendas:pedra_memoria") break;
      if (it.amount > 1) {
        it.amount--;
        inv!.setItem(p.selectedSlotIndex, it);
      } else inv!.setItem(p.selectedSlotIndex, undefined);
      dd.memStones = (dd.memStones ?? 0) + 1;
      markDirty(p);
      showTitle(p, "§bMemória ampliada", { subtitle: `§7+1 vaga de habilidade (${dd.memStones}/${MAX_STONES})`, fadeInDuration: 5, stayDuration: 40, fadeOutDuration: 10 });
      break;
    }
    case "fendas:fragmento_fenda": {
      const dim = p.dimension.id;
      if (dim === DIM_ARQ) goHome(p);
      else if (dim === DIM_EXP) msg(p, "§7Dentro das ruínas o Fragmento não funciona. Use o portal azul da entrada.");
      else void goArq(p);
      break;
    }
  }
}

// ---------------- comandos de playtest (0.11): locais, irpara, invocar ----------------
// exportadas pra o teste `fendas:testadmin` (test/sim_admin_cmds.ts) exercitar a MESMA
// lógica sem depender de um jogador op real (customCommandRegistry exige permissão).
export { listarLocais, irParaLocal, invocarInimigo };
testeGanchos.irPara = irParaLocal;
function distXZflat(x1: number, z1: number, x2: number, z2: number): number {
  return Math.hypot(x1 - x2, z1 - z2);
}

async function listarLocais(p: Player, filtroTipo: string): Promise<void> {
  // "forcados"/"todos" mostra também os sítios force:* (sim/irpara de teste); por padrão
  // ficam escondidos — são a causa do /fendas:locais repetindo o mesmo lugar várias vezes.
  const incluirForce = filtroTipo === "forcados" || filtroTipo === "todos";
  const tipoReal = incluirForce ? "" : filtroTipo;
  let sites = structureSites({ includeForce: incluirForce }).filter((s) => s.status !== "skipped" && (!tipoReal || s.type === tipoReal));
  // dedupe por tipo + posição arredondada (vários "force" no mesmo lugar viravam várias linhas)
  const dedup = new Map<string, SiteRecord>();
  for (const s of sites) {
    const x = s.center?.x ?? s.cx;
    const z = s.center?.z ?? s.cz;
    // vilas/dungeons ainda não construídas: um só ponto por região (o povo/tema é decidido na chegada)
    const g = s.status === "done" || tipoReal ? undefined : structureGroup(s.type);
    const k = `${g ?? s.type}:${Math.round(x / 40)}:${Math.round(z / 40)}`;
    const prev = dedup.get(k);
    if (!prev || (s.status === "done" && prev.status !== "done")) dedup.set(k, s);
  }
  sites = [...dedup.values()];
  if (!sites.length) {
    msg(p, filtroTipo ? `§7Nenhum sítio de "${filtroTipo}" explorado ainda.` : "§7Nenhum sítio explorado ainda (ande pelo mundo pra gerar candidatos).");
    return;
  }
  const rows = sites
    .map((s) => {
      const x = s.center?.x ?? s.cx;
      const z = s.center?.z ?? s.cz;
      const dist = Math.round(distXZflat(p.location.x, p.location.z, x, z));
      const coords = s.center ? `${Math.round(s.center.x)},${Math.round(s.center.y)},${Math.round(s.center.z)}` : `~${Math.round(x)},?,${Math.round(z)} (candidato)`;
      const nome = s.status === "done" || tipoReal ? s.type : (structureGroup(s.type) ?? s.type);
      return { line: `§e${nome}§f [${s.status}] @ ${coords} §7(${dist}m)`, dist };
    })
    .sort((a, b) => a.dist - b.dist);
  msg(p, `§6-- ${rows.length} sítio(s)${filtroTipo ? ` de "${filtroTipo}"` : ""} --`);
  for (const r of rows.slice(0, 15)) msg(p, r.line);
  if (rows.length > 15) msg(p, `§7(+${rows.length - 15} não exibidos — filtre por tipo)`);
}

async function reconstruirVila(p: Player): Promise<void> {
  const v = isOverworld(p.dimension)
    ? allVillages()
        .map((q) => ({ q, d: Math.hypot(q.center.x - p.location.x, q.center.z - p.location.z) }))
        .sort((a, b) => a.d - b.d)[0]
    : undefined;
  if (!v || v.d > 60) return msg(p, "§cEntre na vila que você quer reconstruir (até 60 blocos do centro).");
  msg(p, "§7Reconstruindo a vila... §8(até 1 min)");
  p.teleport({ x: v.q.center.x, y: v.q.center.y + 45, z: v.q.center.z }); // fora do caminho da obra
  p.addEffect("slow_falling", 1200, { amplifier: 0, showParticles: false });
  try {
    const ok = await rebuildVillage(v.q.id);
    if (p.isValid) msg(p, ok ? "§aVila reconstruída!" : "§cNão consegui reconstruir esta vila.");
  } catch (e) {
    log("reconstruir falhou", v.q.id, String(e));
    if (p.isValid) msg(p, "§cA reconstrução falhou. Tente de novo.");
  }
}

const procurando = new Set<string>();
/** por que a busca falhou, em palavras de jogador */
function explicaBusca(tipo: string, b: Busca): string {
  const onde = `${b.regioes} região(ões), até ~${b.alcance} blocos`;
  if (b.motivo === "sem_bioma") return `§cEste mundo não tem o bioma de "${tipo}" por aqui §7(${onde}). Ande para longe e tente de novo.`;
  if (b.motivo === "sem_terreno") return `§cHá o bioma, mas nenhum terreno serviu para "${tipo}" §7(${onde}; água, relevo ou construção).`;
  if (b.motivo === "carga") return `§eParte do terreno não carregou e "${tipo}" não saiu. §7Rode de novo daqui a pouco: nada foi descartado.`;
  if (b.motivo === "ocupado") return "§eOutra obra está em andamento. §7Tente de novo em um minuto.";
  return `§eAinda não achei "${tipo}" no tempo desta busca §7(${b.regioes} região(ões) vistas). Rode de novo: ela continua de onde parou.`;
}

async function irParaLocal(p: Player, tipo: string, forcar = false, prazo: Prazo = prazoDe(LIMITE_BUSCA)): Promise<void> {
  const known = registeredTypeIds();
  if (!known.includes(tipo)) {
    msg(p, `§ctipo desconhecido "${tipo}". Válidos: §7${known.join(", ")}`);
    return;
  }
  if (forcar && !podeForcar(tipo)) {
    msg(p, `§c"${tipo}" não pode ser erguido fora do bioma (só as casas de bruxa, o coven e o anfiteatro).`);
    return;
  }
  if (procurando.has(p.id)) {
    msg(p, "§eJá estou procurando para você. Espere o resultado.");
    return;
  }
  procurando.add(p.id);
  const ow = world.getDimension("overworld");
  const from = isOverworld(p.dimension) ? p.location : world.getDefaultSpawnLocation();
  msg(p, forcar ? `§7Erguendo "${tipo}" no melhor terreno perto de você, mesmo fora do bioma... §8(até 1 min e meio)` : `§7Procurando "${tipo}"... §8(se ainda não existir, construo agora: até 1 min e meio)`);
  const t0 = system.currentTick;
  let regiao = 1;
  const aviso = system.runInterval(() => {
    if (p.isValid) msg(p, `§8... ainda procurando "${tipo}" (${Math.round((system.currentTick - t0) / 20)} s, região ${regiao})`);
  }, 300);
  let center: Vector3 | undefined;
  let busca: Busca | undefined;
  try {
    if (forcar) center = await constroiParaTeste(tipo, from, prazo);
    else center = (busca = await procuraSitio(tipo, from, prazo, (n) => (regiao = n))).center;
  } catch (e) {
    log("irpara falhou", tipo, String(e));
  } finally {
    system.clearRun(aviso);
    procurando.delete(p.id);
  }
  if (!p.isValid) return;
  if (!center) {
    msg(p, busca ? explicaBusca(tipo, busca) : `§cnão consegui erguer "${tipo}" aqui perto. Tente num lugar mais plano e seco.`);
    if (busca && podeForcar(tipo) && (busca.motivo === "sem_bioma" || busca.motivo === "sem_terreno"))
      msg(p, `§7Para ver mesmo assim (só teste): §f/fendas:irpara ${tipo} forcar§7, ou em /fendas:teste > Construir fora do bioma.`);
    return;
  }
  // nunca teleporta pro MEIO da estrutura: acha o topo sólido de verdade (ignora água/
  // árvore) com 2 blocos de ar acima, perto do y registrado — bug do QA (nivelamento
  // antigo virava pilar e o centro salvo ficava enterrado dentro dele).
  const safeY = findSafeStandY(ow, Math.round(center.x), Math.round(center.z), Math.round(center.y));
  // estrutura grande tem chegada própria (o topo do centro seria um telhado)
  const dest = chegadaDe(tipo, center) ?? { x: center.x, y: (safeY ?? Math.round(center.y)) + 0.1, z: center.z };
  try {
    p.teleport(dest, { dimension: ow });
    msg(p, `§aTeleportado para ${tipo} @ ${Math.round(dest.x)},${Math.round(dest.y)},${Math.round(dest.z)}`);
  } catch (e) {
    msg(p, `§cfalha ao teleportar: ${String(e)}`);
  }
}

function invocarInimigo(p: Player, inimigo: string): void {
  if (inimigo === "mago_andarilho") {
    invocaAndarilho(p);
    msg(p, "§aNa estrada: o Andarilho");
    return;
  }
  if (NOMADE_TIPOS.includes(inimigo)) {
    msg(p, invocaNomade(p, inimigo) ? `§aNa estrada: ${inimigo}` : "§cSó no mundo normal. Para o reencontro, termine antes a história de um nômade.");
    return;
  }
  if (!ENEMY_KINDS.includes(inimigo)) {
    msg(p, `§cinimigo desconhecido "${inimigo}". Válidos: §7${[...NOMADE_TIPOS, ...ENEMY_KINDS].join(", ")}`);
    return;
  }
  try {
    const dir = p.getViewDirection();
    const loc = { x: p.location.x + dir.x * 3, y: p.location.y, z: p.location.z + dir.z * 3 };
    spawnTestEnemy(inimigo, p.dimension, loc);
    msg(p, `§aInvocado: ${inimigo}`);
  } catch (e) {
    msg(p, `§cfalha ao invocar: ${String(e)}`);
  }
}

// ---------------- mundo ----------------
let started = false;
function start() {
  if (started) return;
  started = true;
  startCombat();
  startGuarda();
  startProjectiles();
  startDistancia();
  startVfx();
  startVitrine();
  startSoulbound();
  startOficios();
  startCameraSystem();
  startCameraAcao();
  startCameraArma();
  startLockOn();
  startLights();
  startArmaduras();
  startTrajes();
  startSustento();
  startPocoes();
  startCaldeirao();
  bruxaGancho.tem = vantagemDeBruxa;
  startPreparos();
  startEncantador();
  startNecromancia((p, n) => {
    const r = getRT(p);
    r.mp = Math.min(maxMp(getData(p)), r.mp + n);
  });
  startFamiliares();
  startSantuarioNpcs();
  startAto1();
  startWeaponFx();
  startReactions();
  startAbilities();
  startMobs();
  startXp();
  startFaixas();
  startRealm();
  startLairs();
  startBoss();
  startExpeditions();
  startVassouras();
  startQuests();
  startChains();
  startFeitosTiro();
  startNomades();
  startAndarilho();
  startMagos();
  startFavores();
  startLugaresPoder();
  startGuardioes();
  startPlacement();
  startBossNames();
  startVillages();
  startAcademia();
  startAbadia();
  startEnsinoAbadia();
  startCasasBruxa();
  startCoven();
  startAnfiteatro();
  startObraDePoder();
  startLaboratorio();
  startIrmas();
  startExperimento();
  startReitor();
  startAtor();
  startBruxas();
  startLugaresDeEnsino();
  startAlquimia();
  startEnsino();
  startConcede();
  startMissoes(); // depois do ensino: soma-se ao gancho das magias sem ritual
    startCovenLicoes();
  startEnemyAi();
  startEnemySpawning();
  startAmbient();
  startStructureSystems();
  ferreiro.aparencia = (p) => criador(p, false);
  arena.trancada = (p) => isOverworld(p.dimension) && [...nevoaTeste.arenas.values()].some((a) => a.fechada && (a.dentro.has(p.id) || contem(a.forma, p.location)));
  pvpGanchos.criando = (p) => criadorTeste.sessoes.has(p.id) || !getData(p).race;
  pvpGanchos.arena = (p) => isOverworld(p.dimension) && [...nevoaTeste.arenas.values()].some((a) => a.fechada && (a.dentro.has(p.id) || contem(a.forma, p.location)));
  pvpGanchos.mesmaExpedicao = mesmaExpedicao;
  arenaTempo.cruza = (dim, a, b) => isOverworld(dim) && [...nevoaTeste.arenas.values()].some((x) => x.fechada && contem(x.forma, a) !== contem(x.forma, b));
  startPistasMundo();
  startGuardadas();
  startSonhos();
  startVotacao();
  startHistoria1(allVillages);

  world.afterEvents.playerSpawn.subscribe((ev) => {
    if (ev.initialSpawn) onJoin(ev.player);
    else {
      getRT(ev.player).vigorApplied = -1;
      applyVigor(ev.player, true);
      aplicaCorpo(ev.player);
    }
  });
  world.beforeEvents.playerLeave.subscribe((ev) => {
    const p = ev.player;
    const d = getData(p);
    d.lastSeen = Date.now();
    const id = p.id;
    saveData(p); // não grava por cima de personagem ilegível
    system.run(() => {
      forget(id);
      dropRT(id);
    });
  });

  // espadas/machados/maças não disparam itemUse no Bedrock: a técnica sai ao usar (clique direito) mirando um bloco ou criatura
  const NO_TECH_BLOCK = /log|wood|stem|hyphae|copper|chest|door|gate|button|lever|barrel|crafting|furnace|smoker|bed|anvil|table|bell|shulker|hopper|dispenser|dropper|loom|grindstone|stonecutter|lectern|brewing|composter|cauldron|beacon|noteblock|repeater|comparator|jukebox|sign|campfire|anchor|lodestone|crafter|vault|spawner|frame|pot|shelf|bookshelf|bilhete|marca/;
  world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
    if (!ev.isFirstEvent) return;
    if (NO_TECH_BLOCK.test(ev.block.typeId)) return;
    tryTech(ev.player);
  });
  world.beforeEvents.playerInteractWithEntity.subscribe((ev) => {
    if (ev.target.typeId.startsWith("fendas:npc") || ev.target.typeId.startsWith("fendas:fam_") || ev.target.typeId === "minecraft:villager_v2" || ev.target.typeId === "minecraft:wandering_trader" || ev.target.typeId === "fendas:mago_andarilho") return;
    if (tryTech(ev.player)) ev.cancel = true;
  });

  world.afterEvents.itemUse.subscribe((ev) => {
    const id = ev.itemStack?.typeId;
    if (id) onItemUse(ev.source, id);
  });

  world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
    if (!ev.isFirstEvent) return;
    const b = ev.block;
    const dim = b.dimension.id;
    const p = ev.player;
    if (dim === DIM_ARQ) {
      const at = (q: { x: number; y: number; z: number }) => b.x === q.x && b.y === q.y && b.z === q.z;
      let action: (() => void) | undefined;
      if (at(BOARD_POS)) action = () => void questList(p, true);
      else if (at(ALTAR_POS)) action = () => void altarMenu(p);
      else if (at(SHOP_POS)) action = () => void shopMenu(p);
      else if (isBellAt(dim, b.x, b.y, b.z)) action = () => void summonZefira(p);
      if (action) {
        ev.cancel = true;
        system.run(action);
        return;
      }
    }
  });

  // Arco do Céu Partido: flechas empurram
  world.afterEvents.projectileHitEntity.subscribe((ev) => {
    const src = ev.source;
    if (src?.typeId !== "minecraft:player") return;
    const target = ev.getEntityHit()?.entity;
    if (!alive(target) || (target.typeId === "minecraft:player" && !podeFerir(src, target))) return;
    try {
      const bow = (src as Player).getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand);
      if (!marcasDe(bow).includes("fendas:arco")) return;
      const dir = norm(sub(target.location, src.location));
      target.applyKnockback({ x: dir.x * 1.4, z: dir.z * 1.4 }, 0.3);
    } catch {}
  });

  system.afterEvents.scriptEventReceive.subscribe((ev) => {
    if (ev.id === "fendas:teste") void runSelfTest(ev.message.trim());
    if (ev.id === "fendas:salvar") flushDirty();
  });

  system.runInterval(() => flushDirty(), 200);

  for (const p of world.getAllPlayers()) onJoin(p);
  log("Fendas v0.5 carregado.");
}

world.afterEvents.worldLoad.subscribe(() => start());

export { saveData };
