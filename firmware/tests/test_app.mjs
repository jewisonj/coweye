import { chromium } from '/opt/node-tools/node_modules/playwright/index.mjs';
import { pathToFileURL } from 'url';
const page_url = pathToFileURL(process.argv[2]).href;
const browser = await chromium.launch({ executablePath: '/usr/bin/google-chrome', args: ['--no-sandbox'] });
const ctx = await browser.newContext({ viewport: { width: 412, height: 915 }, hasTouch: true, deviceScaleFactor: 2 });
const page = await ctx.newPage();
const errors = []; page.on('pageerror', e => errors.push(String(e))); page.on('console', m => { if (m.type()==='error') errors.push(m.text()); });
// Fake remote: records writes, serves settings, pushes status notifications.
await page.addInitScript(() => {
  const sim = window.sim = { control: [], settings: [], action: [], travel: 1, travelPermille: -32768, maxSpeed: 0, stopLatched: false, settingsBytes: [70, 0x84, 0x03, 30, 80, 1, 0xFA, 0x00] };
  const mkChar = (name) => {
    const t = new EventTarget();
    t.readValue = async () => new DataView(new Uint8Array(sim.settingsBytes).buffer);
    t.writeValueWithResponse = async (d) => { const arr = Array.from(new Uint8Array(d.buffer || d)); sim[name].push(arr); if (name==='action') { if (arr[0]===1) sim.travel |= 4|2; if (arr[0]===2) sim.travel |= 8|2; if (arr[0]===3) sim.travel &= ~12; if ((sim.travel & 12) === 12) { sim.travel |= 64; sim.travelPermille = 250; } else { sim.travel &= ~64; sim.travelPermille = -32768; } } if (name==='settings') sim.settingsBytes = Array.from(new Uint8Array(d.buffer)); };
    t.writeValueWithoutResponse = async (d) => {
      const b = Array.from(new Uint8Array(d.buffer)); sim[name].push(b);
      if (b[2] & 1) sim.stopLatched = true; if ((b[2] & 2) && b[0]===0 && b[1]===0) sim.stopLatched = false;
    };
    t.startNotifications = async () => {
      setInterval(() => {
        const d = new DataView(new ArrayBuffer(sim.maxSpeed ? 20 : 19)); d.setUint8(0,3); if (sim.maxSpeed) d.setUint8(19, sim.maxSpeed); d.setUint8(14, sim.travel); d.setInt16(15, sim.travelPermille, true); d.setInt16(17, 123, true);
        d.setUint8(1, 1 | (sim.stopLatched ? 2 : 0)); d.setUint8(2, sim.stopLatched ? 3 : 1);
        d.setInt16(4, 0, true); d.setInt16(6, 42, true); d.setUint16(8, 20500, true); d.setInt8(10, -55); d.setInt8(11, -58);
        t.value = d; t.dispatchEvent(new Event('characteristicvaluechanged'));
      }, 200);
    };
    return t;
  };
  const chars = {}; 
  const device = new EventTarget();
  device.gatt = { connected: false, connect: async () => { device.gatt.connected = true; return device.gatt; },
    disconnect: () => { device.gatt.connected = false; },
    getPrimaryService: async () => ({ getCharacteristic: async (u) => chars[u] || (chars[u] = mkChar(u.slice(7,8)==='1'?'control':u.slice(7,8)==='2'?'settings':u.slice(7,8)==='4'?'action':'status')) }) };
  Object.defineProperty(navigator, 'bluetooth', { value: { requestDevice: async () => device } });
});
await page.goto(page_url);
const check = (c, msg) => { if (!c) { console.log('FAIL', msg); process.exitCode = 1; } else console.log('ok  ', msg); };
await page.screenshot({ path: process.argv[3] + '/app_disconnected.png' });
await page.click('#connect'); await page.waitForTimeout(600);
check(await page.textContent('#vMax') === '70%', 'Max Speed read from remote (70%)');
check(await page.textContent('#vRamp') === '0.90 s', 'Soft Stop read from remote (0.90 s)');
check(await page.isChecked('#dirSlow'), 'direction-change option read from remote');
check((await page.textContent('#sHead')) === 'ready', 'status shows flag ready');
// drag slider right
const box = await page.locator('#track').boundingBox();
const cx = box.x + box.width/2, cy = box.y + box.height/2;
await page.mouse.move(cx, cy); await page.mouse.down(); await page.mouse.move(box.x + box.width - 5, cy, { steps: 5 }); await page.waitForTimeout(300);
let last = await page.evaluate(() => sim.control.at(-1));
check(last[0] === 0xE8 && last[1] === 0x03 && last[2] === 0, 'full right sends +1000: ' + last);
await page.screenshot({ path: process.argv[3] + '/app_driving.png' });
await page.mouse.move(cx - box.width*0.25, cy, { steps: 5 }); await page.waitForTimeout(200);
last = await page.evaluate(() => sim.control.at(-1)); const v = new Int16Array(new Uint8Array(last.slice(0,2)).buffer)[0];
check(v < -400 && v > -650, 'half left sends about -500: ' + v);
await page.mouse.move(cx + 6, cy); await page.waitForTimeout(150);
last = await page.evaluate(() => sim.control.at(-1)); check(last[0]===0 && last[1]===0, 'dead zone near centre sends 0');
await page.mouse.move(box.x + 5, cy); await page.waitForTimeout(150); await page.mouse.up(); await page.waitForTimeout(200);
last = await page.evaluate(() => sim.control.at(-1)); check(last[0]===0 && last[1]===0, 'release springs back to 0');
const n1 = await page.evaluate(() => sim.control.length); await page.waitForTimeout(1000); const n2 = await page.evaluate(() => sim.control.length);
check(n2 - n1 >= 15 && n2 - n1 <= 22, 'about 20 packets a second: ' + (n2 - n1));
// stop / resume
await page.click('#stop'); await page.waitForTimeout(500);
check(await page.evaluate(() => sim.stopLatched), 'STOP sets the stop flag');
check((await page.textContent('#stop')) === 'RESUME', 'button turns into RESUME');
await page.screenshot({ path: process.argv[3] + '/app_stopped.png' });
await page.click('#stop'); await page.waitForTimeout(500);
check(!(await page.evaluate(() => sim.stopLatched)), 'RESUME clears it');
// settings write
await page.locator('#max').fill('40'); await page.waitForTimeout(500);
const sw = await page.evaluate(() => sim.settings.at(-1));
check(sw && sw[0] === 40 && sw[1] === 0x84 && sw[2] === 0x03 && sw[3] === 30 && sw[4] === 80 && sw[5] === 1 && sw[6] === 250, 'settings write bytes: ' + sw);
// slow speed options
await page.click('details:not(#limits) summary'); await page.waitForTimeout(200);
check(!(await page.isChecked('#slowRatio')) && await page.isVisible('#slow') && !(await page.isVisible('#ratio')), 'fixed slow speed shown when the remote says so');
check((await page.textContent('#vSlow')) === '30%', 'slow speed label 30%');
await page.check('#slowRatio'); await page.waitForTimeout(500);
let sw2 = await page.evaluate(() => sim.settings.at(-1));
check(sw2[5] === 5 && sw2[4] === 80, 'ticking "follows Max Speed" writes the flag: ' + sw2);
check((await page.textContent('#vRatio')) === '80% (slow = 32%)', 'ratio label shows the resulting slow speed: ' + await page.textContent('#vRatio'));
// Speed buttons on the wrist pack change Max Speed: the app follows
await page.waitForTimeout(1500);
await page.evaluate(() => { sim.maxSpeed = 60; }); await page.waitForTimeout(500);
check((await page.textContent('#vMax')) === '60%' && (await page.inputValue('#max')) === '60', 'app follows Max Speed changed on the remote');
check((await page.textContent('#vRatio')) === '80% (slow = 48%)', 'slow follows');
await page.locator('#max').fill('30'); await page.waitForTimeout(600);
check((await page.evaluate(() => sim.settings.at(-1)))[0] === 30 && (await page.textContent('#vMax')) === '30%', 'changing it on the phone still wins while the remote catches up');
await page.evaluate(() => { sim.maxSpeed = 30; });
await page.click('details:not(#limits) summary');
// travel limits
await page.click('#limits summary'); await page.waitForTimeout(300);
check((await page.textContent('#limText')).startsWith('Encoder OK (12.3 turns)'), 'limits panel shows encoder and position');
await page.click('#setA'); await page.waitForTimeout(500);
check((await page.evaluate(() => sim.action.at(-1)))[0] === 1, 'Set LEFT sends action 1');
check((await page.textContent('#limText')).startsWith('Left end set'), 'panel says left end set');
await page.click('#setB'); await page.waitForTimeout(500);
check((await page.evaluate(() => sim.action.at(-1)))[0] === 2, 'Set RIGHT sends action 2');
check((await page.textContent('#limText')).startsWith('Limits are on'), 'panel says limits on');
check(await page.evaluate(() => document.getElementById('posbar').classList.contains('on') && document.getElementById('posdot').style.left === '25%'), 'position bar shows 25%');
await page.screenshot({ path: process.argv[3] + '/app_limits.png' });
await page.evaluate(() => { sim.travel |= 16; }); await page.waitForTimeout(400);
check((await page.textContent('#banner')).includes('right end'), 'banner shows at right end');
await page.evaluate(() => { sim.travel &= ~(16|64|2); sim.travelPermille = -32768; }); await page.waitForTimeout(400);
check((await page.textContent('#limText')).includes('lost track'), 'lost position is reported');
await page.click('#clearLim'); await page.waitForTimeout(200);
check((await page.evaluate(() => sim.action.at(-1)))[0] === 2, 'first tap on Clear only arms it');
await page.click('#clearLim'); await page.waitForTimeout(500);
check((await page.evaluate(() => sim.action.at(-1)))[0] === 3, 'second tap sends action 3');
await page.evaluate(() => { sim.travel = 0; }); await page.waitForTimeout(400);
check((await page.textContent('#limText')).startsWith('No encoder found') && await page.isDisabled('#setA'), 'no encoder: buttons disabled, flag still usable');
await page.click('#limits summary');
// blur releases
await page.mouse.move(cx, cy); await page.mouse.down(); await page.mouse.move(box.x + box.width - 5, cy); await page.waitForTimeout(120);
await page.evaluate(() => window.dispatchEvent(new Event('blur'))); await page.waitForTimeout(150);
last = await page.evaluate(() => sim.control.at(-1)); check(last[0]===0 && last[1]===0, 'losing focus zeroes the slider');
await page.mouse.up();
check(errors.length === 0, 'no page errors ' + errors.join(' | '));
await browser.close();
