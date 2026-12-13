/* Texas race directory filters. No network requests, accounts, analytics or external dependencies. */
(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const form = $('filters');
  const grid = $('race-grid');
  if (!form || !grid) return;
  const cards = [...grid.querySelectorAll('.race-card')];
  const total = cards.length;
  const original = cards.slice();
  const norm = v => String(v || '').trim().toLowerCase();
  const ids = { q: 'text-filter', distance: 'distance-filter', month: 'month-filter', region: 'region-filter', sort: 'sort-filter', ran: 'ran-filter' };
  const ctl = Object.fromEntries(Object.entries(ids).map(([k, v]) => [k, $(v)]));
  function apply() {
    const q = norm(ctl.q.value), dist = ctl.distance.value, month = ctl.month.value, region = ctl.region.value, ran = ctl.ran.checked;
    let shown = 0;
    cards.forEach(card => {
      const d = card.dataset;
      const show = (!q || norm(d.search).includes(q))
        && (!dist || d.buckets.split('|').includes(dist))
        && (!month || d.month === month)
        && (!region || d.region === region)
        && (!ran || d.ran === '1');
      card.hidden = !show;
      if (show) shown++;
    });
    $('result-count').textContent = shown + ' of ' + total + ' races shown';
    $('empty-results').hidden = shown !== 0;
  }
  function sortCards() {
    const order = ctl.sort.value === 'name'
      ? original.slice().sort((a, b) => a.dataset.name.localeCompare(b.dataset.name))
      : original;
    order.forEach(card => grid.appendChild(card));
  }
  function sync(replace) {
    const p = new URLSearchParams();
    if (ctl.q.value) p.set('q', ctl.q.value);
    ['distance', 'month', 'region'].forEach(k => { if (ctl[k].value) p.set(k, ctl[k].value); });
    if (ctl.ran.checked) p.set('ran', '1');
    if (ctl.sort.value !== 'month') p.set('sort', ctl.sort.value);
    const qs = p.toString();
    try { history.replaceState(null, '', location.pathname + (qs ? '?' + qs : '') + location.hash); } catch (_) {}
  }
  function fromUrl() {
    const p = new URLSearchParams(location.search);
    if (p.get('q')) ctl.q.value = p.get('q');
    ['distance', 'month', 'region'].forEach(k => {
      const v = p.get(k);
      if (v && [...ctl[k].options].some(o => o.value === v)) ctl[k].value = v;
    });
    if (p.get('ran') === '1') ctl.ran.checked = true;
    if (p.get('sort') === 'name') ctl.sort.value = 'name';
  }
  form.addEventListener('input', () => { sortCards(); apply(); sync(); });
  form.addEventListener('submit', e => e.preventDefault());
  $('reset-filters').addEventListener('click', () => {
    form.reset();
    sortCards(); apply(); sync();
    ctl.q.focus();
  });
  fromUrl();
  form.hidden = false;
  sortCards();
  apply();
})();
