/* Testes visuais e de interação do Genesis Studio (Playwright, Chromium).
 *
 *   node tests/visual/teste_visual.js            # capturas em tests/visual/saida/
 *   node tests/visual/teste_visual.js --sem-servidor
 *
 * Verifica, sem depender de pixels exatos:
 *  - toda página abre sem erro no console;
 *  - o mapa do Observatório não está em branco e a arte do Blender carregou;
 *  - reproduzir/turno/voltar/início/linha do tempo/velocidade mudam o quadro;
 *  - clicar num habitante e num prédio abre o inspetor certo;
 *  - trocar de execução, filtros, eventos clicáveis, zoom, luz e teclado funcionam;
 *  - em modo servidor (python -m genesis.serve) uma simulação nova roda até o fim;
 *  - layout estreito (celular) não estoura a largura.
 */
'use strict';
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs');
const net = require('net');

const ROOT = path.resolve(__dirname, '..', '..');
const OUT = path.join(__dirname, 'saida');
const NO_SERVER = process.argv.includes('--sem-servidor');
fs.mkdirSync(OUT, { recursive: true });

let failures = 0, passes = 0;
function check(cond, msg) { if (cond) { passes++; console.log('  ok  ' + msg); } else { failures++; console.log('  FALHOU  ' + msg); } }
const wait = ms => new Promise(r => setTimeout(r, ms));

async function openPage(browser, url, viewport = { width: 1440, height: 1000 }) {
  const page = await browser.newPage({ viewport });
  const errors = [];
  page.on('pageerror', e => errors.push('pageerror: ' + e.message));
  page.on('console', m => { if (m.type() === 'error') errors.push('console: ' + m.text()); });
  page.on('requestfailed', r => { if (!r.url().startsWith('data:')) errors.push('request: ' + r.url()); });
  await page.goto(url);
  await page.waitForTimeout(500);
  return { page, errors };
}
const dbg = page => page.evaluate(() => window.GENESIS_OBS.debug());
async function canvasVariance(page, id) {
  // Em file:// a imagem "suja" o canvas e getImageData é bloqueado; aí usamos o tamanho
  // do PNG do elemento como medida de conteúdo (um canvas vazio comprime para poucos KB).
  const v = await page.evaluate(id => {
    const c = document.getElementById(id); if (!c) return -1;
    try {
      const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
      let sum = 0, sum2 = 0, n = 0;
      for (let i = 0; i < d.length; i += 4 * 97) { const v = (d[i] + d[i + 1] + d[i + 2]) / 3; sum += v; sum2 += v * v; n++; }
      const m = sum / n; return sum2 / n - m * m;
    } catch { return null; }
  }, id);
  if (v !== null) return v;
  const el = await page.$('#' + id);
  const png = await el.screenshot();
  return png.length / 1000;   // KB: mapa real > 100, gráfico do censo > 5
}
async function setTimeline(page, v) {
  await page.evaluate(v => { const t = document.getElementById('obsTimeline'); t.value = v; t.dispatchEvent(new Event('input', { bubbles: true })); }, v);
  await page.waitForTimeout(150);
}

