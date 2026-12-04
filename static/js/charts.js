'use strict';
/* Small SVG charts for Admin analytics. One series per chart (no dual axes), thin marks, hairline grid,
   hover tooltips that never gate a value (each chart has a table view). */
const CH = { ink: '#191919', ink2: '#666666', grid: '#e7e7e7', axis: '#c2c2c2', series: '#0E5E6F', surface: '#ffffff' };

function niceMax(v) {
  if (v <= 0) return 1;
  const p = Math.pow(10, Math.floor(Math.log10(v))); const n = v / p;
  return (n <= 1 ? 1 : n <= 2 ? 2 : n <= 2.5 ? 2.5 : n <= 5 ? 5 : 10) * p;
}
const compact = n => n >= 100000 ? (n / 100000).toFixed(n >= 1000000 ? 0 : 1).replace(/\.0$/, '') + 'L' : n >= 10000 ? Math.round(n / 1000) + 'K' : Math.round(n).toLocaleString('en-IN');

function chartTip(host) {
  let t = $('.ctip', host);
  if (!t) { t = document.createElement('div'); t.className = 'ctip'; host.appendChild(t); }
  return t;
}
function showTip(host, x, y, html) {
  const t = chartTip(host); t.innerHTML = html; t.style.display = 'block';
  const w = host.clientWidth, tw = t.offsetWidth;
  t.style.left = Math.max(4, Math.min(w - tw - 4, x - tw / 2)) + 'px'; t.style.top = Math.max(0, y - t.offsetHeight - 10) + 'px';
}
function hideTip(host) { const t = $('.ctip', host); if (t) t.style.display = 'none'; }

/* columns over days: data [{label, value, tip}] */
function columnChart(host, data, opts = {}) {
  const W = Math.max(320, host.clientWidth || 640), H = opts.height || 220, L = 40, R = 8, T = 14, B = 26;
  const pw = W - L - R, ph = H - T - B, n = data.length, band = pw / n, bw = Math.min(24, band * 0.62);
  const max = niceMax(Math.max(...data.map(d => d.value), 1)), y = v => T + ph - (v / max) * ph;
  const ticks = [0, max / 2, max];
  const peak = data.reduce((a, d, i) => d.value > data[a].value ? i : a, 0);
  let s = `<svg viewBox="0 0 ${W} ${H}" width="100%" height="${H}" role="img" aria-label="${esc(opts.title || 'Chart')}">`;
  ticks.forEach(t => { s += `<line x1="${L}" x2="${W - R}" y1="${y(t)}" y2="${y(t)}" stroke="${t ? CH.grid : CH.axis}" stroke-width="1"/><text x="${L - 6}" y="${y(t) + 4}" text-anchor="end" font-size="11" fill="${CH.ink2}" style="font-variant-numeric:tabular-nums">${compact(t)}</text>`; });
  data.forEach((d, i) => {
    const cx = L + band * i + band / 2, x0 = cx - bw / 2, top = y(d.value), h = T + ph - top, r = Math.min(4, h);
    if (d.value > 0) s += `<path d="M${x0},${T + ph} V${top + r} Q${x0},${top} ${x0 + r},${top} H${x0 + bw - r} Q${x0 + bw},${top} ${x0 + bw},${top + r} V${T + ph} Z" fill="${CH.series}"/>`;
    if (i === peak || i === n - 1) s += `<text x="${cx}" y="${top - 5}" text-anchor="middle" font-size="11" fill="${CH.ink}">${compact(d.value)}</text>`;
    const every = Math.ceil(n / 8);
    if ((i % every === 0 && n - 1 - i >= every / 2) || i === n - 1) s += `<text x="${cx}" y="${H - 8}" text-anchor="middle" font-size="11" fill="${CH.ink2}">${esc(d.label)}</text>`;
    s += `<rect class="hit" x="${L + band * i}" y="${T}" width="${band}" height="${ph}" fill="transparent" data-i="${i}" tabindex="0"/>`;
  });
  s += '</svg>';
  host.innerHTML = s; host.style.position = 'relative';
  $$('.hit', host).forEach(el => {
    const on = () => { const d = data[+el.dataset.i]; const b = el.getBoundingClientRect(), hb = host.getBoundingClientRect(); showTip(host, b.left - hb.left + b.width / 2, y(d.value) * (hb.height / H), d.tip || `<b>${esc(d.label)}</b><br>${compact(d.value)}`); };
    el.addEventListener('mouseenter', on); el.addEventListener('focus', on); el.addEventListener('mouseleave', () => hideTip(host)); el.addEventListener('blur', () => hideTip(host));
  });
}

