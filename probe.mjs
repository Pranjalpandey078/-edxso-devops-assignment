import { chromium } from 'playwright-core';
import { pathToFileURL } from 'node:url';

const base = process.env.STUDIO_URL || 'http://edge:8081';
const api = process.env.API_URL || 'http://api:8080';
const token = process.env.PROBE;

export async function run(setup) {
  let browser;
  let result = 'fail';
  try {
    browser = await chromium.launch({executablePath:process.env.BROWSER, timeout:10000});
    const page = await browser.newPage({serviceWorkers:'block'});
    page.setDefaultTimeout(9000);
    await page.route('**/*', r => new URL(r.request().url()).origin === base ? r.continue() : r.abort());
    if (setup) await setup(page);
    await page.goto(base+'/');
    await page.getByText('Continue to demo studio').click();
    await page.getByLabel('Demo user token').fill(token);
    const [response] = await Promise.all([
      page.waitForResponse(r => r.request().method()==='POST' && r.url()===base+'/api/generate'),
      page.getByText('Generate video',{exact:true}).click()
    ]);
    if (response.status()!==202) throw Error('Rejected');
    const {id} = await response.json();
    if (!/^[a-f0-9]{32}$/.test(id)) throw Error('Missing job ID');
    const visible = page.locator('#result').filter({hasText:id});
    await visible.waitFor();
    if (!/· (queued|running|done) ·/.test(await visible.innerText())) throw Error('Bad status');
    result = 'pass';
  } catch (error) {
    console.log('Browser check',error.name);
  } finally {
    if (browser) await browser.close();
  }
  const report = await fetch(api+'/internal/probe',{
    method:'POST', headers:{Authorization:'Bearer '+token},body:result,
    signal:AbortSignal.timeout(4000),redirect:'error'
  });
  if (!report.ok) throw Error('Report rejected');
  console.log('Browser journey',result,report.status);
  return result==='pass';
}

if (import.meta.url === pathToFileURL(process.argv[1]).href) {
  while (true) {
    const start = Date.now();
    try { await run(); }
    catch { console.error('Probe reporting unavailable'); }
    await new Promise(resolve=>setTimeout(resolve,Math.max(1000,60000-(Date.now()-start))));
  }
}
