/* No network requests, accounts, analytics or external runtime dependencies. */
(() => {
  'use strict';
  const KEY = 'kilimanjaro-directory.shortlist.v1';
  const LIMIT = 4;
  const records = JSON.parse(document.getElementById('operator-data').textContent);
  const byId = new Map(records.map(record => [record.id, record]));
  const cards = [...document.querySelectorAll('.operator-card')];
  const $ = id => document.getElementById(id);
  const form = $('filters');
  const controls = ['name-filter','city-filter','route-filter','toilet-filter','pad-filter'].map($);
  const normalize = value => String(value || '').trim().toLowerCase();
  let selected = new Set();
  let storage = null;
  let comparisonOpen = false;
  try {
    storage = window.localStorage;
    const saved = JSON.parse(storage.getItem(KEY) || '[]');
    if (Array.isArray(saved)) selected = new Set([...new Set(saved.filter(id => typeof id === 'string' && byId.has(id)))].slice(0, LIMIT));
  } catch (_) { storage = null; $('storage-notice').hidden = false; }
  // A stored list with duplicates must not prevent four distinct operators being selected.
  selected = new Set([...selected].slice(0, LIMIT));
  const announce = message => { $('shortlist-status').textContent = message; };
  function save() {
    if (!storage) return;
    try { storage.setItem(KEY, JSON.stringify([...selected])); }
    catch (_) { storage = null; $('storage-notice').hidden = false; }
  }
  function group(record) {
    const min = record.group_size_min, max = record.group_size_max;
    return min && max ? `${min}–${max}` : max ? `Up to ${max}` : min ? `${min}+` : 'Unknown';
  }
  function applyFilters() {
    const [name, city, route, toilet, pad] = controls.map(control => normalize(control.value));
    let visible = 0;
    cards.forEach(card => {
      const show = normalize(card.dataset.name).includes(name)
        && normalize(card.dataset.city).includes(city)
        && normalize(card.dataset.route).includes(route)
        && (!toilet || normalize(card.dataset.toilet) === toilet)
        && (!pad || normalize(card.dataset.pad) === pad)
        && (!$('shortlist-filter').checked || selected.has(card.dataset.operatorId));
      card.hidden = !show;
      if (show) visible++;
    });
    $('result-count').textContent = `${visible} of ${records.length} operators shown`;
    $('empty-results').hidden = visible !== 0;
  }
  function element(tag, text, className) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (className) node.className = className;
    return node;
  }
  function dougPickBadge() {
    const badge = element('span', undefined, 'doug-pick');
    badge.title = 'Doug climbed with Thomson Treks in January 2023';
    const star = element('span', '★');
    star.setAttribute('aria-hidden', 'true');
    const sr = element('span', 'Doug climbed with Thomson Treks in January 2023. This is a personal recommendation, not a quality rating.', 'sr-only');
    badge.append(star, document.createTextNode(' Doug’s pick'), sr);
    return badge;
  }
  function removeButton(record, compact = false) {
    const button = element('button', compact ? '×' : 'Remove from comparison', compact ? 'chip-remove' : 'text-button');
    button.type = 'button'; button.dataset.remove = record.id;
    button.setAttribute('aria-label', `Remove ${record.operator_name} from shortlist`);
    return button;
  }
  const compareFields = [
    ['location_city','City'], ['location_country','Directory-listed country'], ['routes_offered','Routes offered'],
    ['group_size','Published group size'], ['private_toilet','Private toilet offered · check scope / extra cost'],
    ['sleeping_pad_included','Sleeping pad included · check package scope'], ['kpap_partner','KPAP responsible-travel partner list · not a license'],
    ['community','What climbers say · public sources, unverified'], ['food_quality_notes','Food notes · operator claims'],
    ['price_range_usd','Published USD sample · not a quote'], ['kp_ratio_notes','Explicit crew / guide staffing notes'],
    ['license_number','Published license number · not independently certified'], ['license_expiry','Published license expiry'],
    ['email','Published business email'], ['phone','Published business phone'], ['source','Source labels'],
    ['last_verified_date','Research last checked'], ['notes','Field scope, evidence URLs & caveats']
  ];
  const DISCLAIMER = 'Community feedback is summarized from public sources such as Reddit, YouTube, Facebook, blogs and review sites. It reflects individual experiences, may be outdated, and hasn’t been verified by us. Contact operators directly for current details and pricing.';
  function platform(url) {
    let host = '';
    try { host = new URL(url).hostname.toLowerCase().replace(/^www\./, ''); } catch (_) { return 'Source'; }
    if (host.endsWith('reddit.com')) return 'Reddit';
    if (host.endsWith('youtube.com') || host === 'youtu.be') return 'YouTube';
    if (host.endsWith('facebook.com')) return 'Facebook';
    if (host.includes('tripadvisor')) return 'Tripadvisor';
    return host;
  }
  function communityCell(record, td) {
    const summary = String(record.community_feedback_summary || '').trim();
    if (!summary) { td.append(element('p', 'No public climber feedback found in our search. Not a negative finding.', 'small')); return; }
    td.append(element('p', summary));
    const list = element('ul', undefined, 'community-sources');
    String(record.community_sources || '').split('|').map(url => url.trim()).filter(url => /^https:\/\//.test(url)).forEach(url => {
      const li = element('li'), link = element('a', platform(url));
      link.href = url; link.target = '_blank'; link.rel = 'noopener noreferrer'; li.append(link); list.append(li);
    });
    td.append(list, element('p', DISCLAIMER, 'community-disclaimer small'));
  }
  function renderComparison() {
    const valid = selected.size >= 2 && selected.size <= LIMIT;
    if (!valid) comparisonOpen = false;
    $('compare-section').hidden = !comparisonOpen;
    $('comparison').replaceChildren();
    if (!comparisonOpen) return;
    const chosen = [...selected].map(id => byId.get(id));
    const table = element('table', undefined, 'compare-table'); table.dataset.count = String(chosen.length);
    table.append(element('caption', `${chosen.length} selected operators · source-scoped research, not quality scores`));
    const head = element('thead'), headRow = element('tr');
    const corner = element('th','Compare the details'); corner.scope = 'col'; headRow.append(corner);
    chosen.forEach(record => {
      const th = element('th'); th.scope = 'col';
      const link = element('a', record.operator_name); link.href = record.website_url; link.target = '_blank'; link.rel = 'noopener noreferrer';
      th.append(link);
      if (record.doug_recommended === 'yes') th.append(dougPickBadge());
      th.append(removeButton(record)); headRow.append(th);
    });
    head.append(headRow); table.append(head);
    const body = element('tbody');
    compareFields.forEach(([field,label]) => {
      const tr = element('tr'), th = element('th', label); th.scope = 'row'; tr.append(th);
      chosen.forEach(record => {
        const td = element('td');
        const value = field === 'group_size' ? group(record) : field === 'kpap_partner' ? (record.kpap_partner === 'yes' ? 'listed' : 'not listed') : record[field] || 'Unknown';
        if (field === 'community') communityCell(record, td);
        else if (field === 'notes') {
          const details = element('details'); details.append(element('summary','Scope & sources'),element('p',value,'comparison-notes')); td.append(details);
        } else td.textContent = value;
        tr.append(td);
      });
      body.append(tr);
    });
    table.append(body); $('comparison').append(table);
  }
  function render() {
    $('shortlist-count').textContent = `${selected.size} / ${LIMIT}`;
    $('clear-shortlist').disabled = selected.size === 0;
    $('compare-button').disabled = selected.size < 2 || selected.size > LIMIT;
    $('compare-button').textContent = selected.size ? `Compare ${selected.size} selected` : 'Compare selected';
    const list = $('shortlist-items'); list.replaceChildren();
    [...selected].forEach(id => {
      const record = byId.get(id), li = element('li',undefined,'shortlist-chip');
      const name = element('span',record.operator_name); name.title = record.operator_name;
      li.append(name);
      if (record.doug_recommended === 'yes') li.append(dougPickBadge());
      li.append(removeButton(record,true)); list.append(li);
    });
    cards.forEach(card => {
      const button = card.querySelector('[data-select]'), record = byId.get(card.dataset.operatorId), active = selected.has(record.id);
      button.setAttribute('aria-pressed',String(active));
      button.setAttribute('aria-label',`${active ? 'Remove' : 'Add'} ${record.operator_name} ${active ? 'from' : 'to'} shortlist`);
      button.textContent = active ? '✓ Shortlisted · remove' : '+ Add to shortlist';
      button.classList.toggle('is-selected',active); card.classList.toggle('is-shortlisted',active);
      card.querySelector('[data-shortlist-link]').hidden = !active;
    });
    applyFilters(); renderComparison();
  }
  function changeSelection(id, forceRemove = false) {
    if (!byId.has(id)) return;
    const removing = forceRemove || selected.has(id);
    if (removing) selected.delete(id);
    else if (selected.size < LIMIT) selected.add(id);
    else { announce('Your shortlist is full. Remove an operator before adding another; compare up to four.'); return; }
    const wasComparing = comparisonOpen;
    save(); render();
    announce(`${byId.get(id).operator_name} ${removing ? 'removed from' : 'added to'} shortlist. ${selected.size} of ${LIMIT} selected.`);
    const changedCard = cards.find(card => card.dataset.operatorId === id);
    if (changedCard.hidden && changedCard.contains(document.activeElement)) $('directory').focus();
    if (wasComparing && removing) {
      if (comparisonOpen) $('compare-title').focus();
      else { $('directory').focus(); announce('Comparison closed: choose at least two operators. Your remaining selection is retained.'); }
    }
  }
  document.addEventListener('click', event => {
    const add = event.target.closest('[data-select]'), remove = event.target.closest('[data-remove]');
    if (add) changeSelection(add.dataset.select);
    if (remove) {
      const inTray = $('shortlist-tray').contains(remove), next = [...selected].filter(id => id !== remove.dataset.remove)[0];
      changeSelection(remove.dataset.remove,true);
      if (inTray) {
        const target = next ? $('shortlist-items').querySelector(`[data-remove="${next}"]`) : $('shortlist-title');
        if (target) { if (!next) target.tabIndex = -1; target.focus(); }
      }
    }
  });
  controls.forEach(control => { control.addEventListener('input',applyFilters); control.addEventListener('change',applyFilters); });
  $('shortlist-filter').addEventListener('change',applyFilters);
  form.addEventListener('submit',event => event.preventDefault());
  $('reset-filters').addEventListener('click',() => { form.reset(); applyFilters(); });
  $('clear-shortlist').addEventListener('click',() => {
    selected.clear(); save(); render(); announce('Shortlist cleared. Filters are unchanged.'); $('shortlist-title').tabIndex = -1; $('shortlist-title').focus();
  });
  $('compare-button').addEventListener('click',() => {
    if (selected.size < 2 || selected.size > LIMIT) { announce('Choose two to four operators before comparing.'); return; }
    comparisonOpen = true; renderComparison(); $('compare-title').focus();
  });
  $('close-compare').addEventListener('click',() => { comparisonOpen = false; renderComparison(); $('compare-button').focus(); });
  document.querySelectorAll('[data-js]').forEach(node => { node.hidden = false; });
  document.documentElement.classList.add('js'); render();
})();
