/** Para quem prepara e para quem bebe (magia/preparos_efeitos.ts): o conjunto Bruxa do Pântano completo ajuda nos preparos de bruxa. */
import { Player } from "@minecraft/server";
import { conjuntoDe } from "../realm/armaduras";

export const vantagemDeBruxa = (p: Player): boolean => conjuntoDe(p) === "bruxa_pantano";
