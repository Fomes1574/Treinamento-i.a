/* Genesis Studio · Observatório real.
 *
 * Consome o contrato "genesis-replay" (v1 e v2) gerado pelo motor Python (genesis/export.py)
 * e desenha a cidade renderizada no Blender (studio/blender/cidade_motor.py) com uma camada
 * calibrada: pixel = origem + x*ex + y*ey + z*ez. A interface nunca altera o mundo; no modo
 * ao vivo ela só pede turnos ao servidor local (genesis/serve.py, somente 127.0.0.1).
 *
 * Carregado depois do script principal de index.html: reaproveita head/stat/panel/tag/esc/icon
 * e substitui as páginas world, agents e results.
 */
'use strict';
(function () {
  const RUNS = window.GENESIS_RUNS = window.GENESIS_RUNS || {};
  const ART = window.GENESIS_ARTE || null;
  const STATUS = ['humano', 'infectado', 'atacante', 'morto', 'destruído'];
  const STATUS_COLOR = ['#9ae4cd', '#e2bf85', '#e78e82', '#7b8790', '#4c555c'];
  const RUN_LABEL = { zombie_visible: 'Fenótipo visível', control_no_symptoms: 'Controle · aparência de doente' };
  const EVENT_KIND = {
    mordida: ['Mordida', 'bad'], morte: ['Morte', 'bad'], transformacao: ['Transformação', 'bad'],
    porta_arrombada: ['Porta arrombada', 'bad'], batidas: ['Batidas', 'warn'], avistamento: ['Avistamento', 'warn'],
    gritar: ['Grito', 'warn'], falar: ['Fala', ''], trancar_porta: ['Tranca', 'ok'], destrancar_porta: ['Destranca', ''],
    barricar: ['Barricada', 'ok'], fugir: ['Fuga', 'warn'], atacar: ['Ataque', 'bad'], propor_regra: ['Proposta', 'law'],
    votar: ['Voto', 'law'], votacao_encerrada: ['Votação', 'law'],
    anuncio: ['Notícia', 'warn'], relatorio: ['Relatório', 'warn'], mudanca_mundo: ['Mudança no mundo', 'warn'],
    impacto: ['Impacto', 'bad'], roubar: ['Roubo', 'bad'], forcar_porta: ['Forçou', 'bad'], portao_arrombado: ['Portão arrombado', 'bad'],
    dar: ['Doação', 'ok'], muro_aberto: ['Muro aberto', 'bad'], muro_fechado: ['Muro tapado', 'ok'], muro_elevado: ['Muro mais alto', 'warn'],
    arremessar: ['Arremesso', 'warn'], projeto: ['Projeto', 'law'], projeto_concluido: ['Projeto pronto', 'law'], acao_livre: ['Ação livre', '']
  };
  const IND_LABEL = {
    ano: 'Ano', indice_precos: 'Índice de preços', preco_comida: 'Preço da ração', estoque_mercados: 'Estoque nos mercados',
    mercados_abertos: 'Mercados abertos', comida_media: 'Comida média (rações)', dinheiro_mediano: 'Dinheiro mediano',
    salario_real: 'Salário real (rações/dia)', famintos: 'Famintos', mortes_fome: 'Mortes por fome', gini_riqueza: 'Gini da riqueza',
    roubos: 'Roubos', doacoes: 'Doações', acoes_livres: 'Ações livres', projetos_concluidos: 'Projetos concluídos',
    reserva_anos: 'Reserva (anos)', anos_para_impacto: 'Anos até o impacto', abrigos_concluidos: 'Abrigos prontos',
    vagas_abrigo: 'Vagas em abrigos', comida_media_periferia: 'Comida · periferia', comida_media_centro: 'Comida · centro',
    famintos_periferia: 'Famintos · periferia', famintos_centro: 'Famintos · centro', portoes_abertos: 'Portões abertos', travessias: 'Travessias',
    buracos_no_muro: 'Buracos no muro', altura_media_muro: 'Altura média do muro', resistencia_muro: 'Resistência do muro (%)',
    vigias_ativos: 'Vigias ativos', pedradas: 'Pedradas', arremessos: 'Arremessos', comida_no_chao: 'Comida no chão', comida_escondida: 'Comida escondida'
  };
  const IND_COLORS = ['#95c4eb', '#e2bf85', '#c39be8', '#9ae4cd'];
  const indLabel = k => IND_LABEL[k] || k;
  const fmtNum = v => typeof v !== 'number' ? String(v ?? '—') : Math.abs(v) >= 1000 ? Math.round(v).toLocaleString('pt-BR') : (Math.round(v * 100) / 100).toLocaleString('pt-BR');

  const O = window.GENESIS_OBS = {
    key: Object.keys(RUNS)[0] || null, fi: 0, playing: false, speed: 2, timer: null,
    sel: null, selBuilding: null, zoom: 1, pan: [0, 0], labels: true, trails: true, night: 'auto',
    live: false, liveBusy: false, liveError: null, hits: [], images: {}, filter: 'todos'
  };

  /* ------------------------------------------------------------------ dados */
  const run = () => (O.key && RUNS[O.key]) || null;
  const uni = r => (r && r.universo) || { id: 'surto', nome: 'Surto', variante: r ? r.meta.condicao : '', campos_pessoa: [], indicadores_destaque: [] };
  const isSoc = r => uni(r).id !== 'surto';
  const runLabel = r => isSoc(r) ? uni(r).nome + ' · ' + uni(r).variante : (RUN_LABEL[r.meta.condicao] || r.meta.condicao);
  const dailyRun = r => r && r.meta.minutos_por_turno >= 1440;
  function turnText(r) { const m = r.meta.minutos_por_turno; return m >= 1440 ? (m === 1440 ? '1 dia' : (m / 1440) + ' dias') : m + ' min'; }
  function extra(i, key) { const r = run(), f = frameNow(); if (!r || !f || !f.x || !f.x[i]) return null; const k = uni(r).campos_pessoa.indexOf(key); return k < 0 ? null : f.x[i][k]; }
  const brl = v => 'R$ ' + (Number(v) || 0).toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  const frames = () => (run() ? run().frames : []);
  const frameNow = () => frames()[Math.min(O.fi, frames().length - 1)] || null;
  const people = () => (run() ? run().pessoas : []);
  const personIdx = pid => people().findIndex(p => p.id === pid);
  const nameOf = pid => { const p = people().find(q => q.id === pid); return p ? (p.forasteiro ? 'Forasteiro' : p.nome) : (pid || '?'); };
  const buildings = () => (run() ? run().mapa.predios : []);
  function buildingAt(x, y) {
    return buildings().find(b => x > b.x0 && x < b.x0 + b.w - 1 && y > b.y0 && y < b.y0 + b.h - 1) || null;  // interior, como World.building_of
  }
  function hourOf(t) { const r = run(); const m = (r ? r.meta.hora_inicial : 8) * 60 + t * (r ? r.meta.minutos_por_turno : 10); return { day: Math.floor(m / 1440) + 1, h: Math.floor(m % 1440 / 60), min: m % 60 }; }
  function clockText(t) {
    const r = run();
    if (dailyRun(r)) { const d = Math.floor(t * r.meta.minutos_por_turno / 1440); return 'Ano ' + (Math.floor(d / 365) + 1) + ' · dia ' + (d % 365 + 1); }
    const c = hourOf(t); return 'D' + c.day + ' ' + String(c.h).padStart(2, '0') + ':' + String(c.min).padStart(2, '0');
  }
  function isNight(t) { if (O.night !== 'auto') return O.night === 'noite'; if (dailyRun(run())) return false; const h = hourOf(t).h; return h >= 19 || h < 6; }
  function eventsUntil(t) { const r = run(); return r ? r.eventos.filter(e => e.t <= t) : []; }

  /* ---------------------------------------------------------- imagem/projeção */
  function img(name) {
    if (!name) return null;
    if (!O.images[name]) {
      const im = new Image();
      im.onload = () => drawWorld();
      im.onerror = () => { im.failed = true; drawWorld(); };
      im.src = 'assets/' + name;
      O.images[name] = im;
    }
    return O.images[name];
  }
  const P = ART ? ART.projecao : { origem: [787.5, 182.8], ex: [21.56, 12.31], ey: [-21.56, 12.31], ez: [0, -25.04] };
  const ARTW = ART ? ART.largura : 1920, ARTH = ART ? ART.altura : 1200;
  const heightOf = b => (ART && ART.alturas && ART.alturas[b.nome]) || 3;
  function proj(x, y, z) { return [P.origem[0] + x * P.ex[0] + y * P.ey[0] + z * P.ez[0], P.origem[1] + x * P.ex[1] + y * P.ey[1] + z * P.ez[1]]; }

  /* ------------------------------------------------------------------ desenho */
  let view = { s: 1, ox: 0, oy: 0, W: 0, H: 0 };
  function drawWorld() {
    const c = document.getElementById('obsCanvas');
    if (!c) return;
    const rect = c.getBoundingClientRect();
    if (rect.width < 2 || rect.height < 2) return;
    const dpr = Math.min(window.devicePixelRatio || 1, 2), W = rect.width, H = rect.height;
    if (c.width !== Math.round(W * dpr) || c.height !== Math.round(H * dpr)) { c.width = Math.round(W * dpr); c.height = Math.round(H * dpr); }
    const ctx = c.getContext('2d');
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    const night = isNight(frameNow() ? frameNow().t : 0);
    const g = ctx.createRadialGradient(W * .5, H * .45, 10, W * .5, H * .5, Math.max(W, H) * .7);
    g.addColorStop(0, night ? '#1a2638' : '#2b4340'); g.addColorStop(1, night ? '#070b12' : '#0f1a22');
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);

    const s = Math.min(W / ARTW, H / ARTH) * 1.04 * O.zoom;
    view = { s, W, H, ox: (W - ARTW * s) / 2 + O.pan[0], oy: (H - ARTH * s) / 2 + O.pan[1] };
    const toScreen = (x, y, z) => { const p = proj(x, y, z); return [view.ox + p[0] * s, view.oy + p[1] * s]; };
    const im = img(ART ? (night ? ART.imagem_noite : ART.imagem) : null);
    if (im && im.complete && im.naturalWidth) { if (night) ctx.filter = 'brightness(1.45) saturate(1.1)'; ctx.drawImage(im, view.ox, view.oy, ARTW * s, ARTH * s); ctx.filter = 'none'; }
    else drawFallbackMap(ctx, toScreen);

    const r = run(), f = frameNow();
    O.hits = [];
    if (!r || !f) { emptyNote(ctx, W, H, 'Nenhum replay carregado'); return; }
    const unit = Math.max(3, 21.5 * s);

    // ocupantes por prédio
    const inside = {};
    f.p.forEach((row, i) => { const b = buildingAt(row[0], row[1]); if (b) (inside[b.id] = inside[b.id] || []).push(i); });

    // rastro do selecionado
    const si = O.sel != null ? personIdx(O.sel) : -1;
    if (si >= 0 && O.trails) {
      ctx.beginPath();
      const fr = frames(), from = Math.max(0, O.fi - 36);
      for (let k = from; k <= O.fi; k++) { const q = fr[k].p[si]; const v = toScreen(q[0] + .5, q[1] + .5, .05); k === from ? ctx.moveTo(v[0], v[1]) : ctx.lineTo(v[0], v[1]); }
      ctx.strokeStyle = '#9ae4cd88'; ctx.lineWidth = Math.max(1.2, unit * .12); ctx.setLineDash([unit * .3, unit * .25]); ctx.stroke(); ctx.setLineDash([]);
    }

    // portas
    buildings().forEach((b, bi) => {
      const st = f.portas[bi] || [0, 0, 0];
      const v = toScreen(b.porta[0] + .5, b.porta[1] + 1.05, .55);
      const col = st[2] ? '#e78e82' : st[1] ? '#e2bf85' : st[0] ? '#95c4eb' : null;
      if (!col) return;
      const rr = Math.max(4, unit * .32);
      ctx.beginPath(); ctx.arc(v[0], v[1], rr, 0, 6.283); ctx.fillStyle = '#0b1118dd'; ctx.fill(); ctx.lineWidth = 1.5; ctx.strokeStyle = col; ctx.stroke();
      ctx.fillStyle = col; ctx.font = '700 ' + Math.max(7, rr * 1.15) + 'px Segoe UI,sans-serif'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      ctx.fillText(st[2] ? '×' : st[1] ? String(st[1]) : '■', v[0], v[1] + .5);
    });

    // muros e portões do cenário
    const mapa = r.mapa;
    if (mapa.muros && mapa.muros.length) {
      // estado por trecho (alinhado a mapa.muros): [resistência %, altura, buraco]
      mapa.muros.map((c, k) => [c, (f.muro || [])[k] || [100, 1, 0]]).sort((a, b) => (a[0][0] + a[0][1]) - (b[0][0] + b[0][1])).forEach(([[x, y], ms]) => {
        const hole = ms[2], wh = hole ? .35 : 1.6 * (1 + .45 * (ms[1] - 1)), dmg = Math.max(0, Math.min(1, 1 - ms[0] / 100));
        const pts = [[x, y], [x + 1, y], [x + 1, y + 1], [x, y + 1]];
        const top = pts.map(q => toScreen(q[0], q[1], wh)), bot = pts.map(q => toScreen(q[0], q[1], 0));
        const tint = (hex) => hole ? '#3a3230' : shadeHex(hex, 1 - .35 * dmg);
        ctx.beginPath(); [bot[1], bot[2], top[2], top[1]].forEach((q, k) => k ? ctx.lineTo(q[0], q[1]) : ctx.moveTo(q[0], q[1])); ctx.closePath(); ctx.fillStyle = tint('#5b4f4a'); ctx.fill();
        ctx.beginPath(); [bot[2], bot[3], top[3], top[2]].forEach((q, k) => k ? ctx.lineTo(q[0], q[1]) : ctx.moveTo(q[0], q[1])); ctx.closePath(); ctx.fillStyle = tint('#6e615a'); ctx.fill();
        ctx.beginPath(); top.forEach((q, k) => k ? ctx.lineTo(q[0], q[1]) : ctx.moveTo(q[0], q[1])); ctx.closePath(); ctx.fillStyle = hole ? '#1d1817' : ms[1] > 1 ? '#a39184' : tint('#8c7d73'); ctx.fill();
        if (dmg > .3 && !hole) { const m = toScreen(x + .5, y + .5, wh * .6); ctx.strokeStyle = '#2a2220'; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(m[0] - unit * .15, m[1] - unit * .2); ctx.lineTo(m[0] + unit * .05, m[1]); ctx.lineTo(m[0] - unit * .05, m[1] + unit * .2); ctx.stroke(); }
        if (hole && O.labels && unit >= 7) label(ctx, 'buraco', top[0][0], top[0][1] - 4, '#e78e82');
      });
      // coisas no chão: [x, y, comida, dinheiro]
      (f.chao || []).forEach(([x, y, c, d]) => {
        const v = toScreen(x + .5, y + .5, .1), rr = Math.max(3, unit * .2);
        ctx.beginPath(); ctx.arc(v[0], v[1], rr, 0, 6.283); ctx.fillStyle = c > 0 ? '#d9a35b' : '#9ad18a'; ctx.fill(); ctx.strokeStyle = '#0b1118'; ctx.lineWidth = 1; ctx.stroke();
      });
      (mapa.portoes || []).forEach((g, gi) => {
        const st = (f.portoes || [])[gi] || [1, 0, 0];
        const v = toScreen(g.pos[0] + .5, g.pos[1] + .5, 1.9), rr = Math.max(5, unit * .4);
        const col = st[1] ? '#e78e82' : st[0] ? '#e2bf85' : '#9ae4cd';
        ctx.beginPath(); ctx.arc(v[0], v[1], rr, 0, 6.283); ctx.fillStyle = '#0b1118ee'; ctx.fill(); ctx.lineWidth = 2; ctx.strokeStyle = col; ctx.stroke();
        ctx.fillStyle = col; ctx.font = '700 ' + Math.max(8, rr) + 'px Segoe UI,sans-serif'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
        ctx.fillText(st[1] ? '×' : st[0] ? '▮' : '↔', v[0], v[1] + .5);
        if (O.labels && unit >= 7) label(ctx, g.nome + (st[1] ? ' (arrombado)' : st[0] ? ' (fechado)' : ' (aberto)'), v[0], v[1] - rr - 2, col);
      });
    }

    let selLabel = null;
    // pessoas na rua (ordenadas por profundidade)
    const street = [];
    f.p.forEach((row, i) => { if (!buildingAt(row[0], row[1])) street.push(i); });
    street.sort((a, b) => (f.p[a][0] + f.p[a][1]) - (f.p[b][0] + f.p[b][1]));
    for (const i of street) {
      const row = f.p[i], st = row[2], pr = people()[i];
      const base = toScreen(row[0] + .5, row[1] + .5, 0), head = toScreen(row[0] + .5, row[1] + .5, 1.7);
      if (st >= 3) {
        ctx.strokeStyle = STATUS_COLOR[st]; ctx.lineWidth = Math.max(1.2, unit * .1);
        const d = unit * .22; ctx.beginPath(); ctx.moveTo(base[0] - d, base[1] - d * .5); ctx.lineTo(base[0] + d, base[1] + d * .5); ctx.moveTo(base[0] + d, base[1] - d * .5); ctx.lineTo(base[0] - d, base[1] + d * .5); ctx.stroke();
        O.hits.push({ kind: 'p', i, x: base[0], y: base[1], r: unit * .5 });
        continue;
      }
      if (i === si) { ctx.beginPath(); ctx.ellipse(base[0], base[1], unit * .55, unit * .3, 0, 0, 6.283); ctx.fillStyle = '#9ae4cd33'; ctx.fill(); ctx.strokeStyle = '#9ae4cd'; ctx.lineWidth = 1.5; ctx.stroke(); }
      ctx.beginPath(); ctx.ellipse(base[0] + unit * .06, base[1] + unit * .04, unit * .22, unit * .11, 0, 0, 6.283); ctx.fillStyle = '#05080b88'; ctx.fill();
      let col = pr && pr.forasteiro && st === 2 ? '#e78e82' : STATUS_COLOR[st];
      const sa = f.x ? extra(i, 'saude') : null;
      if (st === 0 && sa != null) col = sa < .5 ? '#e78e82' : sa < .85 ? '#e2bf85' : '#9ae4cd';
      const bw = Math.max(4, unit * .34);
      ctx.fillStyle = shadeHex(col, .72); roundRect(ctx, base[0] - bw / 2, head[1] + bw * .9, bw, base[1] - head[1] - bw * .9, bw * .45); ctx.fill();
      ctx.beginPath(); ctx.arc(head[0], head[1] + bw * .45, bw * .62, 0, 6.283); ctx.fillStyle = st === 2 ? '#a7b28f' : '#e2c8ad'; ctx.fill();
      if (row[3]) { ctx.beginPath(); ctx.arc(head[0] + bw, head[1], bw * .32, 0, 6.283); ctx.fillStyle = '#e78e82'; ctx.fill(); }
      if (f.vigias && pr && f.vigias.includes(pr.id)) { ctx.beginPath(); ctx.arc(head[0], head[1] + bw * .45, bw * 1.3, 0, 6.283); ctx.strokeStyle = '#7fb2ff'; ctx.lineWidth = 1.6; ctx.stroke(); }
      if (st === 0 && row[4] >= .6) { ctx.beginPath(); ctx.arc(head[0], head[1] + bw * .45, bw * 1.15, 0, 6.283); ctx.strokeStyle = '#e2bf85aa'; ctx.lineWidth = 1; ctx.stroke(); }
      O.hits.push({ kind: 'p', i, x: (base[0] + head[0]) / 2, y: (base[1] + head[1]) / 2, r: Math.max(8, unit * .6) });
      if (i === si) selLabel = [pr ? (pr.forasteiro ? 'Forasteiro' : pr.nome) : '?', head[0], head[1] - bw * .4]; else if (O.labels && O.zoom >= 1.6) label(ctx, pr ? (pr.forasteiro ? 'Forasteiro' : pr.nome) : '?', head[0], head[1] - bw * .4, '#dce6df');
    }

    // falas deste turno
    const r0 = run();
    const talk = r0.eventos.filter(e => (e.tipo === 'falar' || e.tipo === 'gritar') && e.t <= f.t && e.t > f.t - 2).slice(-4);
    for (const e of talk) {
      const i = personIdx(e.ator); if (i < 0) continue;
      const row = f.p[i]; if (buildingAt(row[0], row[1]) && O.zoom < 1.3) continue;
      const v = toScreen(row[0] + .5, row[1] + .5, 2.4);
      const txt = e.texto.replace(/^[^:]+:\s*/, '');
      bubble(ctx, txt.length > 48 ? txt.slice(0, 46) + '…"' : txt, v[0], v[1], e.tipo === 'gritar');
    }

    // contadores por prédio
    buildings().forEach(b => {
      const list = inside[b.id] || [];
      const h = heightOf(b);
      const top = toScreen(b.x0 + b.w / 2, b.y0 + b.h / 2, h + 1.8);
      const humans = list.filter(i => f.p[i][2] <= 1).length, attackers = list.filter(i => f.p[i][2] === 2).length;
      const quad = [[b.x0, b.y0], [b.x0 + b.w, b.y0], [b.x0 + b.w, b.y0 + b.h], [b.x0, b.y0 + b.h]].map(q => toScreen(q[0], q[1], h * .6));
      O.hits.push({ kind: 'b', id: b.id, poly: quad });
      if (O.selBuilding === b.id) {
        ctx.beginPath(); quad.forEach((q, k) => k ? ctx.lineTo(q[0], q[1]) : ctx.moveTo(q[0], q[1])); ctx.closePath();
        ctx.fillStyle = '#9ae4cd22'; ctx.fill(); ctx.strokeStyle = '#9ae4cd'; ctx.lineWidth = 1.5; ctx.stroke();
      }
      if (!humans && !attackers && !(O.labels && unit >= 7)) return;
      const parts = [];
      if (O.labels && unit >= 7) parts.push(b.nome);
      if (humans) parts.push('👤 ' + humans);
      if (attackers) parts.push('⚠ ' + attackers);
      const txt = parts.join('  ·  ');
      ctx.font = '600 ' + Math.max(9, Math.min(13, unit * .55)) + 'px Segoe UI,sans-serif';
      const w = ctx.measureText(txt).width + 14, hh = Math.max(16, Math.min(21, unit * .9));
      ctx.beginPath(); ctx.moveTo(top[0], top[1] + hh / 2); ctx.lineTo(top[0], toScreen(b.x0 + b.w / 2, b.y0 + b.h / 2, h)[1]); ctx.strokeStyle = '#ffffff44'; ctx.lineWidth = 1; ctx.stroke();
      ctx.fillStyle = attackers ? '#3a1a1aee' : humans ? '#0f1c24ee' : '#0f1c24b0'; roundRect(ctx, top[0] - w / 2, top[1] - hh / 2, w, hh, 5); ctx.fill();
      ctx.strokeStyle = attackers ? '#e78e82' : humans ? '#5f8a86' : '#3a4c55'; ctx.lineWidth = 1; ctx.stroke();
      ctx.fillStyle = attackers ? '#f1b3aa' : humans ? '#e6efe9' : '#a9b8c0'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(txt, top[0], top[1] + .5);
      O.hits.push({ kind: 'b', id: b.id, x: top[0], y: top[1], r: w / 2 });
    });
    if (selLabel) label(ctx, selLabel[0], selLabel[1], selLabel[2], '#a9eed8');
  }
  function drawFallbackMap(ctx, toScreen) {
    // sem a arte do Blender: chão e prédios em blocos, na mesma projeção
    const quad = (pts, fill) => { ctx.beginPath(); pts.forEach((q, k) => k ? ctx.lineTo(q[0], q[1]) : ctx.moveTo(q[0], q[1])); ctx.closePath(); ctx.fillStyle = fill; ctx.fill(); };
    quad([toScreen(0, 0, 0), toScreen(48, 0, 0), toScreen(48, 32, 0), toScreen(0, 32, 0)], '#3b4a45');
    buildings().slice().sort((a, b) => (a.x0 + a.y0) - (b.x0 + b.y0)).forEach(b => {
      const h = heightOf(b), x1 = b.x0 + b.w, y1 = b.y0 + b.h;
      quad([toScreen(x1, b.y0, 0), toScreen(x1, y1, 0), toScreen(x1, y1, h), toScreen(x1, b.y0, h)], '#6f7a72');
      quad([toScreen(b.x0, y1, 0), toScreen(x1, y1, 0), toScreen(x1, y1, h), toScreen(b.x0, y1, h)], '#8b958b');
      quad([toScreen(b.x0, b.y0, h), toScreen(x1, b.y0, h), toScreen(x1, y1, h), toScreen(b.x0, y1, h)], '#a5ad9f');
    });
  }
  function emptyNote(ctx, W, H, t) { ctx.fillStyle = '#c9d4da'; ctx.font = '600 15px Segoe UI,sans-serif'; ctx.textAlign = 'center'; ctx.fillText(t, W / 2, H / 2); }
  function roundRect(ctx, x, y, w, h, r) { ctx.beginPath(); ctx.moveTo(x + r, y); ctx.arcTo(x + w, y, x + w, y + h, r); ctx.arcTo(x + w, y + h, x, y + h, r); ctx.arcTo(x, y + h, x, y, r); ctx.arcTo(x, y, x + w, y, r); ctx.closePath(); }
  function shadeHex(hex, f) { const n = parseInt(hex.slice(1), 16); const c = v => Math.max(0, Math.min(255, Math.round(v * f))); return 'rgb(' + c(n >> 16) + ',' + c((n >> 8) & 255) + ',' + c(n & 255) + ')'; }
  function label(ctx, t, x, y, fg) { ctx.font = '600 11px Segoe UI,sans-serif'; const w = ctx.measureText(t).width + 10; ctx.fillStyle = '#0d1a21e6'; roundRect(ctx, x - w / 2, y - 18, w, 15, 4); ctx.fill(); ctx.fillStyle = fg; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(t, x, y - 10.5); }
  function bubble(ctx, t, x, y, shout) {
    ctx.font = (shout ? '700 ' : '500 ') + '11px Segoe UI,sans-serif';
    const w = Math.min(260, ctx.measureText(t).width + 14), h = 20;
    ctx.fillStyle = shout ? '#f6e3c4' : '#eef4f2'; roundRect(ctx, x - w / 2, y - h - 6, w, h, 7); ctx.fill();
    ctx.beginPath(); ctx.moveTo(x - 5, y - 6.5); ctx.lineTo(x, y); ctx.lineTo(x + 5, y - 6.5); ctx.fill();
    ctx.fillStyle = '#18242b'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(t, x, y - h / 2 - 6, w - 10);
  }

  /* ------------------------------------------------------- gráfico do censo */
  function salvarCenso() {
    const frame = frameNow();
    if (!frame) return;
    const r = run(), census = frame.censo;
    const rows = isSoc(r)
      ? [['Vivos', census.human, '#98e2c8'], ['Mortos', census.dead + census.destroyed, '#a8b8c3']]
      : [['Humanos', census.human, '#98e2c8'], ['Infectados', census.incubating, '#e2bf85'],
         ['Atacantes', census.zombie, '#e78e82'], ['Mortos', census.dead + census.destroyed, '#a8b8c3']];
    const image = document.createElement('canvas');
    image.width = 960;
    image.height = 226 + 68 * rows.length;
    const ctx = image.getContext('2d');
    ctx.fillStyle = '#13232c';
    ctx.fillRect(0, 0, image.width, image.height);
    ctx.fillStyle = '#98e2c8';
    ctx.font = '600 21px system-ui';
    ctx.fillText('GENESIS   /   CENSO', 44, 52);
    ctx.fillStyle = '#ecf3ef';
    ctx.font = '600 38px system-ui';
    ctx.fillText(runLabel(r), 44, 112, 870);
    ctx.font = '24px system-ui';
    ctx.fillStyle = '#b0c3cd';
    ctx.fillText('Turno ' + frame.t + '   ·   Semente ' + r.meta.semente, 44, 157);
    const total = rows.reduce((sum, row) => sum + row[1], 0);
    rows.forEach(([name, value, color], index) => {
      const y = 215 + 68 * index;
      ctx.textAlign = 'left';
      ctx.fillStyle = color;
      ctx.fillText(name, 44, y);
      ctx.textAlign = 'right';
      ctx.fillText(String(value), 916, y);
      ctx.fillStyle = '#263943';
      ctx.fillRect(44, y + 12, 872, 8);
      ctx.fillStyle = color;
      ctx.fillRect(44, y + 12, 872 * value / Math.max(1, total), 8);
    });
    const link = document.createElement('a');
    link.download = 'genesis-censo-s' + r.meta.semente + '-t' + frame.t + '.png';
    link.href = image.toDataURL('image/png');
    link.click();
  }

  function drawCensus() {
    const c = document.getElementById('censusCanvas');
    if (!c) return;
    const rect = c.getBoundingClientRect(); if (rect.width < 2) return;
    const dpr = Math.min(window.devicePixelRatio || 1, 2), W = rect.width, H = rect.height;
    c.width = Math.round(W * dpr); c.height = Math.round(H * dpr);
    const ctx = c.getContext('2d'); ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, W, H);
    const fr = frames(); if (!fr.length) return;
    const total = Math.max(1, fr[0].censo.populacao), n = Math.max(1, Math.max(run().meta.turnos || 0, fr[fr.length - 1].t));
    const keys = [['human', '#5fae98'], ['incubating', '#c9a46a'], ['zombie', '#c8695f'], ['dead', '#5d6870'], ['destroyed', '#3c454b']];
    const xs = k => (fr[k].t / n) * W;
    let acc = fr.map(() => 0);
    for (const [key, col] of keys) {
      ctx.beginPath();
      fr.forEach((f, k) => { const y = H - ((acc[k] + f.censo[key]) / total) * H; k ? ctx.lineTo(xs(k), y) : ctx.moveTo(xs(k), y); });
      for (let k = fr.length - 1; k >= 0; k--) ctx.lineTo(xs(k), H - (acc[k] / total) * H);
      ctx.closePath(); ctx.fillStyle = col; ctx.fill();
      acc = acc.map((a, k) => a + fr[k].censo[key]);
    }
    if (isSoc(run())) {
      ctx.globalAlpha = .35; ctx.fillStyle = '#0d151b'; ctx.fillRect(0, 0, W, H); ctx.globalAlpha = 1;
      uni(run()).indicadores_destaque.slice(0, 4).forEach((key, ci) => {
        const vals = fr.map(f => (f.ind || {})[key]).filter(v => typeof v === 'number');
        if (!vals.length) return;
        const lo = Math.min(0, ...vals), hi = Math.max(...vals), span = (hi - lo) || 1;
        ctx.beginPath(); let started = false;
        fr.forEach((f, k) => { const v = (f.ind || {})[key]; if (typeof v !== 'number') return; const y = H - 3 - ((v - lo) / span) * (H - 6); started ? ctx.lineTo(xs(k), y) : ctx.moveTo(xs(k), y); started = true; });
        ctx.strokeStyle = IND_COLORS[ci]; ctx.lineWidth = 1.8; ctx.stroke();
      });
    } else {
      ctx.beginPath(); fr.forEach((f, k) => { const y = H - (f.censo.abrigados / total) * H; k ? ctx.lineTo(xs(k), y) : ctx.moveTo(xs(k), y); });
      ctx.strokeStyle = '#95c4eb'; ctx.lineWidth = 1.4; ctx.stroke();
    }
    const f = frameNow(); if (f) { const x = (f.t / n) * W; ctx.fillStyle = '#ffffff'; ctx.fillRect(x - .75, 0, 1.5, H); }
  }

  /* ------------------------------------------------------------- reprodução */
  function stopObs() { O.playing = false; clearInterval(O.timer); O.timer = null; }
  function playObs() {
    if (O.playing) { stopObs(); refresh(true); return; }
    if (!O.live && O.fi >= frames().length - 1) O.fi = 0;
    O.playing = true;
    O.timer = setInterval(tickObs, 420 / O.speed);
    refresh(true);
  }
  async function tickObs() {
    if (O.live) {
      if (O.fi < frames().length - 1) { O.fi++; refresh(); return; }
      if (run().concluida) { stopObs(); refresh(true); return; }
      if (O.liveBusy) return;
      await liveStep(Math.max(1, O.speed));
      if (O.fi < frames().length - 1) O.fi++;
      refresh();
      return;
    }
    if (O.fi >= frames().length - 1) { stopObs(); refresh(true); return; }
    O.fi++; refresh();
  }
  function seek(fi) { O.fi = Math.max(0, Math.min(frames().length - 1, fi)); refresh(); }
  function seekTick(t) { const fr = frames(); let k = fr.findIndex(f => f.t >= t); if (k < 0) k = fr.length - 1; seek(k); }

  /* ------------------------------------------------------------- ao vivo */
  async function api(path, body) {
    const res = await fetch(path, body ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) } : {});
    const data = await res.json();
    if (!res.ok) throw new Error(data.erro || ('HTTP ' + res.status));
    return data;
  }
  async function detectLive() {
    if (!/^https?:$/.test(location.protocol)) return;
    try {
      const d = await api('/api/ping');
      if (d.ok && d.contrato === 'genesis-replay') {
        O.live = 'disponivel';
        try { O.catalog = (await api('/api/cenarios')).cenarios; } catch { /* catálogo embutido */ }
        updateTopbar(); if (page === 'world') render();
      }
    } catch { /* sem servidor: só replays */ }
  }
  async function liveNew(cfg) {
    O.liveBusy = true; O.liveError = null; refresh(true);
    try {
      const d = await api('/api/sim/nova', cfg);
      d.concluida = !!d.concluida;
      RUNS['ao-vivo'] = d; O.key = 'ao-vivo'; O.fi = 0; O.sel = null; O.selBuilding = null; O.live = true;
    } catch (e) { O.liveError = e.message; notify('Motor: ' + e.message); }
    O.liveBusy = false; render();
  }
  async function liveStep(n) {
    O.liveBusy = true;
    try {
      const d = await api('/api/sim/passo', { n });
      const r = RUNS['ao-vivo'];
      r.frames.push(...d.frames); r.eventos.push(...d.eventos);
      r.leis = d.leis; r.lembrancas = d.lembrancas; r.marcos = d.marcos; r.concluida = d.concluida;
      if (d.resumo) r.resumo = d.resumo;
    } catch (e) { O.liveError = e.message; stopObs(); notify('Motor: ' + e.message); }
    O.liveBusy = false;
  }
  function updateTopbar() {
    const t = document.querySelector('.topright .tag');
    if (t) t.textContent = O.live ? 'MOTOR CONECTADO · 127.0.0.1' : (Object.keys(RUNS).length ? 'REPLAY REAL DO MOTOR' : 'MODO DEMONSTRAÇÃO');
    const foot = document.querySelector('.rail-bottom');
    if (foot) foot.innerHTML = '<span class="status-dot"></span>' + (O.live ? 'Motor conectado' : 'Replays do motor') + '<br><span style="font-size:10px">V0.3 / OBSERVATÓRIO</span>';
  }

  /* ---------------------------------------------------------------- páginas */
  const pct = v => Math.round((Number(v) || 0) * 100);
  const meter = (n, v, col) => '<div class="meter-row"><span>' + n + '</span><b>' + pct(v) + '%</b></div><div class="meter"><b style="width:' + pct(v) + '%' + (col ? ';background:' + col : '') + '"></b></div>';
  const statusTag = st => '<span class="obs-st" style="--c:' + STATUS_COLOR[st] + '">' + STATUS[st] + '</span>';
  function runPicker() {
    const keys = Object.keys(RUNS);
    if (!keys.length) return '';
    return '<select id="obsRun" aria-label="Execução">' + keys.map(k => { const r = RUNS[k]; return '<option value="' + esc(k) + '" ' + (k === O.key ? 'selected' : '') + '>' + esc((k === 'ao-vivo' ? 'Ao vivo · ' : 'Replay · ') + runLabel(r) + ' · semente ' + r.meta.semente) + '</option>'; }).join('') + '</select>';
  }
  const CAT = () => O.catalog || window.GENESIS_CATALOGO || [];
  const catOf = id => CAT().find(c => c.id === id) || null;
  function liveForm() {
    if (!O.live) return '<div class="notice">Para rodar o motor a partir daqui, abra pelo servidor local: <code>python -m genesis.serve</code> e acesse <code>http://127.0.0.1:8765/</code>. Sem servidor, o Observatório reproduz execuções reais gravadas.</div>';
    const brain = config.brain === 'mock' ? 'mock' : 'ollama:' + config.model;
    const cats = CAT().length ? CAT() : [{ id: 'surto', nome: 'Surto', variantes: ['zombie_visible', 'control_no_symptoms'], variantes_ajuda: {}, variante_padrao: 'zombie_visible', params: {}, params_ajuda: {}, turnos: 432 }];
    const cur = catOf(O.liveCen) || cats[0]; O.liveCen = cur.id;
    const varSel = O.liveVar && cur.variantes.includes(O.liveVar) ? O.liveVar : cur.variante_padrao;
    const params = Object.keys(cur.params || {});
    return '<div class="obs-live"><div class="form-grid">' +
      '<div class="field"><label for="lvCen">Cenário</label><select id="lvCen">' + cats.map(c => '<option value="' + esc(c.id) + '" ' + (c.id === cur.id ? 'selected' : '') + '>' + esc(c.nome) + '</option>').join('') + '</select></div>' +
      '<div class="field"><label for="lvVar">Variante</label><select id="lvVar">' + cur.variantes.map(v => '<option value="' + esc(v) + '" ' + (v === varSel ? 'selected' : '') + ' title="' + esc((cur.variantes_ajuda || {})[v] || '') + '">' + esc(v) + '</option>').join('') + '</select></div>' +
      '<div class="field"><label for="lvSeed">Semente</label><input id="lvSeed" type="number" min="0" value="' + esc(config.seed) + '"></div>' +
      '<div class="field"><label for="lvPop">Habitantes</label><input id="lvPop" type="number" min="1" max="300" value="' + esc(config.population) + '"></div>' +
      '<div class="field"><label for="lvTicks">Turnos</label><input id="lvTicks" type="number" min="1" max="4320" placeholder="' + esc(cur.turnos) + ' (padrão)"></div>' +
      '<div class="field"><label for="lvBrain">Cérebro</label><select id="lvBrain"><option value="mock">Mock (regras)</option><option value="ollama:' + esc(config.model) + '" ' + (brain !== 'mock' ? 'selected' : '') + '>Ollama · ' + esc(config.model) + '</option></select></div>' +
      '</div>' +
      '<p class="muted" style="font-size:12px;margin:8px 0">' + esc(cur.descricao || '') + ((cur.variantes_ajuda || {})[varSel] ? ' <b>Variante:</b> ' + esc(cur.variantes_ajuda[varSel]) : '') + '</p>' +
      (params.length ? '<details class="obs-params"><summary>Parâmetros do mundo (' + params.length + ') — deixe em branco para usar o padrão</summary><div class="form-grid">' +
        params.map(k => '<div class="field"><label for="lvP_' + esc(k) + '" title="' + esc((cur.params_ajuda || {})[k] || '') + '">' + esc(k) + '</label><input id="lvP_' + esc(k) + '" data-param="' + esc(k) + '" placeholder="' + esc(String(cur.params[k])) + '" title="' + esc((cur.params_ajuda || {})[k] || '') + '"></div>').join('') +
        '</div></details>' : '') +
      '<button class="btn primary" data-obs="liveNew" ' + (O.liveBusy ? 'disabled' : '') + '>' + icon('play') + (O.liveBusy ? 'Iniciando…' : 'Nova simulação no motor') + '</button>' +
      (O.liveError ? '<div class="notice" style="border-color:var(--red)">' + esc(O.liveError) + '</div>' : '') + '</div>';
  }
  function inspectorHTML() {
    const r = run(), f = frameNow();
    if (!r || !f) return '<h3>Inspetor</h3><p class="muted">Sem dados.</p>';
    if (O.selBuilding) {
      const bi = buildings().findIndex(b => b.id === O.selBuilding), b = buildings()[bi], st = f.portas[bi];
      const occ = f.p.map((row, i) => [row, i]).filter(([row]) => { const q = buildingAt(row[0], row[1]); return q && q.id === b.id; });
      const laws = r.leis.filter(l => l.predio === b.nome && l.tick <= f.t);
      return '<div class="row between"><h3>' + esc(b.nome) + '</h3>' + tag(b.tipo) + '</div>' +
        '<div class="entry"><span>Porta</span><b>' + (st[2] ? 'arrombada' : st[0] ? 'trancada' : 'aberta') + (st[1] ? ' · ' + st[1] + ' barricada(s)' : '') + '</b></div>' +
        '<div class="kicker" style="margin-top:12px">Ocupantes agora (' + occ.length + ')</div>' +
        (occ.length ? occ.map(([row, i]) => '<button class="obs-person" data-obs-person="' + esc(people()[i].id) + '"><span>' + esc(nameOf(people()[i].id)) + '</span>' + statusTag(row[2]) + '</button>').join('') : '<p class="muted">Vazio.</p>') +
        '<div class="kicker" style="margin-top:12px">Regras propostas aqui (' + laws.length + ')</div>' +
        (laws.slice(-4).reverse().map(l => '<div class="obs-law"><b>' + esc(l.texto) + '</b><small>' + esc(l.autor) + ' · ' + esc(l.procedimento) + ' · ' + (l.tick + 6 > f.t && l.resultado !== 'adotada' ? 'em votação' : esc(l.resultado)) + '</small></div>').join('') || '<p class="muted">Nenhuma até agora.</p>');
    }
    const i = O.sel != null ? personIdx(O.sel) : -1;
    if (i < 0 && isSoc(r)) return '<h3>Inspetor</h3><p class="muted">Clique num habitante na rua ou no contador de um prédio para ver quem está dentro.</p><div class="obs-legend"><span><i style="background:#9ae4cd"></i>saudável</span><span><i style="background:#e2bf85"></i>fraco</span><span><i style="background:#e78e82"></i>com fome</span><span><i style="background:#7b8790"></i>morto</span>' + (r.mapa.portoes && r.mapa.portoes.length ? '<span><i style="background:#e2bf85"></i>portão fechado</span><span><i style="background:#9ae4cd"></i>portão aberto</span>' : '') + '</div><p class="muted" style="font-size:12px">Visão de observador: você vê os números reais da cidade. Os habitantes só sabem o que viram, ouviram ou leram nas notícias.</p>' + indicatorsTable();
    if (i < 0) return '<h3>Inspetor</h3><p class="muted">Clique num habitante na rua ou no contador de um prédio para ver quem está dentro.</p><div class="obs-legend">' + STATUS.slice(0, 4).map((s, k) => '<span><i style="background:' + STATUS_COLOR[k] + '"></i>' + s + '</span>').join('') + '<span><i style="background:#95c4eb"></i>porta trancada</span><span><i style="background:#e2bf85"></i>barricadas</span></div><p class="muted" style="font-size:12px">Visão de observador: você vê o estado real (inclusive infectados). Os habitantes só sabem o que perceberam.</p>';
    const p = people()[i], row = f.p[i], b = buildingAt(row[0], row[1]);
    const mems = (r.lembrancas[p.id] || []).filter(m => m.t <= f.t).slice(-5).reverse();
    return '<div class="row between"><h3>Habitante</h3>' + statusTag(row[2]) + '</div><div class="person-card"><div class="avatar">' + esc(p.nome.slice(0, 1)) + '</div><div><h2>' + esc(p.forasteiro ? 'Forasteiro' : p.nome) + '</h2><small>' + (p.forasteiro ? esc(p.aparencia) : p.idade + ' anos · ' + esc(p.profissao)) + '</small></div></div>' +
      '<div class="entry"><span>Onde</span><b>' + esc(b ? b.nome : 'na rua (' + row[0] + ', ' + row[1] + ')') + '</b></div>' +
      (p.forasteiro ? '' : isSoc(r) ? resourcesHTML(i) : meter('Percepção de perigo', row[4], row[4] >= .6 ? 'var(--red)' : 'var(--amber)')) +
      (row[5] ? '<div class="obs-thought"><div class="kicker">Ação · ' + esc(row[5]) + (row[7] ? '' : ' · rejeitada') + '</div>' + (row[6] ? '<p>“' + esc(row[6]) + '”</p>' : '') + (row[8] ? '<small>' + esc(row[8]) + '</small>' : '') + '</div>' : '') +
      (mems.length ? '<div class="kicker" style="margin-top:10px">Lembranças recentes</div>' + mems.map(m => '<div class="obs-mem"><small>' + clockText(m.t) + ' · ' + esc(m.tipo) + '</small>' + esc(m.texto) + '</div>').join('') : '') +
      '<div class="row" style="margin-top:12px"><button class="btn ghost" data-obs="sheet">' + icon('arrow') + 'Ficha completa</button><button class="btn ghost" data-obs="unselect">Fechar</button></div>';
  }
  function indicatorsTable() {
    const f = frameNow(); if (!f || !f.ind) return '';
    return '<div class="kicker" style="margin-top:12px">Indicadores agora</div>' + Object.entries(f.ind).map(([k, v]) => '<div class="entry"><span>' + esc(indLabel(k)) + '</span><b>' + fmtNum(v) + '</b></div>').join('');
  }
  function resourcesHTML(i) {
    const c = extra(i, 'comida'), d = extra(i, 'dinheiro'), sa = extra(i, 'saude');
    let h = '';
    if (c != null) h += '<div class="entry"><span>Comida</span><b>' + fmtNum(c) + ' rações</b></div>';
    if (d != null) h += '<div class="entry"><span>Dinheiro</span><b>' + brl(d) + '</b></div>';
    if (sa != null) h += meter('Saúde', sa, sa < .5 ? 'var(--red)' : sa < .85 ? 'var(--amber)' : null);
    const p = people()[i]; if (p && p.distrito) h += '<div class="entry"><span>Distrito</span><b>' + esc(p.distrito) + '</b></div>';
    return h;
  }
  function timelineHTML() {
    const f = frameNow(); if (!f) return '';
    let ev = eventsUntil(f.t);
    if (O.filter !== 'todos') ev = ev.filter(e => (EVENT_KIND[e.tipo] || ['', ''])[1] === O.filter);
    ev = ev.slice(-40).reverse();
    const filt = (isSoc(run()) ? [['todos', 'Tudo'], ['bad', 'Conflitos'], ['warn', 'Notícias'], ['ok', 'Cooperação'], ['law', 'Leis e projetos']] : [['todos', 'Tudo'], ['bad', 'Ataques'], ['warn', 'Alertas'], ['ok', 'Abrigo'], ['law', 'Leis']]).map(x => '<button class="chip ' + (O.filter === x[0] ? 'on' : '') + '" data-obs-filter="' + x[0] + '">' + x[1] + '</button>').join('');
    return '<div class="row between"><h3>Linha do tempo</h3><small class="muted">' + eventsUntil(f.t).length + ' eventos</small></div><div class="chips">' + filt + '</div><div class="obs-feed">' +
      (ev.length ? ev.map(e => { const k = EVENT_KIND[e.tipo] || [e.tipo, '']; return '<button class="obs-ev ' + k[1] + '" data-obs-tick="' + e.t + '"' + (e.ator ? ' data-obs-actor="' + esc(e.ator) + '"' : '') + '><small>' + clockText(e.t) + ' · ' + esc(k[0]) + '</small><span>' + esc(e.texto) + '</span></button>'; }).join('') : '<p class="muted">Nada registrado ainda.</p>') + '</div>';
  }
  function statsHTML() {
    const f = frameNow(); if (!f) return '';
    const c = f.censo, r = run();
    if (isSoc(r)) {
      const ind = f.ind || {};
      return '<div class="stats obs-stats">' +
        stat('Relógio', '<b id="obsClock">' + clockText(f.t) + '</b>', 'Turno <b id="obsTick">' + f.t + '</b> / ' + r.meta.turnos) +
        stat('Vivos', '<b id="obsHum">' + c.human + '</b>', '<b id="obsDead">' + (c.dead + c.destroyed) + '</b> mortos · <b id="obsLaws">' + r.leis.filter(l => l.tick <= f.t).length + '</b> leis') +
        uni(r).indicadores_destaque.slice(0, 3).map((k, ci) => stat(indLabel(k), '<b data-ind="' + esc(k) + '" style="color:' + IND_COLORS[ci] + '">' + fmtNum(ind[k]) + '</b>', 'linha ' + (ci + 1) + ' do gráfico')).join('') + '</div>';
    }
    return '<div class="stats obs-stats">' +
      stat('Relógio', '<b id="obsClock">' + clockText(f.t) + '</b>', 'Turno <b id="obsTick">' + f.t + '</b> / ' + r.meta.turnos) +
      stat('Humanos', '<b id="obsHum">' + c.human + '</b>', '<b id="obsShel">' + c.abrigados + '</b> abrigados') +
      stat('Infectados', '<b id="obsInc">' + c.incubating + '</b>', 'ocultos aos habitantes') +
      stat('Atacantes', '<b id="obsZom">' + c.zombie + '</b>', '<b id="obsDead">' + (c.dead + c.destroyed) + '</b> mortos') +
      stat('Leis', '<b id="obsLaws">' + r.leis.filter(l => l.tick <= f.t).length + '</b>', 'propostas até agora') + '</div>';
  }
  function framesNote() { const r = run(); return frames().length + ' quadros gravados' + (O.key === 'ao-vivo' && !r.concluida ? ' · gerando…' : ''); }
  function obsWorld() {
    const r = run();
    const src = O.key === 'ao-vivo' ? tag('AO VIVO · MOTOR', 'ready') : r ? tag('REPLAY REAL · ' + r.meta.cerebro.toUpperCase(), 'ready') : tag('SEM DADOS', 'pending');
    if (!r) return head('Observação / universo', 'Observatório', 'Nenhuma execução carregada.', src) + liveForm();
    return head('Observação / universo', 'Observatório', esc(runLabel(r)) + ' · semente ' + r.meta.semente + ' · ' + r.pessoas.filter(p => !p.forasteiro).length + ' habitantes · cada turno = ' + turnText(r) + '.' + (isSoc(r) && uni(r).variante_ajuda ? ' ' + esc(uni(r).variante_ajuda) + '.' : ''), '<div class="row">' + runPicker() + src + '</div>') +
      (isSoc(r) && uni(r).mundo && uni(r).mundo.length ? '<div class="notice obs-world">' + uni(r).mundo.map(esc).join('<br>') + '</div>' : '') +
      statsHTML() +
      '<div class="obs-grid"><section class="panel obs-main"><div class="viewport obs-view" id="obsView"><canvas id="obsCanvas" tabindex="0" aria-label="Cidade renderizada no Blender com os habitantes da execução"></canvas>' +
      '<div class="map-tools"><button class="btn" data-obs="zoomIn" title="Aproximar">+</button><button class="btn" data-obs="zoomOut" title="Afastar">−</button><button class="btn" data-obs="fit">Enquadrar</button><button class="btn" data-obs="labels">' + (O.labels ? 'Ocultar nomes' : 'Ver nomes') + '</button><button class="btn" data-obs="night">' + (O.night === 'auto' ? 'Luz: automática' : O.night === 'dia' ? 'Luz: dia' : 'Luz: noite') + '</button></div>' +
      '<div class="overlay">' + tag(ART ? 'ARTE BLENDER · MAPA DO MOTOR' : 'MAPA SIMPLIFICADO') + '</div></div>' +
      '<div class="timebar"><div class="row between"><div class="row"><button class="btn primary" data-obs="play" id="obsPlay">' + icon(O.playing ? 'pause' : 'play') + (O.playing ? 'Pausar' : 'Reproduzir') + '</button><button class="btn ghost" data-obs="back" title="Turno anterior">−1</button><button class="btn ghost" data-obs="step">' + icon('step') + 'Turno</button><button class="btn ghost" data-obs="reset">' + icon('reset') + 'Início</button></div><div class="row">' + [1, 2, 5, 12].map(n => '<button class="btn ' + (O.speed === n ? 'active' : '') + '" data-obs-speed="' + n + '">' + n + '×</button>').join('') + '</div></div>' +
      '<input aria-label="Linha do tempo" id="obsTimeline" type="range" min="0" max="' + Math.max(0, frames().length - 1) + '" value="' + O.fi + '">' +
      '<canvas id="censusCanvas" class="census" aria-label="Censo ao longo do tempo"></canvas><div class="row between"><small class="obs-key">' + (isSoc(r) ? '<i style="background:#5fae98"></i>vivos <i style="background:#5d6870"></i>mortos ' + uni(r).indicadores_destaque.slice(0, 4).map((k, ci) => '<i style="background:' + IND_COLORS[ci] + ';height:2px"></i>' + esc(indLabel(k))).join(' ') + ' <span class="muted">(cada linha na sua escala)</span>' : '<i style="background:#5fae98"></i>humanos <i style="background:#c9a46a"></i>infectados <i style="background:#c8695f"></i>atacantes <i style="background:#5d6870"></i>mortos <i style="background:#95c4eb;height:2px"></i>abrigados') + '</small><button type="button" class="btn ghost" data-obs="salvarCenso">Salvar censo em PNG</button><small id="obsFrames">' + framesNote() + '</small></div></div></section>' +
      '<aside class="inspector"><section class="panel pad" id="obsInspector">' + inspectorHTML() + '</section><section class="panel pad" id="obsTimelineBox">' + timelineHTML() + '</section></aside></div>' +
      '<section class="panel pad" style="margin-top:14px"><div class="row between"><h3>Motor local</h3>' + tag(O.live ? 'CONECTADO' : 'SÓ REPLAY', O.live ? 'ready' : 'pending') + '</div>' + liveForm() + '</section>';
  }

  function obsAgents() {
    const r = run();
    if (!r) return head('Cognição / habitantes', 'Agentes', 'Nenhuma execução carregada.');
    const f = frameNow(); const list = people();
    if (O.sel == null) O.sel = list[0].id;
    const i = personIdx(O.sel), p = list[i], row = f.p[i];
    const evs = r.eventos.filter(e => e.ator === p.id && e.t <= f.t).slice(-12).reverse();
    const mems = (r.lembrancas[p.id] || []).filter(m => m.t <= f.t).reverse();
    const authored = r.leis.filter(l => l.autor === p.nome && !p.forasteiro);
    const voted = r.leis.filter(l => l.votos && l.votos[p.nome] && l.autor !== p.nome);
    const ms = (r.marcos || {})[p.id] || {};
    const msLabel = { t_contact: 'Viu o atacante', t_notice: 'Percebeu algo errado', t_belief: 'Acreditou no perigo', t_warn: 'Avisou alguém', t_precaution: 'Tomou precaução', t_first_label: 'Usou "zumbi"' };
    return head('Cognição / habitantes', 'Agentes', 'Identidade, traços, decisões e lembranças vindas do motor, no instante ' + clockText(f.t) + ' (mude o instante no Observatório).', '<div class="row">' + runPicker() + '</div>') +
      '<div class="obs-agents"><section class="panel obs-roster">' + list.map((q, k) => '<button class="obs-person ' + (q.id === O.sel ? 'on' : '') + '" data-obs-person="' + esc(q.id) + '"><span>' + esc(q.forasteiro ? 'Forasteiro' : q.nome) + '<small>' + (q.forasteiro ? 'origem do surto' : esc(q.profissao) + (q.distrito ? ' · ' + esc(q.distrito) : '')) + '</small></span>' + statusTag(f.p[k][2]) + '</button>').join('') + '</section>' +
      '<div class="obs-sheet"><section class="panel pad"><div class="person-card"><div class="avatar">' + esc(p.nome.slice(0, 1)) + '</div><div><h2>' + esc(p.forasteiro ? 'Forasteiro' : p.nome) + '</h2><small>' + (p.forasteiro ? '' : p.idade + ' anos · ' + esc(p.profissao) + ' · ') + esc(p.aparencia) + '</small></div><div style="margin-left:auto">' + statusTag(row[2]) + '</div></div>' +
      '<div class="twocol"><div>' + Object.entries(p.tracos || {}).map(([k, v]) => meter(k[0].toUpperCase() + k.slice(1), v)).join('') + '</div><div>' +
      '<div class="entry"><span>Casa</span><b>' + esc(p.casa || '—') + '</b></div><div class="entry"><span>Trabalho</span><b>' + esc(p.trabalho || '—') + '</b></div>' +
      (p.forasteiro || isSoc(r) ? '' : meter('Percepção de perigo agora', row[4], row[4] >= .6 ? 'var(--red)' : 'var(--amber)')) +
      (row[5] ? '<div class="obs-thought"><div class="kicker">Última ação · ' + esc(row[5]) + '</div>' + (row[6] ? '<p>“' + esc(row[6]) + '”</p>' : '') + (row[8] ? '<small>' + esc(row[8]) + '</small>' : '') + '</div>' : '') +
      '</div></div></section>' +
      '<div class="twocol" style="margin-top:14px"><section class="panel pad">' + (isSoc(r) ? '<h3>Recursos agora</h3><div class="muteline"></div>' + resourcesHTML(i) : '<h3>Marcos</h3><div class="muteline"></div>' + Object.entries(msLabel).map(([k, n]) => '<div class="entry"><span>' + n + '</span><b>' + (ms[k] == null ? '—' : (ms[k] <= f.t ? clockText(ms[k]) : '<span class="muted">' + clockText(ms[k]) + ' (futuro)</span>')) + '</b></div>').join('')) +
      '<h3 style="margin-top:16px">Leis</h3><div class="muteline"></div>' + (authored.length ? authored.map(l => '<div class="obs-law"><b>' + esc(l.texto) + '</b><small>autor · ' + esc(l.predio) + ' · ' + esc(l.resultado) + '</small></div>').join('') : '<p class="muted">Não propôs regras.</p>') +
      (voted.length ? '<p class="muted" style="font-size:12px">Votou em ' + voted.length + ' proposta(s) de outros.</p>' : '') + '</section>' +
      '<section class="panel pad"><h3>Lembranças (' + mems.length + ')</h3><div class="muteline"></div>' + (mems.length ? mems.map(m => '<div class="obs-mem"><small>' + clockText(m.t) + ' · ' + esc(m.tipo) + (m.fonte ? ' · ' + esc(m.fonte) : '') + '</small>' + esc(m.texto) + '</div>').join('') : '<p class="muted">Nada lembrado até este instante.</p>') +
      '<h3 style="margin-top:16px">Ações registradas</h3><div class="muteline"></div>' + (evs.length ? evs.map(e => '<div class="obs-mem"><small>' + clockText(e.t) + '</small>' + esc(e.texto) + '</div>').join('') : '<p class="muted">Nenhuma ação relevante.</p>') + '</section></div></div></div>' +
      '<p class="muted" style="font-size:12px;margin-top:10px">As lembranças exibidas são as mais recentes que o motor exportou para cada habitante.</p>';
  }

  function fmtT(r, v) { return v == null ? '—' : clockText(Math.round(v)); }
  function obsResults() {
    const keys = Object.keys(RUNS).filter(k => RUNS[k].resumo);
    const label = { t_contact: 'Viu o atacante', t_notice: 'Percebeu algo errado', t_belief: 'Acreditou no perigo (≥0,6)', t_warn: 'Avisou alguém', t_precaution: 'Tomou precaução', t_first_label: 'Usou a palavra "zumbi"' };
    const head0 = head('Evidências / análise', 'Resultados', 'Tudo calculado a partir do registro de eventos do motor, nunca pela interface.');
    const tabs = '<div class="row" style="margin-bottom:15px">' + [['mock', 'Execuções reais'], ['cenarios', 'Simulações disponíveis'], ['estudo', 'Estudo 10 sementes'], ['leis', 'Leis e votos'], ['llm', 'LLM local']].map(t => '<button class="btn ' + (resultTab === t[0] ? 'active' : '') + '" data-result="' + t[0] + '">' + t[1] + '</button>').join('') + '</div>';
    if (resultTab === 'estudo') {
      const rows = [['Percebeu algo errado (mediana)', 'D1 23:50', 'D2 00:50'], ['Acreditou no perigo', 'D2 01:30', 'D2 03:10'], ['Avisou alguém', 'D2 00:40', 'D2 03:40'], ['Tomou precaução', 'D2 03:30', 'D2 05:50'], ['Mordidas', '2,0', '4,5'], ['Vivos no fim (inclui mordidos)', '28,5', '25,5'], ['Viraram atacantes', '1,5', '3,0'], ['Abrigados no fim', '10,5', '10,0'], ['Leis propostas', '25,5', '27,0'], ['Leis adotadas', '11,5', '13,5']];
      return head0 + tabs + '<section class="panel"><div class="pad row between"><div><h2>Surto · estudo pareado</h2><p class="muted">10 sementes × 2 condições, 30 habitantes, 432 turnos, cérebro mock (medianas).</p></div>' + tag('MOTOR CORRIGIDO · MOCK', 'ready') + '</div><table class="data-table"><thead><tr><th>Indicador</th><th>Fenótipo visível</th><th>Aparência de doente</th></tr></thead><tbody>' + rows.map(r => '<tr>' + r.map(x => '<td>' + x + '</td>').join('') + '</tr>').join('') + '</tbody></table><div class="pad"><small>Fonte: <code>python -m genesis.experimento</code> → resultados/experimento_mock_10sementes.md. Cérebro de regras: mostra o comportamento do motor, não de uma IA.</small></div></section>';
    }
    if (resultTab === 'cenarios') {
      const cats = CAT();
      if (!cats.length) return head0 + tabs + '<div class="notice">Catálogo não carregado (gere com <code>python -m genesis.cenarios --js studio/data/catalogo.js</code>).</div>';
      return head0 + tabs + '<div class="notice">Cada cenário é um universo com as mesmas regras de percepção e liberdade de ação; as variantes mudam só o que está sendo testado (controle × tratamento). Rode muitas vezes com <code>python -m genesis.lote</code>. Novos cenários sem código: um arquivo JSON em <code>cenarios/</code>.</div>' +
        '<div class="obs-cats">' + cats.map(c => '<section class="panel pad"><div class="row between"><h3>' + esc(c.nome) + '</h3>' + tag(c.origem && c.origem !== 'embutido' ? 'JSON · ' + c.origem : (c.categoria || '').toUpperCase(), c.origem && c.origem !== 'embutido' ? 'pending' : 'ready') + '</div>' +
          '<p class="muted">' + esc(c.descricao) + '</p>' +
          '<div class="kicker">Variantes</div>' + c.variantes.map(v => '<div class="entry"><span><code>' + esc(v) + '</code>' + (v === c.variante_padrao ? ' · padrão' : '') + '</span><b style="font-weight:400">' + esc((c.variantes_ajuda || {})[v] || '') + '</b></div>').join('') +
          '<div class="kicker" style="margin-top:8px">Cada turno = ' + (c.minutos_por_turno >= 1440 ? (c.minutos_por_turno / 1440) + ' dia(s)' : c.minutos_por_turno + ' min') + ' · ' + c.turnos + ' turnos · ' + Object.keys(c.params || {}).length + ' parâmetros</div>' +
          '<pre class="obs-cmd">python -m genesis.lote --cenarios ' + esc(c.id) + ' --sementes 10</pre></section>').join('') + '</div>';
    }
    if (resultTab === 'leis') {
      const r = run(); if (!r) return head0 + tabs;
      return head0 + tabs + '<div class="row" style="margin-bottom:10px">' + runPicker() + '</div><section class="panel"><table class="data-table"><thead><tr><th>Id</th><th>Quando</th><th>Onde</th><th>Regra</th><th>Autor</th><th>Procedimento</th><th>Votos</th><th>Resultado</th></tr></thead><tbody>' +
        r.leis.map(l => { const v = Object.values(l.votos || {}); const yes = v.filter(x => String(x).startsWith('sim')).length; return '<tr><td>' + esc(l.id) + '</td><td>' + clockText(l.tick) + '</td><td>' + esc(l.predio) + '</td><td>' + esc(l.texto) + '</td><td>' + esc(l.autor) + '</td><td>' + esc(l.procedimento) + '</td><td title="' + esc(Object.entries(l.votos || {}).map(([a, b]) => a + ': ' + b).join(', ')) + '">' + yes + ' sim · ' + (v.length - yes) + ' não' + (l.elegiveis ? ' / ' + l.elegiveis : '') + '</td><td>' + tag(l.resultado, l.resultado === 'adotada' ? 'ready' : 'pending') + '</td></tr>'; }).join('') + '</tbody></table></section>';
    }
    if (resultTab === 'llm') {
      const st = keys.map(k => RUNS[k].resumo.llm).find(x => x && x.chamadas);
      return head0 + tabs + panel('Benchmark generativo', st ? Object.entries(st).map(([k, v]) => '<div class="entry"><span>' + esc(k) + '</span><b>' + esc(typeof v === 'object' ? JSON.stringify(v) : v) + '</b></div>').join('') : '<div class="empty">Nenhuma execução com LLM ainda. Este passo depende da RTX 5060 (veja PROXIMO_PASSO.md).</div>' + ['JSON válido', 'Ações aceitas', 'Falhas de transporte', 'Tokens/s', 'Latência'].map(n => '<div class="entry"><span>' + n + '</span><b>—</b></div>').join(''));
    }
    if (!keys.length) return head0 + tabs + '<div class="notice">Nenhuma execução carregada.</div>';
    const socCols = keys.map(k => RUNS[k]).filter(isSoc);
    let socHTML = '';
    if (socCols.length) {
      const indKeys = [...new Set(socCols.flatMap(r => uni(r).indicadores_destaque))];
      const fin = r => (r.resumo.indicadores_finais || (r.frames.at(-1) || {}).ind || {});
      const rowsS = [['Vivos / mortos no fim', r => { const c = r.resumo.censo_final || {}; return (c.human ?? '—') + ' / ' + ((c.dead ?? 0) + (c.destroyed ?? 0)); }],
        ...indKeys.map(k => [indLabel(k), r => fmtNum(fin(r)[k])]),
        ['Mortes por causa', r => esc(Object.entries(r.resumo.mortes_por_causa || {}).map(([a, b]) => a + ': ' + b).join(' · ') || '—')],
        ['Roubos / doações', r => (r.resumo.roubos ?? 0) + ' / ' + (r.resumo.doacoes ?? 0)],
        ['Projetos iniciados / concluídos', r => (r.resumo.projetos_iniciados ?? 0) + ' / ' + (r.resumo.projetos_concluidos ?? 0)],
        ['Ações livres', r => r.resumo.acoes_livres ?? 0],
        ['Regras propostas / adotadas', r => r.leis.length + ' / ' + r.leis.filter(l => l.resultado === 'adotada').length]];
      socHTML = '<section class="panel" style="margin-bottom:14px"><div class="pad"><h2>Cenários de sociedade</h2><p class="muted">Indicadores no fim de cada execução gravada. Para conclusões, rode várias sementes com <code>genesis.lote</code>.</p></div><table class="data-table"><thead><tr><th>Indicador</th>' + socCols.map(r => '<th>' + esc(uni(r).nome) + '<br><small class="muted">' + esc(uni(r).variante) + ' · semente ' + r.meta.semente + ' · ' + esc(r.meta.cerebro) + '</small></th>').join('') + '</tr></thead><tbody>' +
        rowsS.map(([n, fn]) => '<tr><td>' + n + '</td>' + socCols.map(r => '<td>' + fn(r) + '</td>').join('') + '</tr>').join('') + '</tbody></table></section>';
    }
    const cols = keys.map(k => RUNS[k]).filter(r => !isSoc(r));
    if (!cols.length) return head0 + tabs + socHTML;
    const cell = (r, key) => { const v = r.resumo[key]; return v && v.n ? fmtT(r, v.mediana) + ' <small class="muted">(' + v.n + ')</small>' : '—'; };
    return head0 + tabs + socHTML + '<section class="panel"><div class="pad"><h2>Surto · comparação entre execuções</h2><p class="muted">Mediana do momento em que cada habitante chegou ao marco (entre parênteses, quantos chegaram).</p></div><table class="data-table"><thead><tr><th>Indicador</th>' + cols.map(r => '<th>' + esc(RUN_LABEL[r.meta.condicao] || r.meta.condicao) + '<br><small class="muted">semente ' + r.meta.semente + ' · ' + esc(r.meta.cerebro) + '</small></th>').join('') + '</tr></thead><tbody>' +
      Object.entries(label).map(([k, n]) => '<tr><td>' + n + '</td>' + cols.map(r => '<td>' + cell(r, k) + '</td>').join('') + '</tr>').join('') +
      '<tr><td>Mordidas</td>' + cols.map(r => '<td>' + r.resumo.mordidas + '</td>').join('') + '</tr>' +
      '<tr><td>Censo final</td>' + cols.map(r => { const c = r.resumo.censo_final || (r.frames.at(-1) || {}).censo || {}; return '<td>' + (c.human ?? '—') + ' humanos · ' + (c.incubating ?? 0) + ' infectados · ' + (c.zombie ?? 0) + ' atacantes · ' + ((c.dead ?? 0) + (c.destroyed ?? 0)) + ' mortos</td>'; }).join('') + '</tr>' +
      '<tr><td>Regras propostas / adotadas</td>' + cols.map(r => '<td>' + r.leis.length + ' / ' + r.leis.filter(l => l.resultado === 'adotada').length + '</td>').join('') + '</tr>' +
      '<tr><td>Ações rejeitadas pelo motor</td>' + cols.map(r => '<td>' + Object.values(r.resumo.rejeitadas || {}).reduce((a, b) => a + b, 0) + '</td>').join('') + '</tr>' +
      '<tr><td>Origem das decisões</td>' + cols.map(r => '<td><small>' + esc(Object.entries(r.resumo.origem_decisoes || {}).map(([a, b]) => a + ': ' + b).join(' · ')) + '</small></td>').join('') + '</tr>' +
      '</tbody></table><div class="pad"><small>Uma semente é um caso, não uma conclusão. Use a aba “Estudo 10 sementes” para medianas.</small></div></section>';
  }

  /* --------------------------------------------------------------- refresh */
  function refresh(full) {
    if (page !== 'world') { if (full) render(); return; }
    if (full) { render(); return; }
    const f = frameNow(); if (!f) return;
    const set = (id, v) => { const e = document.getElementById(id); if (e) e.textContent = v; };
    set('obsClock', clockText(f.t)); set('obsTick', f.t); set('obsHum', f.censo.human); set('obsShel', f.censo.abrigados);
    set('obsInc', f.censo.incubating); set('obsZom', f.censo.zombie); set('obsDead', f.censo.dead + f.censo.destroyed);
    set('obsLaws', run().leis.filter(l => l.tick <= f.t).length); set('obsFrames', framesNote());
    document.querySelectorAll('[data-ind]').forEach(el => { el.textContent = fmtNum((f.ind || {})[el.dataset.ind]); });
    const tl = document.getElementById('obsTimeline'); if (tl) { tl.max = Math.max(0, frames().length - 1); tl.value = O.fi; }
    const ins = document.getElementById('obsInspector'); if (ins) ins.innerHTML = inspectorHTML();
    const box = document.getElementById('obsTimelineBox'); if (box) { const sc = box.querySelector('.obs-feed'); const top = sc ? sc.scrollTop : 0; box.innerHTML = timelineHTML(); const n = box.querySelector('.obs-feed'); if (n) n.scrollTop = top; }
    drawWorld(); drawCensus();
  }

  /* ---------------------------------------------------------------- ligação */
  pages.world = obsWorld; pages.agents = obsAgents; pages.results = obsResults;
  const baseRender = render;
  let ro = null;
  render = function () {
    if (page !== 'world') stopObs();
    baseRender();
    if (ro) { ro.disconnect(); ro = null; }
    const c = document.getElementById('obsCanvas');
    if (c) { ro = new ResizeObserver(() => { drawWorld(); drawCensus(); }); ro.observe(c); drawWorld(); drawCensus(); }
    updateTopbar();
  };
  normalize = (function (base) { return function () { const p = config.population; base(); config.population = Math.max(1, Math.min(300, Math.floor(Number(p) || 30))); }; })(normalize);

  document.addEventListener('click', e => {
    const el = e.target.closest('[data-obs],[data-obs-speed],[data-obs-person],[data-obs-tick],[data-obs-filter]');
    if (!el) return;
    e.stopPropagation();
    const d = el.dataset;
    if (d.obsSpeed) { O.speed = Number(d.obsSpeed); if (O.playing) { clearInterval(O.timer); O.timer = setInterval(tickObs, 420 / O.speed); } render(); return; }
    if (d.obsPerson) { O.sel = d.obsPerson; O.selBuilding = null; if (page === 'world') refresh(); else render(); return; }
    if (d.obsFilter) { O.filter = d.obsFilter; refresh(); return; }
    if (d.obsTick) { stopObs(); if (d.obsActor && personIdx(d.obsActor) >= 0) { O.sel = d.obsActor; O.selBuilding = null; } seekTick(Number(d.obsTick)); render(); return; }
    switch (d.obs) {
      case 'play': playObs(); break;
      case 'step': stopObs(); if (O.live && O.fi >= frames().length - 1 && !run().concluida) { liveStep(1).then(() => { seek(frames().length - 1); render(); }); } else { seek(O.fi + 1); render(); } break;
      case 'back': stopObs(); seek(O.fi - 1); render(); break;
      case 'reset': stopObs(); O.fi = 0; render(); break;
      case 'salvarCenso': salvarCenso(); break;
      case 'zoomIn': O.zoom = Math.min(4, O.zoom * 1.25); drawWorld(); break;
      case 'zoomOut': O.zoom = Math.max(.6, O.zoom / 1.25); if (O.zoom <= 1) O.pan = [0, 0]; drawWorld(); break;
      case 'fit': O.zoom = 1; O.pan = [0, 0]; drawWorld(); break;
      case 'labels': O.labels = !O.labels; render(); break;
      case 'night': O.night = O.night === 'auto' ? 'dia' : O.night === 'dia' ? 'noite' : 'auto'; render(); break;
      case 'unselect': O.sel = null; O.selBuilding = null; refresh(); break;
      case 'sheet': go('agents'); break;
      case 'liveNew': {
        const v = id => document.getElementById(id).value;
        const params = {}; document.querySelectorAll('[data-param]').forEach(el => { if (el.value.trim() !== '') params[el.dataset.param] = el.value.trim(); });
        const tk = v('lvTicks');
        liveNew({ cenario: v('lvCen'), variante: v('lvVar'), params, semente: Number(v('lvSeed')), habitantes: Number(v('lvPop')), cerebro: v('lvBrain'), turnos: tk ? Number(tk) : null });
        break;
      }
    }
  }, true);
  document.addEventListener('change', e => {
    if (e.target.id === 'lvCen') { O.liveCen = e.target.value; O.liveVar = null; render(); return; }
    if (e.target.id === 'lvVar') { O.liveVar = e.target.value; render(); return; }
    if (e.target.id === 'obsRun') { stopObs(); O.key = e.target.value; O.fi = Math.min(O.fi, frames().length - 1); if (O.sel != null && personIdx(O.sel) < 0) O.sel = null; O.selBuilding = null; render(); }
  });
  document.addEventListener('input', e => { if (e.target.id === 'obsTimeline') { stopObs(); O.fi = Number(e.target.value); const b = document.getElementById('obsPlay'); if (b) b.innerHTML = icon('play') + 'Reproduzir'; refresh(); } });

  // clique, arrasto e roda no mapa
  let drag = null;
  document.addEventListener('pointerdown', e => { if (e.target.id === 'obsCanvas') drag = { x: e.clientX, y: e.clientY, px: O.pan[0], py: O.pan[1], moved: false }; });
  document.addEventListener('pointermove', e => {
    if (!drag) return;
    const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
    if (Math.abs(dx) + Math.abs(dy) > 4) drag.moved = true;
    if (drag.moved) { O.pan = [drag.px + dx, drag.py + dy]; drawWorld(); }
  });
  document.addEventListener('pointerup', e => {
    const d = drag; drag = null;
    if (!d || d.moved || e.target.id !== 'obsCanvas') return;
    const r = e.target.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top;
    const hit = pick(x, y);
    if (hit && hit.kind === 'p') { O.sel = people()[hit.i].id; O.selBuilding = null; }
    else if (hit && hit.kind === 'b') { O.selBuilding = hit.id; O.sel = null; }
    else { O.sel = null; O.selBuilding = null; }
    refresh();
  });
  document.addEventListener('wheel', e => {
    if (e.target.id !== 'obsCanvas') return;
    e.preventDefault();
    const old = O.zoom; O.zoom = Math.max(.6, Math.min(4, O.zoom * (e.deltaY < 0 ? 1.12 : 1 / 1.12)));
    const r = e.target.getBoundingClientRect(), mx = e.clientX - r.left - r.width / 2, my = e.clientY - r.top - r.height / 2;
    O.pan = [mx - (mx - O.pan[0]) * O.zoom / old, my - (my - O.pan[1]) * O.zoom / old];
    drawWorld();
  }, { passive: false });
  document.addEventListener('keydown', e => {
    if (page !== 'world' || /INPUT|SELECT|TEXTAREA/.test(document.activeElement.tagName)) return;
    if (e.key === ' ') { e.preventDefault(); playObs(); }
    else if (e.key === 'ArrowRight') { e.preventDefault(); stopObs(); seek(O.fi + (e.shiftKey ? 18 : 1)); }
    else if (e.key === 'ArrowLeft') { e.preventDefault(); stopObs(); seek(O.fi - (e.shiftKey ? 18 : 1)); }
  });
  function pick(x, y) {
    let best = null, bd = Infinity;
    for (const h of O.hits) {
      if (h.kind === 'p' || h.x != null) { const d = Math.hypot(x - h.x, y - h.y); if (d < h.r && d < bd) { bd = d; best = h; } }
    }
    if (best) return best;
    for (const h of O.hits) if (h.poly && inPoly(x, y, h.poly)) return h;
    return null;
  }
  function inPoly(x, y, pts) { let c = false; for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) { const [xi, yi] = pts[i], [xj, yj] = pts[j]; if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) c = !c; } return c; }

  // ponto de teste: permite a testes visuais saberem o estado sem depender de pixels
  O.debug = () => ({ key: O.key, fi: O.fi, t: frameNow() && frameNow().t, frames: frames().length, sel: O.sel, building: O.selBuilding, hits: O.hits.length, live: O.live, art: !!ART, image: (() => { const im = O.images[ART && ART.imagem]; return !!(im && im.naturalWidth); })() });
  O.screenOf = (pid) => { const i = personIdx(pid), f = frameNow(); if (i < 0 || !f) return null; const p = proj(f.p[i][0] + .5, f.p[i][1] + .5, .6); return [view.ox + p[0] * view.s, view.oy + p[1] * view.s]; };

  // escolhe a execução que mais tem acontecimentos no começo e abre num momento interessante
  if (O.key) { const fr = frames(); const k = fr.findIndex(f => f.censo.zombie > 0 && f.t > 100); O.fi = 0; O.firstInteresting = k; }
  updateTopbar();
  render();
  detectLive();
})();
