/* Made in America Chemicals lookup. Static: reads /chemical-lookup/data/*.json built by _tools/build_chem_lookup.py.
   No accounts, no third-party requests. The alerts form sends nothing until data-endpoint is set. */
(() => {
  'use strict';
  const BASE = '/chemical-lookup/data/';
  const $ = id => document.getElementById(id);
  const form = $('search-form'), q = $('q'), status = $('status'), matches = $('matches'), result = $('result');
  let IDX = null, META = null;
  const shards = {};

  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const norm = s => String(s || '').toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9]+/g, ' ').trim();
  const casDigits = s => String(s || '').replace(/[^0-9]/g, '');
  const looksCas = s => /^\s*\d{2,7}\s*-?\s*\d{2}\s*-?\s*\d\s*$/.test(s);
  const fmtDate = iso => { try { return new Date(iso + 'T12:00:00').toLocaleDateString('en-US', { year: 'numeric', month: 'short', day: 'numeric' }); } catch (_) { return iso; } };

  async function loadIndex() {
    if (IDX) return IDX;
    status.textContent = 'Loading the chemical list…';
    const r = await fetch(BASE + 'index.json', { cache: 'no-cache' });
    if (!r.ok) throw new Error('no data');
    const d = await r.json();
    META = d.meta;
    IDX = d.chems.map(([id, name, sites, mfg, shard, aliases]) => ({
      id, name, sites, mfg, shard, aliases: aliases || [],
      digits: casDigits(id), key: norm([name, id].concat(aliases || []).join(' | '))
    }));
    status.textContent = '';
    const v = $('vintage');
    if (v && META) v.innerHTML = 'This lookup uses the <strong>' + esc(META.cycle) + ' CDR</strong> cycle, which EPA published on ' + esc(fmtDate(META.published)) +
      '. It covers production years ' + esc(META.years[0]) + '–' + esc(META.latestYear) + ' and ' + Number(META.chemicals).toLocaleString() + ' chemicals. We last rebuilt it from EPA\'s files on ' + esc(fmtDate(META.built)) + '.';
    return IDX;
  }

  async function loadShard(n) {
    if (!shards[n]) {
      const r = await fetch(BASE + 's/' + String(n).padStart(2, '0') + '.json');
      if (!r.ok) throw new Error('no shard');
      shards[n] = await r.json();
    }
    return shards[n];
  }

  function search(raw) {
    const s = raw.trim();
    if (!s) return [];
    if (looksCas(s)) {
      const d = casDigits(s);
      return IDX.filter(c => c.digits === d);
    }
    const t = norm(s);
    if (t.length < 2) return [];
    const hits = [];
    for (const c of IDX) {
      const i = c.key.indexOf(t);
      if (i === -1) continue;
      const rank = norm(c.name) === t ? 0 : i === 0 ? 1 : c.key.includes(' ' + t) ? 2 : 3;
      hits.push([rank, c.name.length, c]);
    }
    hits.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
    return hits.slice(0, 30).map(h => h[2]);
  }

  function showMatches(list) {
    matches.innerHTML = list.map(c => '<li><button type="button" data-id="' + esc(c.id) + '"><span class="m-name">' + esc(c.name) +
      '</span> <span class="m-cas">' + esc(c.id) + '</span> <span class="m-n">' + c.mfg + ' US manufacturing site' + (c.mfg === 1 ? '' : 's') + '</span></button></li>').join('');
    matches.hidden = list.length === 0;
  }

  const latestOf = obj => { const ys = Object.keys(obj || {}).sort(); return ys.length ? [ys[ys.length - 1], obj[ys[ys.length - 1]]] : [null, null]; };
  const isMfg = s => !s.act || /manufact|^both$/i.test(s.act);

  async function open(id, push) {
    const c = IDX.find(x => x.id === id);
    if (!c) return;
    matches.hidden = true;
    status.textContent = 'Loading sites for ' + c.name + '…';
    let d;
    try { d = (await loadShard(c.shard))[id]; } catch (_) { status.textContent = 'Sorry, that record didn\'t load. Please try again.'; return; }
    status.textContent = '';
    $('alert-cas').value = id;
    const accession = /accession/i.test(d.idType || '');
    const [ny, nv] = latestOf(d.nat);
    const yr = META.latestYear;
    const showImp = result.dataset.imports === '1';
    const sites = d.sites.filter(s => showImp || isMfg(s));
    const nImp = d.sites.length - d.sites.filter(isMfg).length;
    const rows = sites.map(s => {
      const [py, pv] = s.pv && s.pv[yr] ? [yr, s.pv[yr]] : latestOf(s.pv);
      const vol = pv ? esc(pv) + (py && py !== yr ? ' <span class="cl-yr">(' + esc(py) + ')</span>' : '') : '<span class="cl-muted">Not reported</span>';
      const co = esc(s.co) + (s.site && s.site.toLowerCase() !== s.co.toLowerCase() ? '<span class="cl-site">' + esc(s.site) + '</span>' : '');
      return '<tr><td>' + co + '</td><td>' + esc([s.city, s.st].filter(Boolean).join(', ')) + '</td><td>' + esc(s.act || '') + (s.never ? ' <span class="cl-muted">(never on site)</span>' : '') + '</td><td>' + vol + '</td></tr>';
    }).join('');
    result.innerHTML =
      '<h2>' + esc(d.name) + '</h2>' +
      '<p class="cl-id">' + (accession ? 'EPA accession no. ' : 'CAS ') + esc(id) + (accession ? ' <span class="cl-muted">(exact identity is confidential)</span>' : '') + '</p>' +
      '<dl class="cl-facts">' +
      '<div><dt>US manufacturing sites on record</dt><dd>' + c.mfg + '</dd></div>' +
      '<div><dt>US production + imports, ' + esc(ny || yr) + '</dt><dd>' + (nv ? esc(nv) : '<span class="cl-muted">Not published</span>') + '</dd></div>' +
      '<div><dt>Last verified</dt><dd>Reported to EPA for ' + esc(yr) + ' · ' + esc(META.cycle) + ' CDR, published ' + esc(fmtDate(META.published)) + '</dd></div>' +
      '</dl>' +
      (nImp ? '<p><label class="cl-toggle"><input type="checkbox" id="imp-toggle"' + (showImp ? ' checked' : '') + '> Also show ' + nImp + ' import-only site' + (nImp === 1 ? '' : 's') + '</label></p>' : '') +
      (rows ? '<div class="cl-tablewrap"><table class="cl-table"><thead><tr><th scope="col">Company and site</th><th scope="col">Location</th><th scope="col">Activity</th><th scope="col">Reported volume, ' + esc(yr) + '</th></tr></thead><tbody>' + rows + '</tbody></table></div>'
        : '<p>No US manufacturing site is on record for this chemical in the public data' + (nImp ? '. It shows up only as an import.' : '.') + '</p>') +
      '<p class="cl-small">Source: EPA Chemical Data Reporting. Volume is the site\'s domestic production in pounds, grouped into a band. <a href="#alerts">Get alerts when this changes</a>.</p>';
    result.hidden = false;
    const t = $('imp-toggle');
    if (t) t.addEventListener('change', () => { result.dataset.imports = t.checked ? '1' : ''; open(id, false); });
    if (push) { try { history.replaceState(null, '', location.pathname + '?q=' + encodeURIComponent(id)); } catch (_) {} }
    if (typeof gtag === 'function') gtag('event', 'chem_lookup', { chem_id: id });
  }

  async function run(push) {
    try { await loadIndex(); } catch (_) { status.textContent = 'The chemical data isn\'t loaded yet. Please check back soon.'; return; }
    const list = search(q.value);
    result.hidden = true;
    if (!q.value.trim()) { matches.hidden = true; status.textContent = ''; return; }
    if (list.length === 0) { matches.hidden = true; status.textContent = 'No match in the public CDR data. Try the CAS number, or a different spelling.'; return; }
    if (list.length === 1) { status.textContent = ''; return open(list[0].id, push); }
    status.textContent = list.length + (list.length === 30 ? '+' : '') + ' matches. Pick one:';
    showMatches(list);
  }

  form.addEventListener('submit', e => { e.preventDefault(); run(true); });
  matches.addEventListener('click', e => { const b = e.target.closest('button[data-id]'); if (b) open(b.dataset.id, true); });
  q.addEventListener('focus', () => { loadIndex().catch(() => {}); }, { once: true });
  const p = new URLSearchParams(location.search).get('q');
  if (p) { q.value = p; run(false); }

  // Alerts sign-up. Sends nothing until the form's data-endpoint is set to a chosen service.
  const af = $('alerts-form'), am = $('alerts-msg');
  af.addEventListener('submit', async e => {
    e.preventDefault();
    const email = $('alert-email');
    if (!email.checkValidity()) { am.textContent = 'Please enter a valid email address.'; email.focus(); return; }
    const ep = af.dataset.endpoint;
    if (!ep) { am.textContent = 'Thanks! The beta list opens shortly. Please check back soon.'; return; }
    try {
      const r = await fetch(ep, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ email: email.value, cas: $('alert-cas').value }) });
      am.textContent = r.ok ? 'You\'re on the list. Watch your inbox for the first alert.' : 'That didn\'t go through. Please try again.';
      if (r.ok && typeof gtag === 'function') gtag('event', 'alerts_signup');
    } catch (_) { am.textContent = 'That didn\'t go through. Please try again.'; }
  });
})();