async function staticSuite(browser) {
  console.log('\n[1] Modo arquivo (file://), replays embutidos');
  const { page, errors } = await openPage(browser, 'file://' + path.join(ROOT, 'studio', 'index.html'));
  const video = page.locator('.hero-art video');
  await video.evaluate(el => el.play());
  await page.waitForFunction(() => document.querySelector('.hero-art video').currentTime > 0);
  check(await video.evaluate(el => el.videoWidth === 960 && el.duration >= 3.9), 'transição Blender reproduz localmente');
  await video.evaluate(el => el.pause());
  const pagesList = ['home', 'new', 'world', 'training', 'agents', 'models', 'results', 'architecture'];
  for (const p of pagesList) {
    await page.click('[data-page=' + p + ']');
    await page.waitForTimeout(p === 'world' ? 900 : 250);
    const h1 = await page.textContent('main h1');
    check(!!h1 && h1.trim().length > 0, 'página ' + p + ' renderiza título "' + (h1 || '').trim() + '"');
    await page.screenshot({ path: path.join(OUT, 'pagina_' + p + '.png'), fullPage: p !== 'world' });
  }
  await page.click('[data-page=world]'); await page.waitForTimeout(900);
  const [download] = await Promise.all([
    page.waitForEvent('download'),
    page.click('[data-obs=salvarCenso]'),
  ]);
  const png = fs.readFileSync(await download.path());
  check(download.suggestedFilename().endsWith('.png') && png.toString('ascii', 1, 4) === 'PNG'
    && png.readUInt32BE(16) === 960, 'imagem do censo exportada em PNG');
  let d = await dbg(page);
  check(d.frames > 400, 'replay carregado com ' + d.frames + ' quadros');
  check(d.art && d.image, 'arte do Blender carregada');
  check(await canvasVariance(page, 'obsCanvas') > 50, 'mapa não está em branco');
  check(await canvasVariance(page, 'censusCanvas') > 5, 'gráfico do censo desenhado');

  await page.click('[data-obs=step]'); d = await dbg(page); check(d.fi === 1, 'botão Turno avança 1 quadro');
  await page.click('[data-obs=step]'); await page.click('[data-obs=back]'); d = await dbg(page); check(d.fi === 1, 'botão −1 volta 1 quadro');
  await setTimeline(page, 200); d = await dbg(page); check(d.fi === 200 && d.t === 200, 'linha do tempo leva ao turno 200');
  const clock = await page.textContent('#obsClock'); check(/^D\d \d\d:\d\d$/.test(clock), 'relógio atualizado (' + clock + ')');
  await page.click('[data-obs-speed="12"]');
  await page.click('[data-obs=play]'); await page.waitForTimeout(900); await page.click('[data-obs=play]');
  d = await dbg(page); check(d.fi > 205, 'reproduzir avança automaticamente (quadro ' + d.fi + ')');
  await page.click('[data-obs=reset]'); d = await dbg(page); check(d.fi === 0, 'Início volta ao quadro 0');

  // teclado
  await page.click('#obsCanvas', { position: { x: 5, y: 5 } });
  await page.keyboard.press('ArrowRight'); await page.keyboard.press('Shift+ArrowRight');
  d = await dbg(page); check(d.fi === 19, 'setas do teclado navegam (quadro ' + d.fi + ')');

  // clicar num habitante na rua
  const target = await page.evaluate(() => {
    const r = window.GENESIS_RUNS['zombie_visible-1002'];
    for (let k = 150; k < r.frames.length; k++) {
      const f = r.frames[k];
      const i = f.p.findIndex(q => q[2] === 0 && !r.mapa.predios.some(b => q[0] > b.x0 && q[0] < b.x0 + b.w - 1 && q[1] > b.y0 && q[1] < b.y0 + b.h - 1));
      if (i >= 0) return { k, pid: r.pessoas[i].id, nome: r.pessoas[i].nome };
    }
    return null;
  });
  check(!!target, 'encontrado habitante na rua para clicar');
  if (target) {
    await setTimeline(page, target.k);
    const pos = await page.evaluate(pid => window.GENESIS_OBS.screenOf(pid), target.pid);
    const box = await (await page.$('#obsCanvas')).boundingBox();
    await page.mouse.click(box.x + pos[0], box.y + pos[1]);
    await page.waitForTimeout(200);
    d = await dbg(page);
    const ins = await page.textContent('#obsInspector');
    check(d.sel === target.pid && ins.includes(target.nome), 'clique no mapa seleciona ' + target.nome);
    await page.screenshot({ path: path.join(OUT, 'observatorio_habitante.png') });
    await page.click('[data-obs=sheet]'); await page.waitForTimeout(300);
    check((await page.textContent('main')).includes(target.nome), 'ficha completa abre na página Agentes');
    await page.screenshot({ path: path.join(OUT, 'agentes_ficha.png'), fullPage: true });
    const other = await page.$$('.obs-roster .obs-person');
    await other[3].click(); await page.waitForTimeout(150);
    d = await dbg(page); check(d.sel && d.sel !== target.pid, 'lista de agentes troca a seleção');
    await page.click('[data-page=world]'); await page.waitForTimeout(500);
  }

  // clicar no telhado de um prédio
  const bpos = await page.evaluate(() => { const h = window.GENESIS_OBS.hits.find(x => x.kind === 'b' && x.poly); const p = h.poly; return { id: h.id, x: (p[0][0] + p[2][0]) / 2, y: (p[0][1] + p[2][1]) / 2 }; });
  const box = await (await page.$('#obsCanvas')).boundingBox();
  await page.mouse.click(box.x + bpos.x, box.y + bpos.y); await page.waitForTimeout(200);
  d = await dbg(page);
  check(d.building === bpos.id && (await page.textContent('#obsInspector')).includes('Porta'), 'clique no prédio mostra ocupantes e porta');
  await page.screenshot({ path: path.join(OUT, 'observatorio_predio.png') });

  // eventos, filtros, zoom, luz, troca de execução
  await setTimeline(page, 300);
  await page.click('[data-obs-filter=law]'); await page.waitForTimeout(100);
  const kinds = await page.$$eval('.obs-ev', els => els.map(e => e.className));
  check(kinds.length > 0 && kinds.every(c => c.includes('law')), 'filtro "Leis" mostra só eventos de leis (' + kinds.length + ')');
  const evT = await page.$eval('.obs-ev', e => Number(e.dataset.obsTick));
  await page.click('.obs-ev'); await page.waitForTimeout(150);
  d = await dbg(page); check(d.t === evT, 'clicar num evento leva ao turno dele (' + evT + ')');
  const z0 = await canvasVariance(page, 'obsCanvas');
  await page.click('[data-obs=zoomIn]'); await page.click('[data-obs=zoomIn]'); await page.waitForTimeout(100);
  check(Math.abs((await canvasVariance(page, 'obsCanvas')) - z0) > 1, 'zoom altera o desenho');
  await page.mouse.move(box.x + 300, box.y + 300); await page.mouse.down(); await page.mouse.move(box.x + 380, box.y + 340, { steps: 4 }); await page.mouse.up();
  await page.click('[data-obs=fit]');
  await page.click('[data-obs=night]'); await page.click('[data-obs=night]'); await page.waitForTimeout(200);
  check((await page.textContent('[data-obs=night]')).includes('noite'), 'alternar luz para noite');
  await page.screenshot({ path: path.join(OUT, 'observatorio_noite.png') });
  await page.click('[data-obs=night]');
  await page.selectOption('#obsRun', 'control_no_symptoms-1002'); await page.waitForTimeout(400);
  d = await dbg(page); check(d.key === 'control_no_symptoms-1002', 'troca para a execução de controle');
  await page.screenshot({ path: path.join(OUT, 'observatorio_controle.png') });

  await page.click('[data-page=results]'); await page.waitForTimeout(200);
  for (const t of ['mock', 'estudo', 'leis', 'llm']) {
    await page.click('[data-result=' + t + ']'); await page.waitForTimeout(150);
    check(await page.$('main .panel, main table') !== null, 'resultados · aba ' + t);
    await page.screenshot({ path: path.join(OUT, 'resultados_' + t + '.png'), fullPage: true });
  }
  check(errors.length === 0, 'nenhum erro no console' + (errors.length ? ': ' + errors.join(' | ') : ''));
  await page.close();

  console.log('\n[1b] Cenários de sociedade (replays embutidos)');
  const sc = await openPage(browser, 'file://' + path.join(ROOT, 'studio', 'index.html'));
  const sp = sc.page;
  await sp.click('[data-page=world]'); await sp.waitForTimeout(600);
  const keys = await sp.evaluate(() => Object.keys(window.GENESIS_RUNS));
  for (const k of ['meteoro-aviso_curto-1', 'escassez-padrao-1', 'inflacao-inflacao_20-1', 'muro-fechados-1']) check(keys.includes(k), 'replay ' + k + ' embutido');
  await sp.selectOption('#obsRun', 'muro-fechados-1'); await sp.waitForTimeout(500);
  await setTimeline(sp, 120);
  let sd = await dbg(sp);
  check(sd.key === 'muro-fechados-1', 'troca para o cenário do muro');
  const stats = await sp.textContent('.obs-stats');
  check(stats.includes('Vivos') && stats.includes('Comida · periferia'), 'estatísticas mostram indicadores do cenário');
  check(/Ano \d · dia \d+/.test(await sp.textContent('#obsClock')), 'relógio em anos e dias');
  check((await sp.textContent('#obsInspector')).includes('Indicadores agora'), 'inspetor mostra indicadores globais');
  check(await canvasVariance(sp, 'obsCanvas') > 50, 'mapa com muro desenhado');
  check(await canvasVariance(sp, 'censusCanvas') > 5, 'gráfico de indicadores desenhado');
  const fis = await sp.evaluate(() => { const r = window.GENESIS_RUNS['muro-fechados-1']; const last = r.frames[r.frames.length - 1]; return { n: r.mapa.muros.length, m: (last.muro || []).length, buracos: (last.muro || []).filter(m => m[2]).length, alto: (last.muro || []).filter(m => m[1] > 1).length }; });
  check(fis.m === fis.n && fis.buracos > 0 && fis.alto > 0, 'estado do muro por trecho (buracos e trechos mais altos) no replay');
  await setTimeline(sp, 729);
  await sp.screenshot({ path: path.join(OUT, 'cenario_muro.png') });
  const who = await sp.evaluate(() => {
    const r = window.GENESIS_RUNS['muro-fechados-1'], O = window.GENESIS_OBS;
    const f = r.frames[O.fi];
    const i = f.p.findIndex(q => q[2] === 0);
    return r.pessoas[Math.max(0, i)].id;
  });
  await sp.evaluate(pid => { window.GENESIS_OBS.sel = pid; }, who);
  await sp.click('[data-obs=step]'); await sp.waitForTimeout(200);
  const insp = await sp.textContent('#obsInspector');
  check(insp.includes('Comida') && insp.includes('Dinheiro') && insp.includes('Saúde'), 'inspetor do habitante mostra comida, dinheiro e saúde');
  check((await sp.textContent('#obsTimelineBox')).includes('Leis e projetos'), 'filtros da linha do tempo do cenário');
  await sp.selectOption('#obsRun', 'meteoro-aviso_curto-1'); await sp.waitForTimeout(400);
  await setTimeline(sp, 366);
  const feed = await sp.evaluate(() => window.GENESIS_RUNS['meteoro-aviso_curto-1'].eventos.some(e => e.tipo === 'impacto'));
  check(feed, 'replay do meteoro registra o impacto');
  await sp.screenshot({ path: path.join(OUT, 'cenario_meteoro.png') });
  await sp.click('[data-page=agents]'); await sp.waitForTimeout(300);
  check((await sp.textContent('main')).includes('Recursos agora'), 'página Agentes mostra recursos no cenário de sociedade');
  await sp.click('[data-page=results]'); await sp.waitForTimeout(200);
  await sp.click('[data-result=mock]'); await sp.waitForTimeout(150);
  check((await sp.textContent('main')).includes('Cenários de sociedade'), 'resultados comparam cenários de sociedade');
  await sp.screenshot({ path: path.join(OUT, 'resultados_sociedade.png'), fullPage: true });
  await sp.click('[data-result=cenarios]'); await sp.waitForTimeout(150);
  const cards = await sp.$$('.obs-cats .panel');
  check(cards.length >= 8, 'catálogo lista ' + cards.length + ' simulações');
  await sp.screenshot({ path: path.join(OUT, 'resultados_catalogo.png'), fullPage: true });
  check(sc.errors.length === 0, 'nenhum erro no console (cenários)' + (sc.errors.length ? ': ' + sc.errors.join(' | ') : ''));
  await sp.close();

  console.log('\n[2] Layout estreito (390 px)');
  const m = await openPage(browser, 'file://' + path.join(ROOT, 'studio', 'index.html'), { width: 390, height: 844 });
  await m.page.evaluate(() => go('world')); await m.page.waitForTimeout(700);
  const overflow = await m.page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  check(overflow <= 2, 'sem rolagem horizontal no celular (excesso ' + overflow + ' px)');
  check(await canvasVariance(m.page, 'obsCanvas') > 50, 'mapa desenhado no celular');
  await m.page.screenshot({ path: path.join(OUT, 'celular_observatorio.png'), fullPage: true });
  check(m.errors.length === 0, 'nenhum erro no console (celular)' + (m.errors.length ? ': ' + m.errors.join(' | ') : ''));
  await m.page.close();
}

