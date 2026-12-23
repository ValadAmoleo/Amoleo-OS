// Checks the built site against the real stock menu:
//   node tests/test_patcher.mjs <stock GBCOS.BIN> [stock X5 GBAOS.GBA]
import assert from 'node:assert/strict';
import { readFileSync, writeFileSync } from 'node:fs';
import { patchMenu, sha256, zip, crc32 } from '../patcher/patch.js';

const site = new URL('../work/patcher-site/', import.meta.url);
const manifest = JSON.parse(readFileSync(new URL('manifest.json', site)));
const [stockPath, x5Path] = process.argv.slice(2);
const { x7, x5 } = manifest.carts;

const stock = new Uint8Array(readFileSync(stockPath));
const patched = await patchMenu(x7, stock);
assert.equal(await sha256(patched), x7.sha256);
await assert.rejects(patchMenu(x7, patched), /already patched/);
const wrong = new Uint8Array(stock); wrong[0] ^= 1;
await assert.rejects(patchMenu(x7, wrong), /not the supported/);
await assert.rejects(patchMenu(x5, stock), /not the supported/);

// no run may hold a byte the stock menu already had there
for (const [offset, data] of x7.runs)
  Buffer.from(data, 'base64').forEach((b, i) => assert.notEqual(b, stock[offset + i]));

assert.equal(crc32(new TextEncoder().encode('123456789')), 0xcbf43926);
const archive = zip([{ path: x7.path, data: patched }]);
writeFileSync(new URL('patcher-test.zip', site), archive);

if (x5Path) await patchMenu(x5, new Uint8Array(readFileSync(x5Path)));
else console.log('X5 stock menu not given: its patch was not applied');
console.log('patcher checks passed');