/* one line with a light area wash and a crosshair */
function lineChart(host, data, opts = {}) {
  const W = Math.max(320, host.clientWidth || 640), H = opts.height || 220, L = 48, R = 12, T = 16, B = 26;
  const pw = W - L - R, ph = H - T - B, n = data.length;
  const max = niceMax(Math.max(...data.map(d => d.value), 1)), y = v => T + ph - (v / max) * ph, x = i => L + (n === 1 ? pw / 2 : (pw * i) / (n - 1));
  const pts = data.map((d, i) => [x(i), y(d.value)]);
  let s = `<svg viewBox="0 0 ${W} ${H}" width="100%" height="${H}" role="img" aria-label="${esc(opts.title || 'Chart')}">`;
  [0, max / 2, max].forEach(t => { s += `<line x1="${L}" x2="${W - R}" y1="${y(t)}" y2="${y(t)}" stroke="${t ? CH.grid : CH.axis}" stroke-width="1"/><text x="${L - 6}" y="${y(t) + 4}" text-anchor="end" font-size="11" fill="${CH.ink2}" style="font-variant-numeric:tabular-nums">${opts.money ? '₹' : ''}${compact(t)}</text>`; });
  s += `<path d="M${pts[0][0]},${T + ph} L${pts.map(p => p.join(',')).join(' L')} L${pts[n - 1][0]},${T + ph} Z" fill="${CH.series}" fill-opacity="0.1"/>`;
  s += `<polyline points="${pts.map(p => p.join(',')).join(' ')}" fill="none" stroke="${CH.series}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>`;
  const last = pts[n - 1];
  s += `<circle cx="${last[0]}" cy="${last[1]}" r="4" fill="${CH.series}" stroke="${CH.surface}" stroke-width="2"/><text x="${last[0] - 6}" y="${last[1] - 9}" text-anchor="end" font-size="11" fill="${CH.ink}">${opts.money ? '₹' : ''}${compact(data[n - 1].value)}</text>`;
  const every = Math.ceil(n / 8);
  data.forEach((d, i) => { if ((i % every === 0 && n - 1 - i >= every / 2) || i === n - 1) s += `<text x="${x(i)}" y="${H - 8}" text-anchor="middle" font-size="11" fill="${CH.ink2}">${esc(d.label)}</text>`; });
  s += `<line class="xh" x1="0" x2="0" y1="${T}" y2="${T + ph}" stroke="${CH.axis}" stroke-width="1" style="display:none"/><circle class="xd" r="4" fill="${CH.series}" stroke="${CH.surface}" stroke-width="2" style="display:none"/>`;
  s += `<rect class="ov" x="${L}" y="${T}" width="${pw}" height="${ph}" fill="transparent"/></svg>`;
  host.innerHTML = s; host.style.position = 'relative';
  const svg = $('svg', host), ov = $('.ov', host), xh = $('.xh', host), xd = $('.xd', host);
  ov.addEventListener('mousemove', e => {
    const b = svg.getBoundingClientRect(), sx = (e.clientX - b.left) * (W / b.width);
    const i = Math.max(0, Math.min(n - 1, Math.round(((sx - L) / pw) * (n - 1))));
    xh.setAttribute('x1', x(i)); xh.setAttribute('x2', x(i)); xh.style.display = ''; xd.setAttribute('cx', x(i)); xd.setAttribute('cy', y(data[i].value)); xd.style.display = '';
    showTip(host, x(i) * (b.width / W), y(data[i].value) * (b.height / H), data[i].tip || `<b>${esc(data[i].label)}</b><br>${opts.money ? rupee(data[i].value) : compact(data[i].value)}`);
  });
  ov.addEventListener('mouseleave', () => { xh.style.display = 'none'; xd.style.display = 'none'; hideTip(host); });
}

/* ranked horizontal bars: rows [{label, value, swatch, sub}] — one colour, an identity swatch beside the label */
function hbarChart(host, rows, opts = {}) {
  const max = Math.max(...rows.map(r => r.value), 1);
  host.innerHTML = `<div class="hbars">${rows.map(r => `<div class="hb" tabindex="0" title="${esc(r.label)}: ${opts.money ? rupee(r.value) : r.value}">
    <div class="hl">${r.swatch ? `<i style="background:${r.swatch}"></i>` : ''}<span>${esc(r.label)}</span></div>
    <div class="ht"><div class="hf" style="width:${Math.max(1, (r.value / max) * 100)}%"></div></div><div class="hv">${opts.money ? rupee(r.value) : r.value.toLocaleString('en-IN')}${r.sub ? `<small>${esc(r.sub)}</small>` : ''}</div></div>`).join('')}</div>`;
}

/* tall segmented bar for a part-to-whole of up to 6 parts */
function segBar(host, parts) {
  const total = parts.reduce((a, p) => a + p.value, 0) || 1;
  host.innerHTML = `<div class="seg-bar" role="img" aria-label="${parts.map(p => `${p.label} ${Math.round(100 * p.value / total)}%`).join(', ')}">${parts.filter(p => p.value > 0).map(p => { const pct = Math.round(100 * p.value / total); return `<div style="flex:${p.value};background:${p.color};color:${p.ink || '#fff'}" title="${esc(p.label)}: ${p.value} (${pct}%)">${pct >= 12 ? pct + '%' : ''}</div>`; }).join('')}</div>
    <div class="legend">${parts.map(p => `<span><i style="background:${p.color}"></i>${esc(p.label)} · ${p.value.toLocaleString('en-IN')}</span>`).join('')}</div>`;
}
