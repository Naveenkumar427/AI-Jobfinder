/* ============ Site set-up: job sources, loading saved data, offline support ============ */
Object.assign(SOURCE_NAME, { adzuna: 'Adzuna', remotive: 'Remotive', greenhouse: 'Greenhouse', lever: 'Lever' });
// Tests and local development point the job feeds at a mock; the live site uses the public APIs.
Object.assign(FEED_API, CONFIG.FEED_API || {});
if (Array.isArray(CONFIG.BOARDS)) BOARD_DIRECTORY.splice(0, BOARD_DIRECTORY.length, ...CONFIG.BOARDS);

const relTime = iso => { if (!iso) return 'never'; const m = Math.round((Date.now() - new Date(iso)) / 60000); if (m < 1) return 'just now'; if (m < 60) return m + ' min ago'; const h = Math.round(m / 60); if (h < 48) return h + ' h ago'; return Math.round(h / 24) + ' days ago'; };

async function loadAndEnter() {
  let target = {};
  try { target = await Store.load(); }
  catch (e) {
    console.warn('load failed', e);
    S.loadError = 'Your saved data could not be loaded (' + String((e && e.message) || e) + ')'; S.mode = 'error'; return render();
  }
  S.loadError = ''; S.loadNote = '';
  Store.apply(target);
  if (S.settings.theme) { lsSet('aca:theme', S.settings.theme); Theme.apply(S.settings.theme); } else { const lt = lsGet('aca:theme'); if (lt) S.settings.theme = lt; }
  S.mode = S.realMode;
  const purged = purgeSampleData();
  for (const j of Object.values(S.jobs)) {
    if (j.stage === 'Approved') await invalidateIfChanged(j, 'the approval expired');
    if (S.mode === 'local') ((j.app && j.app.interviews) || []).forEach(iv => { const h = (new Date(iv.at) - Date.now()) / 3600e3; if (h > 0 && h < 72 && !iv.notified) { iv.notified = true; notify('interview', `${j.company}: ${iv.type || 'interview'} on ${fmtDT(iv.at)}`, j.id); save.job(j); } });
  }
  render();
  if (purged) toast(`Removed ${purged} sample record${purged === 1 ? '' : 's'} left over from the earlier version.`);
}
ACT['retry-load'] = async () => { S.mode = 'loading'; render(); await loadAndEnter(); };

function registerSW() { if ('serviceWorker' in navigator && /^https?:$/.test(location.protocol)) navigator.serviceWorker.register('sw.js').catch(e => console.warn('service worker', e)); }
