/* Search the displayed feature fields and their Essentia group context.
   The shared calculation note is shown with matching frame-based groups. */
(() => {
  const input = document.getElementById('dictionary-query');
  const clear = document.getElementById('clear-search');
  const rows = [...document.querySelectorAll('[data-variable]')];
  const groups = [...document.querySelectorAll('.dictionary-group')];
  const frameNote = document.getElementById('frame-note');
  const normalize = value => value.normalize('NFKC').toLowerCase()
    .replace(/(\d),(?=\d{3}(?:\D|$))/g, '$1').replace(/[–—−]/g, '-').replace(/[_\s]+/g, ' ').trim();
  const index = rows.map(row => {
    const group = row.closest('.dictionary-group');
    const context = [...group.querySelectorAll('.group-heading h3, .group-description')]
      .map(element => element.textContent);
    const fields = [...row.querySelectorAll('[data-label]')].map(cell => cell.textContent);
    return {row, text: normalize([...fields, ...context].join(' '))};
  });

  function filter() {
    const query = normalize(input.value);
    let visible = 0;
    index.forEach(item => {
      item.row.hidden = !item.text.includes(query);
      if (!item.row.hidden) visible++;
    });
    groups.forEach(group => {
      group.hidden = ![...group.querySelectorAll('[data-variable]')].some(row => !row.hidden);
    });
    frameNote.hidden = !groups.some(group => group.dataset.frame === 'true' && !group.hidden);
    document.getElementById('search-count').textContent = `${visible} of ${rows.length} variables`;
    document.getElementById('no-results').hidden = visible !== 0;
    clear.disabled = input.value.length === 0;
  }
  function reset() {
    input.value = '';
    filter();
  }
  input.addEventListener('input', filter);
  input.addEventListener('keydown', event => {
    if (event.key === 'Escape') reset();
  });
  clear.addEventListener('click', () => {reset(); input.focus();});

  // A permalink or group jump always reveals its target, even after filtering.
  function revealHash() {
    let id;
    try { id = decodeURIComponent(location.hash.slice(1)); } catch { return; }
    const target = document.getElementById(id);
    if (target && (target.matches('[data-variable], .dictionary-group'))) {
      reset();
      target.scrollIntoView({block: 'start'});
    }
  }
  document.querySelector('.dictionary-outline').addEventListener('click', event => {
    if (event.target.closest('a')) reset();
  });
  window.addEventListener('hashchange', revealHash);
  document.querySelector('.dictionary-search').hidden = false;
  filter();
  if (location.hash) revealHash();
})();