function freePort() { return new Promise(res => { const s = net.createServer(); s.listen(0, '127.0.0.1', () => { const p = s.address().port; s.close(() => res(p)); }); }); }

async function serverSuite(browser) {
  console.log('\n[3] Modo servidor (motor ao vivo)');
  const port = await freePort();
  const py = process.env.PYTHON || 'python3';
  const proc = spawn(py, ['-m', 'genesis.serve', '--port', String(port)], { cwd: ROOT, stdio: 'ignore' });
  try {
    let up = false;
    for (let i = 0; i < 50 && !up; i++) { try { const r = await fetch('http://127.0.0.1:' + port + '/api/ping'); up = r.ok; } catch { await wait(200); } }
    check(up, 'servidor respondeu em 127.0.0.1:' + port);
    if (!up) return;
    const { page, errors } = await openPage(browser, 'http://127.0.0.1:' + port + '/');
    await page.waitForTimeout(500);
    check((await page.textContent('.topright .tag')).includes('MOTOR CONECTADO'), 'interface detecta o motor');
    await page.click('[data-page=world]'); await page.waitForTimeout(500);
    await page.fill('#lvPop', '15'); await page.fill('#lvSeed', '77');
    await page.click('[data-obs=liveNew]');
    await page.waitForFunction(() => window.GENESIS_OBS.key === 'ao-vivo', null, { timeout: 30000 });
    let d = await dbg(page);
    check(d.key === 'ao-vivo' && d.frames === 1, 'simulação nova criada no motor');
    await page.click('[data-obs=step]'); await page.waitForTimeout(800);
    d = await dbg(page); check(d.frames >= 2 && d.fi >= 1, 'Turno pede um passo ao motor (' + d.frames + ' quadros)');
    await page.click('[data-obs-speed="12"]');
    await page.click('[data-obs=play]');
    await page.waitForTimeout(6000);
    d = await dbg(page);
    check(d.frames > 30, 'reprodução ao vivo gera quadros (' + d.frames + ')');
    await page.screenshot({ path: path.join(OUT, 'ao_vivo.png') });
    await page.click('[data-obs=play]');
    const pop = await page.evaluate(() => window.GENESIS_RUNS['ao-vivo'].pessoas.filter(p => !p.forasteiro).length);
    check(pop === 15, 'população pedida respeitada (' + pop + ')');
    // simulação de outro cenário, com variante e parâmetro escolhidos no formulário
    await page.selectOption('#lvCen', 'meteoro'); await page.waitForTimeout(200);
    await page.selectOption('#lvVar', 'aviso_curto'); await page.waitForTimeout(200);
    await page.click('.obs-params summary');
    await page.fill('[data-param=capacidade_abrigo]', '12');
    await page.fill('#lvPop', '12'); await page.fill('#lvTicks', '40');
    await page.click('[data-obs=liveNew]');
    await page.waitForFunction(() => { const r = window.GENESIS_RUNS['ao-vivo']; return r && r.universo && r.universo.id === 'meteoro'; }, null, { timeout: 30000 });
    const u = await page.evaluate(() => { const r = window.GENESIS_RUNS['ao-vivo']; return { v: r.universo.variante, cap: r.universo.params.capacidade_abrigo, t: r.meta.turnos }; });
    check(u.v === 'aviso_curto' && u.cap === 12 && u.t === 40, 'formulário cria meteoro/aviso_curto com parâmetro e turnos (' + JSON.stringify(u) + ')');
    await page.click('[data-obs-speed="12"]'); await page.click('[data-obs=play]'); await page.waitForTimeout(4000); await page.click('[data-obs=play]');
    d = await dbg(page); check(d.frames > 10, 'meteoro ao vivo avança (' + d.frames + ' quadros)');
    check((await page.textContent('.obs-stats')).includes('Anos até o impacto'), 'estatísticas ao vivo do meteoro');
    await page.screenshot({ path: path.join(OUT, 'ao_vivo_meteoro.png') });
    check(errors.length === 0, 'nenhum erro no console (servidor)' + (errors.length ? ': ' + errors.join(' | ') : ''));
    await page.close();
  } finally { proc.kill(); }
}

(async () => {
  const browser = await chromium.launch();
  try {
    await staticSuite(browser);
    if (!NO_SERVER) await serverSuite(browser);
  } finally { await browser.close(); }
  console.log('\n' + passes + ' verificações ok, ' + failures + ' falhas. Capturas em ' + path.relative(ROOT, OUT) + '/');
  process.exit(failures ? 1 : 0);
})().catch(e => { console.error(e); process.exit(2); });
