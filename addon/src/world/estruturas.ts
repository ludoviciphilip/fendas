// Construções desenhadas em art/vilas/*.py (addon/scripts/vila_kit.py) e exportadas como .mcstructure.
import { Dimension, StructureRotation, Vector3, world } from "@minecraft/server";

/** facing das vilas: lado para onde a porta aponta (0 norte/-z, 1 oeste/-x, 2 sul/+z, 3 leste/+x) */
const ROT = [StructureRotation.None, StructureRotation.Rotate270, StructureRotation.Rotate180, StructureRotation.Rotate90];

/** coloca BP/structures/fendas/<name>.mcstructure com o canto MÍNIMO em `origin`; y = 0 do arquivo substitui o chão */
export function placeBuilding(dim: Dimension, name: string, origin: Vector3, facing: 0 | 1 | 2 | 3) {
  world.structureManager.place("fendas:" + name, dim, origin, { rotation: ROT[facing], includeEntities: false });
}
