// Run the actual generated browser API against local artifacts without a web server.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const site = process.argv[2];
const root = new URL('https://example.test/Resilio/');
const methods = vm.runInNewContext(fs.readFileSync(path.join(site, 'js/api.js'), 'utf8') + '\nResilioAPI;', {
  URL,
  document: { currentScript: { src: new URL('js/api.js', root).href } },
  fetch: async (url) => {
    assert.equal(url.origin, root.origin);
    assert.ok(url.pathname.startsWith(root.pathname + 'data/'), url.href);
    const file = path.join(site, url.pathname.slice(root.pathname.length));
    return { ok: true, json: () => JSON.parse(fs.readFileSync(file, 'utf8')) };
  },
});

async function main() {
  const calls = JSON.parse(fs.readFileSync(0, 'utf8'));
  await assert.rejects(methods.forecast('unused', 'unused', 15), /between 1 and 14/);
  await assert.rejects(methods.history('unknown', 'unknown'), /Unknown SKU/);
  await assert.rejects(methods.simulate({}), /Required fields missing/);
  await assert.rejects(methods.simulate({ sku_id: '', warehouse_id: '', opening_stock: null, order_units: 1 }), /nonnegative/);
  const results = [];
  for (const [method, args] of calls) results.push(await methods[method](...args));
  process.stdout.write(JSON.stringify(results));
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
