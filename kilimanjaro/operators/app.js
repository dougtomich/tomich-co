/* No network requests, accounts, analytics or external runtime dependencies. */
(() => {
  'use strict';
  const KEY = 'kilimanjaro-directory.shortlist.v1';
  const LIMIT = 4;
  const records = JSON.parse(document.getElementById('operator-data').textContent);
  const byId = new Map(records.map(record => [record.id, record]));
  const cards = [...document.querySelectorAll('.operator-card')];
  const cardById = new Map(cards.map(card => [card.dataset.operatorId, card]));
  const $ = id => document.getElementById(id);
  const form = $('filters');
  const controls = ['name-filter','city-filter','route-filter','toilet-filter','pad-filter'].map($);
  const normalize = value => String(value || '').trim().toLowerCase();
  const collator = new Intl.Collator('en', { sensitivity: 'base' });
  const SORTS = ['picks','name','routes','group','feedback','kpap'];
  const DEFAULT_SORT = 'picks';
  const COUNTRY_FIRST = ['Tanzania','USA','UK','Netherlands'];
  const PICK_CLIMBS = { 'Thomson Treks': 'Doug climbed with Thomson Treks in January 2023', 'Kili Experts': 'Doug climbed with Kili Experts in August 2026, with his son' };
  let selected = new Set();
  let storage = null;
  let comparisonOpen = false;
  let view = 'cards';
  let tableSort = null; // { key, dir } when a table column header set the order
  let tableDirty = true; // table is rebuilt lazily, only while the table view is open
  let visibleIds = records.map(record => record.id);
  const expandedRows = new Set();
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
    return min && max ? min + '–' + max : max ? 'Up to ' + max : min ? min + '+' : 'Unknown';
  }
  const byName = (a, b) => collator.compare(a.operator_name, b.operator_name);
  const isPick = record => record.doug_recommended === 'yes';
  const routeList = record => String(record.routes_offered || '').split(';').map(route => route.trim()).filter(Boolean);
  const number = value => { const text = String(value == null ? '' : value).trim(); const n = Number(text); return text !== '' && Number.isFinite(n) ? n : null; };
  function maxGroup(record) { return number(record.group_size_max); }
  // Unknown values always sort last, whichever direction is chosen.
  function unknownLast(a, b, dir, compare) {
    if (a === null && b === null) return 0;
    if (a === null) return 1;
    if (b === null) return -1;
    return dir * compare(a, b);
  }
  const comparators = {
    picks: (a, b) => (isPick(b) - isPick(a)) || byName(a, b),
    name: byName,
    routes: (a, b) => (routeList(b).length - routeList(a).length) || byName(a, b),
    group: (a, b) => unknownLast(maxGroup(a), maxGroup(b), 1, (x, y) => x - y) || byName(a, b),
    feedback: (a, b) => ((number(b.community_mention_count) || 0) - (number(a.community_mention_count) || 0)) || byName(a, b),
    kpap: (a, b) => ((b.kpap_partner === 'yes') - (a.kpap_partner === 'yes')) || byName(a, b)
  };
  const columnComparators = {
    name: (a, b, dir) => dir * byName(a, b),
    country: (a, b, dir) => unknownLast(a.location_country || null, b.location_country || null, dir, collator.compare) || byName(a, b),
    city: (a, b, dir) => unknownLast(a.location_city || null, b.location_city || null, dir, collator.compare) || byName(a, b),
    routes: (a, b, dir) => dir * (routeList(a).length - routeList(b).length) || byName(a, b),
    group: (a, b, dir) => unknownLast(maxGroup(a), maxGroup(b), dir, (x, y) => x - y) || byName(a, b),
    toilet: (a, b, dir) => dir * collator.compare(a.private_toilet || '', b.private_toilet || '') || byName(a, b),
    pad: (a, b, dir) => dir * collator.compare(a.sleeping_pad_included || '', b.sleeping_pad_included || '') || byName(a, b),
    kpap: (a, b, dir) => dir * ((a.kpap_partner === 'yes') - (b.kpap_partner === 'yes')) || byName(a, b),
    feedback: (a, b, dir) => dir * ((number(a.community_mention_count) || 0) - (number(b.community_mention_count) || 0)) || byName(a, b),
    pick: (a, b, dir) => dir * (isPick(a) - isPick(b)) || byName(a, b)
  };
  function currentSort() {
    const value = $('sort-select').value;
    return SORTS.includes(value) ? value : DEFAULT_SORT;
  }
  function sortedRecords(list) {
    const copy = list.slice();
    if (tableSort && columnComparators[tableSort.key]) return copy.sort((a, b) => columnComparators[tableSort.key](a, b, tableSort.dir));
    return copy.sort(comparators[currentSort()]);
  }
  function matches(record) {
    const [name, city, route, toilet, pad] = controls.map(control => normalize(control.value));
    const country = $('country-filter').value;
    return normalize(record.operator_name).includes(name)
      && normalize(record.location_city).includes(city)
      && (!route || routeList(record).some(item => normalize(item) === route))
      && (!country || record.location_country === country)
      && (!toilet || normalize(record.private_toilet) === toilet)
      && (!pad || normalize(record.sleeping_pad_included) === pad)
      && (!$('picks-filter').checked || isPick(record))
      && (!$('shortlist-filter').checked || selected.has(record.id));
  }
  function applyFilters() {
    const shown = sortedRecords(records.filter(matches));
    visibleIds = shown.map(record => record.id);
    const visible = new Set(visibleIds);
    cards.forEach(card => { card.hidden = !visible.has(card.dataset.operatorId); });
    const list = $('operator-list');
    shown.forEach(record => list.append(cardById.get(record.id)));
    $('result-count').textContent = shown.length + ' of ' + records.length + ' operators shown';
    $('empty-results').hidden = shown.length !== 0;
    if (view === 'table') renderTable(shown); else tableDirty = true;
    applyView();
    writeUrl();
  }
  function element(tag, text, className) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (className) node.className = className;
    return node;
  }
  function pickClimb(record) { return PICK_CLIMBS[record.operator_name] || 'Doug climbed with ' + record.operator_name; }
  function dougPickBadge(record) {
    const badge = element('span', undefined, 'doug-pick');
    const climb = record ? pickClimb(record) : 'Doug climbed with this operator';
    badge.title = climb;
    const star = element('span', '★');
    star.setAttribute('aria-hidden', 'true');
    const sr = element('span', climb + '. This is a personal recommendation, not a quality rating.', 'sr-only');
    badge.append(star, document.createTextNode(' Doug’s pick'), sr);
    return badge;
  }
  function removeButton(record, compact = false) {
    const button = element('button', compact ? '×' : 'Remove from comparison', compact ? 'chip-remove' : 'text-button');
    button.type = 'button'; button.dataset.remove = record.id;
    button.setAttribute('aria-label', 'Remove ' + record.operator_name + ' from shortlist');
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
    table.append(element('caption', chosen.length + ' selected operators · source-scoped research, not quality scores'));
    const head = element('thead'), headRow = element('tr');
    const corner = element('th','Compare the details'); corner.scope = 'col'; headRow.append(corner);
    chosen.forEach(record => {
      const th = element('th'); th.scope = 'col';
      const link = element('a', record.operator_name); link.href = record.website_url; link.target = '_blank'; link.rel = 'noopener noreferrer';
      th.append(link);
      if (isPick(record)) th.append(dougPickBadge(record));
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

  /* ---------- Country dropdown ---------- */
  function fillCountries() {
    const select = $('country-filter');
    const countries = [...new Set(records.map(record => record.location_country).filter(Boolean))];
    const first = COUNTRY_FIRST.filter(country => countries.includes(country));
    const rest = countries.filter(country => !COUNTRY_FIRST.includes(country)).sort(collator.compare);
    [...first, ...rest].forEach(country => {
      const option = element('option', country + ' (' + records.filter(record => record.location_country === country).length + ')');
      option.value = country; select.append(option);
    });
  }

  /* ---------- Collapsible "What climbers say" ---------- */
  function setCommunity(card, open) {
    const button = card.querySelector('[data-community-toggle]');
    const body = card.querySelector('.community-body');
    if (!button || !body) return;
    button.setAttribute('aria-expanded', String(open));
    button.querySelector('.community-toggle-label').textContent = open ? 'Hide what climbers say' : 'Show what climbers say';
    body.hidden = !open;
  }
  function setupCommunity() {
    cards.forEach(card => setCommunity(card, false));
  }

  /* ---------- Table view ---------- */
  const TABLE_COLUMNS = [
    ['name','Operator'], ['country','Based in'], ['city','City'], ['routes','Routes offered'], ['group','Group size'],
    ['toilet','Private toilet'], ['pad','Sleeping pad'], ['kpap','KPAP partner'], ['feedback','Feedback sources'], ['pick','Doug’s pick']
  ];
  function cellValue(record, key) {
    switch (key) {
      case 'country': return record.location_country || 'Unknown';
      case 'city': return record.location_city || 'Unknown';
      case 'routes': return routeList(record).join(', ') || 'Unknown';
      case 'group': return group(record);
      case 'toilet': return record.private_toilet || 'unknown';
      case 'pad': return record.sleeping_pad_included || 'unknown';
      case 'kpap': return record.kpap_partner === 'yes' ? 'listed' : 'not listed';
      case 'feedback': return String(number(record.community_mention_count) || 0);
      case 'pick': return isPick(record) ? '★ Doug’s pick' : '';
      default: return record.operator_name;
    }
  }
  function detailList(record) {
    const dl = element('dl', undefined, 'row-detail-facts');
    const add = (label, value) => { const wrap = element('div'); wrap.append(element('dt', label), element('dd', value)); dl.append(wrap); };
    add('Website', '');
    const site = dl.lastChild.querySelector('dd'), link = element('a', record.website_url);
    link.href = record.website_url; link.target = '_blank'; link.rel = 'noopener noreferrer'; site.append(link);
    add('Published business email', record.email || 'Unknown');
    add('Published business phone', record.phone || 'Unknown');
    add('What climbers say', String(record.community_feedback_summary || '').trim() || 'No public climber feedback found in our search. Not a negative finding.');
    add('Research last checked', record.last_verified_date || 'Unknown');
    return dl;
  }
  function sizeRowDetails() {
    const wrap = $('operator-table-wrap');
    const width = Math.max(160, wrap.clientWidth - 32);
    wrap.querySelectorAll('.row-detail-inner').forEach(inner => { inner.style.width = width + 'px'; });
  }
  function renderTable(shown) {
    const wrap = $('operator-table-wrap');
    const table = element('table', undefined, 'operator-table');
    table.append(element('caption', shown.length + ' operators · select a row to see details · column headings sort the table', 'sr-only'));
    const head = element('thead'), headRow = element('tr');
    TABLE_COLUMNS.forEach(([key, label]) => {
      const th = element('th'); th.scope = 'col'; th.dataset.column = key;
      const active = tableSort && tableSort.key === key;
      th.setAttribute('aria-sort', active ? (tableSort.dir === 1 ? 'ascending' : 'descending') : 'none');
      const button = element('button', label, 'sort-button'); button.type = 'button'; button.dataset.sortColumn = key;
      button.append(element('span', active ? (tableSort.dir === 1 ? ' ▲' : ' ▼') : '', 'sort-indicator'));
      th.append(button); headRow.append(th);
    });
    head.append(headRow); table.append(head);
    const body = element('tbody');
    shown.forEach(record => {
      const tr = element('tr', undefined, 'operator-row'); tr.dataset.rowId = record.id;
      if (isPick(record)) tr.classList.add('is-pick');
      const open = expandedRows.has(record.id);
      TABLE_COLUMNS.forEach(([key]) => {
        if (key === 'name') {
          const th = element('th'); th.scope = 'row';
          const button = element('button', record.operator_name, 'row-toggle'); button.type = 'button';
          button.dataset.rowToggle = record.id; button.setAttribute('aria-expanded', String(open));
          button.setAttribute('aria-controls', 'row-detail-' + record.id);
          th.append(button); tr.append(th);
        } else {
          const td = element('td', cellValue(record, key)); td.dataset.column = key;
          if (key === 'pick' && isPick(record)) { td.textContent = ''; td.append(dougPickBadge(record)); }
          tr.append(td);
        }
      });
      body.append(tr);
      const detail = element('tr', undefined, 'row-detail'); detail.id = 'row-detail-' + record.id; detail.hidden = !open;
      const td = element('td'); td.colSpan = TABLE_COLUMNS.length;
      const inner = element('div', undefined, 'row-detail-inner');
      inner.append(element('p', record.operator_name, 'row-detail-title'));
      if (isPick(record)) inner.append(element('p', 'Doug’s note: ' + pickClimb(record).replace(/^Doug climbed/, 'Doug climbed') + '.', 'doug-note'));
      inner.append(detailList(record));
      const actions = element('div', undefined, 'row-detail-actions');
      const jump = element('button', 'Open full card', 'button secondary'); jump.type = 'button'; jump.dataset.openCard = record.id;
      const shortlist = element('button', selected.has(record.id) ? '✓ Shortlisted · remove' : '+ Add to shortlist', 'button secondary');
      shortlist.type = 'button'; shortlist.dataset.select = record.id; shortlist.setAttribute('aria-pressed', String(selected.has(record.id)));
      shortlist.setAttribute('aria-label', (selected.has(record.id) ? 'Remove ' : 'Add ') + record.operator_name + (selected.has(record.id) ? ' from' : ' to') + ' shortlist');
      actions.append(jump, shortlist); inner.append(actions);
      td.append(inner); detail.append(td); body.append(detail);
    });
    table.append(body);
    wrap.replaceChildren(table);
    if (!shown.length) wrap.append(element('p', 'No operators match these filters.', 'notice'));
    sizeRowDetails();
  }
  function applyView() {
    const table = view === 'table';
    if (table && tableDirty) { renderTable(visibleIds.map(id => byId.get(id))); tableDirty = false; }
    $('operator-list').hidden = table;
    $('operator-table-wrap').hidden = !table;
    $('view-cards').setAttribute('aria-pressed', String(!table));
    $('view-table').setAttribute('aria-pressed', String(table));
  }
  function setView(next) { view = next === 'table' ? 'table' : 'cards'; applyView(); writeUrl(); }
  function openCard(id) {
    const card = cardById.get(id);
    if (!card) return;
    view = 'cards'; applyView(); writeUrl();
    if (card.scrollIntoView) card.scrollIntoView({ block: 'start' });
    const heading = card.querySelector('h3 a');
    if (heading) heading.focus({ preventScroll: true });
  }

  /* ---------- CSV export ---------- */
  const CSV_COLUMNS = [
    ['Operator', r => r.operator_name], ['Website', r => r.website_url], ['City', r => r.location_city], ['Company based in (country)', r => r.location_country],
    ['Published business email', r => r.email], ['Published business phone', r => r.phone], ['Routes offered', r => routeList(r).join('; ')],
    ['Published group size', r => group(r) === 'Unknown' ? '' : group(r)], ['Private toilet offered', r => r.private_toilet], ['Sleeping pad included', r => r.sleeping_pad_included],
    ['KPAP partner', r => r.kpap_partner === 'yes' ? 'listed' : 'not listed'], ['Doug’s pick', r => isPick(r) ? 'yes' : ''],
    ['What climbers say (summary)', r => r.community_feedback_summary], ['Community sources', r => String(r.community_sources || '').split('|').map(u => u.trim()).filter(Boolean).join(' ')],
    ['Research last checked', r => r.last_verified_date]
  ];
  function csvCell(value) {
    let text = String(value == null ? '' : value);
    // Neutralize spreadsheet formulas in exported text.
    // Phone numbers start with '+' and group ranges use digits, so only guard text that could be a formula.
    if (/^[=@\t\r]/.test(text) || (/^[+\-]/.test(text) && !/^[+\d\s().;,\-\/|«»]+$/.test(text))) text = "'" + text;
    return /[",\r\n]/.test(text) ? '"' + text.replace(/"/g, '""') + '"' : text;
  }
  function toCsv(list) {
    const lines = [CSV_COLUMNS.map(([label]) => csvCell(label)).join(',')];
    list.forEach(record => lines.push(CSV_COLUMNS.map(([, get]) => csvCell(get(record))).join(',')));
    return '\uFEFF' + lines.join('\r\n') + '\r\n';
  }
  function download(filename, text) {
    const blob = new Blob([text], { type: 'text/csv;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const link = element('a'); link.href = url; link.download = filename; link.hidden = true;
    document.body.append(link); link.click(); link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  function exportFiltered() {
    const list = visibleIds.map(id => byId.get(id));
    if (!list.length) { announce('No operators match these filters, so there is nothing to download.'); return; }
    download('kilimanjaro-operators.csv', toCsv(list));
    announce('Downloading ' + list.length + ' operators as CSV.');
  }
  function exportShortlist() {
    const list = sortedRecords([...selected].map(id => byId.get(id)));
    if (!list.length) { announce('Your shortlist is empty.'); return; }
    download('kilimanjaro-shortlist.csv', toCsv(list));
    announce('Downloading ' + list.length + ' shortlisted operators as CSV.');
  }

  /* ---------- URL state ---------- */
  const URL_FIELDS = [['q','name-filter'], ['city','city-filter'], ['route','route-filter'], ['country','country-filter'], ['toilet','toilet-filter'], ['pad','pad-filter'], ['sort','sort-select']];
  function writeUrl() {
    if (!window.history || !window.history.replaceState) return;
    const params = new URLSearchParams();
    URL_FIELDS.forEach(([key, id]) => {
      const value = $(id).value;
      if (value && !(key === 'sort' && value === DEFAULT_SORT)) params.set(key, value);
    });
    if (tableSort) params.set('col', tableSort.key + '.' + (tableSort.dir === 1 ? 'asc' : 'desc'));
    if ($('picks-filter').checked) params.set('picks', '1');
    if ($('shortlist-filter').checked) params.set('shortlisted', '1');
    if (view === 'table') params.set('view', 'table');
    const qs = params.toString();
    try { window.history.replaceState(null, '', window.location.pathname + (qs ? '?' + qs : '') + window.location.hash); } catch (_) { /* ignore */ }
  }
  function readUrl() {
    let params;
    try { params = new URLSearchParams(window.location.search); } catch (_) { return; }
    URL_FIELDS.forEach(([key, id]) => {
      if (!params.has(key)) return;
      const control = $(id), value = params.get(key);
      if (control.tagName === 'SELECT') {
        const option = [...control.options].find(item => normalize(item.value) === normalize(value));
        if (option) control.value = option.value;
      } else control.value = value;
    });
    if (params.get('picks') === '1') $('picks-filter').checked = true;
    if (params.get('shortlisted') === '1') $('shortlist-filter').checked = true;
    if (params.get('view') === 'table') view = 'table';
    const col = params.get('col');
    if (col) {
      const [key, dir] = col.split('.');
      if (columnComparators[key]) tableSort = { key, dir: dir === 'desc' ? -1 : 1 };
    }
  }

  function render() {
    $('shortlist-count').textContent = selected.size + ' / ' + LIMIT;
    $('clear-shortlist').disabled = selected.size === 0;
    $('download-shortlist-csv').disabled = selected.size === 0;
    $('compare-button').disabled = selected.size < 2 || selected.size > LIMIT;
    $('compare-button').textContent = selected.size ? 'Compare ' + selected.size + ' selected' : 'Compare selected';
    const list = $('shortlist-items'); list.replaceChildren();
    [...selected].forEach(id => {
      const record = byId.get(id), li = element('li',undefined,'shortlist-chip');
      const name = element('span',record.operator_name); name.title = record.operator_name;
      li.append(name);
      if (isPick(record)) li.append(dougPickBadge(record));
      li.append(removeButton(record,true)); list.append(li);
    });
    cards.forEach(card => {
      const button = card.querySelector('[data-select]'), record = byId.get(card.dataset.operatorId), active = selected.has(record.id);
      button.setAttribute('aria-pressed',String(active));
      button.setAttribute('aria-label', (active ? 'Remove ' : 'Add ') + record.operator_name + (active ? ' from' : ' to') + ' shortlist');
      button.textContent = active ? '✓ Shortlisted · remove' : '+ Add to shortlist';
      button.classList.toggle('is-selected',active); card.classList.toggle('is-shortlisted',active);
      card.querySelector('[data-shortlist-link]').hidden = !active;
    });
    tableDirty = true;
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
    announce(byId.get(id).operator_name + (removing ? ' removed from' : ' added to') + ' shortlist. ' + selected.size + ' of ' + LIMIT + ' selected.');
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
        const target = next ? $('shortlist-items').querySelector('[data-remove="' + next + '"]') : $('shortlist-title');
        if (target) { if (!next) target.tabIndex = -1; target.focus(); }
      }
    }
    const toggle = event.target.closest('[data-community-toggle]');
    if (toggle) setCommunity(toggle.closest('.operator-card'), toggle.getAttribute('aria-expanded') !== 'true');
    const sortButton = event.target.closest('[data-sort-column]');
    if (sortButton) {
      const key = sortButton.dataset.sortColumn;
      const defaultDir = ['routes','feedback','pick','kpap'].includes(key) ? -1 : 1;
      tableSort = tableSort && tableSort.key === key ? { key, dir: -tableSort.dir } : { key, dir: defaultDir };
      applyFilters();
      const again = $('operator-table-wrap').querySelector('[data-sort-column="' + key + '"]');
      if (again) again.focus();
    }
    const rowToggle = event.target.closest('[data-row-toggle]');
    const row = !rowToggle && !event.target.closest('a,button') ? event.target.closest('.operator-row') : null;
    const rowId = rowToggle ? rowToggle.dataset.rowToggle : row ? row.dataset.rowId : null;
    if (rowId) {
      if (expandedRows.has(rowId)) expandedRows.delete(rowId); else expandedRows.add(rowId);
      renderTable(visibleIds.map(id => byId.get(id)));
      const again = $('operator-table-wrap').querySelector('[data-row-toggle="' + rowId + '"]');
      if (again) again.focus();
    }
    const cardButton = event.target.closest('[data-open-card]');
    if (cardButton) openCard(cardButton.dataset.openCard);
  });
  controls.forEach(control => { control.addEventListener('input',applyFilters); control.addEventListener('change',applyFilters); });
  ['country-filter','picks-filter','shortlist-filter'].forEach(id => $(id).addEventListener('change',applyFilters));
  $('sort-select').addEventListener('change', () => { tableSort = null; applyFilters(); });
  $('view-cards').addEventListener('click', () => setView('cards'));
  $('view-table').addEventListener('click', () => { setView('table'); sizeRowDetails(); });
  window.addEventListener('resize', () => { if (view === 'table') sizeRowDetails(); });
  $('download-csv').addEventListener('click', exportFiltered);
  $('download-shortlist-csv').addEventListener('click', exportShortlist);
  form.addEventListener('submit',event => event.preventDefault());
  $('reset-filters').addEventListener('click',() => { form.reset(); tableSort = null; applyFilters(); });
  $('clear-shortlist').addEventListener('click',() => {
    selected.clear(); save(); render(); announce('Shortlist cleared. Filters are unchanged.'); $('shortlist-title').tabIndex = -1; $('shortlist-title').focus();
  });
  $('compare-button').addEventListener('click',() => {
    if (selected.size < 2 || selected.size > LIMIT) { announce('Choose two to four operators before comparing.'); return; }
    comparisonOpen = true; renderComparison(); $('compare-title').focus();
  });
  $('close-compare').addEventListener('click',() => { comparisonOpen = false; renderComparison(); $('compare-button').focus(); });
  document.querySelectorAll('[data-js]').forEach(node => { node.hidden = false; });
  document.documentElement.classList.add('js');
  fillCountries(); setupCommunity(); readUrl(); render();
})();
