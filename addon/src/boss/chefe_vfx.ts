/**
 * Desenhos em malha dos chefes (efeitos cl_, ex_, dv_ e zf_ de scripts/gen_vfx.py): teto por luta, aviso no chão do
 * tamanho real da área e tudo saindo junto quando a luta acaba. Só desenho: nada aqui fere, empurra nem muda tempo.
 */
import { Dimension, Entity, Vector3, system } from "@minecraft/server";
import { now } from "../core/util";
import { Vfx, apaga, vfx } from "../core/vfx";
import { VFX_DURA } from "../core/vfx_dados";
import { estica, leva } from "../magia/vfx_segue";

export interface Arte {
  dir?: Vector3;
  tam?: number;
  rola?: number;
  /** sai antes da duração do efeito */
  ticks?: number;
  /** o que diz onde cai: pode usar o teto inteiro; o enfeite para antes */
  aviso?: boolean;
}

const FRENTE: Vector3 = { x: 0, y: 0, z: 1 };

export class Desenhos {
  private no = new Map<Entity, number>();
  pico = 0;
  /** quantos pedidos ficaram de fora do teto */
  negados = { aviso: 0, enfeite: 0 };
  /** o que já foi desenhado, para o teste */
  readonly postos: string[] = [];
  constructor(
    readonly teto: number,
    /** vagas que só o aviso usa */
    readonly reserva = 12,
  ) {}
  vivos(): number {
    const t = now();
    for (const [e, fim] of this.no) if (t >= fim || !e.isValid) this.no.delete(e);
    return this.no.size;
  }
  tem(e: Entity | undefined): boolean {
    return !!e && this.no.has(e) && e.isValid;
  }
  poe(dim: Dimension, qual: Vfx, pos: Vector3, o: Arte = {}): Entity | undefined {
    if (this.vivos() >= (o.aviso ? this.teto : this.teto - this.reserva)) return void this.negados[o.aviso ? "aviso" : "enfeite"]++;
    const e = vfx(dim, qual, pos, o.dir ?? FRENTE, { tam: o.tam, rola: o.rola });
    if (!e) return undefined;
    const dura = Math.max(1, Math.round(o.ticks ?? VFX_DURA[qual]));
    this.no.set(e, now() + Math.min(dura, VFX_DURA[qual] + 2));
    this.pico = Math.max(this.pico, this.no.size);
    if (dura < VFX_DURA[qual]) system.runTimeout(() => this.apaga(e), dura);
    if (this.postos.length < 6000) this.postos.push(qual);
    return e;
  }
  apaga(e: Entity | undefined) {
    if (!e) return;
    this.no.delete(e);
    apaga(e);
  }
  /** morte, reinício ou fim da luta: nada fica */
  limpa() {
    for (const e of [...this.no.keys()]) this.apaga(e);
  }

  // ------------------------------------------------------------------ avisos no chão
  private chao = (p: Vector3): Vector3 => ({ x: p.x, y: p.y + 0.06, z: p.z });
  /** aro com o raio da área (`pre`_aviso até 6 blocos, `pre`_aviso_g acima disso) */
  aro(dim: Dimension, pre: string, pos: Vector3, raio: number, ticks: number): Entity | undefined {
    const grande = raio > 6;
    return this.poe(dim, `${pre}_aviso${grande ? "_g" : ""}` as Vfx, this.chao(pos), { tam: grande ? raio / 4 : raio, ticks, aviso: true });
  }
  /** faixa de `de` até `ate` blocos à frente de `o` na direção `d`, com a meia largura da área */
  faixa(dim: Dimension, pre: string, o: Vector3, d: Vector3, de: number, ate: number, meia: number, ticks: number): Entity | undefined {
    const e = this.poe(dim, `${pre}_linha` as Vfx, this.chao(o), { dir: d, tam: meia, ticks, aviso: true });
    this.moveFaixa(e, o, d, de, ate, meia);
    return e;
  }
  moveFaixa(e: Entity | undefined, o: Vector3, d: Vector3, de: number, ate: number, meia: number) {
    if (!this.tem(e)) return;
    leva(e, this.chao({ x: o.x + d.x * de, y: o.y, z: o.z + d.z * de }), d);
    try {
      e!.setProperty("fendas:longe", Math.max(0, Math.min(64, (ate - de) / meia)));
    } catch {}
  }

  // ------------------------------------------------------------------ o que anda
  /** acompanha `onde` a cada tick enquanto o desenho existir; `onde` sem resposta apaga */
  segue(e: Entity | undefined, onde: () => { pos: Vector3; dir?: Vector3 } | undefined, cada = 1) {
    if (!e) return e;
    const id = system.runInterval(() => {
      let q: { pos: Vector3; dir?: Vector3 } | undefined;
      try {
        q = this.tem(e) ? onde() : undefined;
      } catch {}
      if (q) return leva(e, q.pos, q.dir);
      system.clearRun(id);
      this.apaga(e);
    }, cada);
    return e;
  }
  /** corpo que voa de `de` até `ate` em `ticks` e some ao chegar */
  voa(dim: Dimension, qual: Vfx, de: Vector3, ate: Vector3, ticks: number, tam = 1) {
    const d = { x: ate.x - de.x, y: ate.y - de.y, z: ate.z - de.z };
    const e = this.poe(dim, qual, de, { dir: d, tam, ticks: ticks + 1 });
    estica(e, de, ate, false);
    let k = 0;
    this.segue(e, () => {
      const f = Math.min(1, ++k / ticks);
      return { pos: { x: de.x + d.x * f, y: de.y + d.y * f, z: de.z + d.z * f } };
    });
    return e;
  }
  /** fio, raio ou vinha (malhas `longo` de 1 bloco) esticado entre dois pontos */
  fio(dim: Dimension, qual: Vfx, de: Vector3, ate: Vector3, ticks: number, tam = 1, aviso = false) {
    const e = this.poe(dim, qual, de, { tam, ticks, aviso });
    this.estica(e, de, ate, tam);
    return e;
  }
  estica(e: Entity | undefined, de: Vector3, ate: Vector3, tam = 1) {
    if (!this.tem(e)) return;
    estica(e, de, ate, false);
    try {
      e!.setProperty("fendas:longe", Math.min(64, Math.hypot(ate.x - de.x, ate.y - de.y, ate.z - de.z) / tam));
    } catch {}
  }
}
