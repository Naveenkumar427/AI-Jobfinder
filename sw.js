/* AI Career Agent service worker: lets the site be installed on a phone or desktop ("Add to Home screen"). */
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
