/* ============ Boot ============ */
window.addEventListener('hashchange', () => {
  const r = route();
  if (r.view === 'job' && S.jobs[r.id] && S.jobs[r.id].fresh) { S.jobs[r.id].fresh = false; save.job(S.jobs[r.id]); }
});
window.addEventListener('beforeunload', e => { if (Store.pending()) { e.preventDefault(); e.returnValue = ''; } });

async function boot() {
  render();
  registerSW();
  try { await Store.init(); } catch (e) { console.warn('storage init', e); S.realMode = 'memory'; }
  await loadAndEnter();
}
boot();
