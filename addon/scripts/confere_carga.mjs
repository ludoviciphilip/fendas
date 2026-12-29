// Carrega o pacote montado com um Minecraft de mentira e falha se ele estourar ao iniciar (ciclo de importação, nome que falta).
// O tsc e o esbuild não veem isso, e no servidor o mod simplesmente não liga. Uso: node confere_carga.mjs <main.js>
import fs from 'node:fs';
import vm from 'node:vm';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const raiz = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const esbuild = createRequire(path.join(raiz, 'package.json'))('esbuild');
const arq = path.resolve(process.argv[2]);

function falso(nome) {
  const alvo = function () {};
  return new Proxy(alvo, {
    get: (t, k) => {
      if (k === Symbol.toPrimitive) return () => nome;
      if (k === Symbol.iterator) return function* () {};
      if (k === 'then') return undefined;
      if (k === 'prototype') return t.prototype;
      if (typeof k === 'symbol') return undefined;
      if (k === 'toString' || k === 'valueOf') return () => nome;
      return falso(`${nome}.${k}`);
    },
    apply: () => falso(`${nome}()`),
    construct: () => falso(`new ${nome}`),
  });
}
const mc = new Proxy({}, { get: (_, k) => (k === '__esModule' ? true : falso(String(k))), has: () => true });
const r = await esbuild.build({ entryPoints: [arq], bundle: true, format: 'cjs', target: 'es2022', write: false, logLevel: 'error', external: ['@minecraft/*'] });
const ctx = vm.createContext({ require: () => mc, module: { exports: {} }, exports: {}, console: { log() {}, warn() {}, error() {}, info() {} } });
try {
  vm.runInContext(r.outputFiles[0].text, ctx, { timeout: 60000, filename: 'main.js' });
  console.log('carga ok:', path.basename(path.dirname(path.dirname(arq))));
} catch (e) {
  console.error('CARGA QUEBRADA: o mod não ligaria no jogo\n' + String(e?.stack ?? e).split('\n').slice(0, 14).join('\n'));
  process.exit(1);
}
