import {run} from '../probe.mjs';
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';

const base = process.env.STUDIO_URL;
async function monitor() {
  const res = await fetch(base+'/ops',{headers:{Authorization:'Bearer '+process.env.OPS}});
  const m = await res.json();
  console.log('Probe',m.probe,'alerts',m.alerts);
  return m;
}

// Only the isolated browser sees this change. The endpoint declaration stays intact.
const js = readFileSync('web/client.js','utf8').replace('fetch(endpoint,',"fetch('/missing',");
const broken = page => page.route('**/client.js',r=>r.fulfill({contentType:'application/javascript',body:js}));
assert.equal(await run(broken),false);
assert.ok((await monitor()).alerts.includes('Browser generation failed'));
assert.equal(await run(),true);
assert.equal((await monitor()).probe,'pass');
