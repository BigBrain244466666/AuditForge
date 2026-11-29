'use strict';
// Deliberately no Cache Storage, IndexedDB, background sync or offline writes.
// Only the root navigation has a generic, non-sensitive offline fallback.
self.addEventListener('install', event => event.waitUntil(self.skipWaiting()));
self.addEventListener('activate', event => event.waitUntil(self.clients.claim()));
self.addEventListener('fetch', event => {
  const url = new URL(event.request.url);
  if (event.request.method !== 'GET' || event.request.mode !== 'navigate' ||
      url.origin !== self.location.origin || url.pathname !== '/') return;
  event.respondWith((async () => {
    try { return await fetch(event.request, {cache:'no-store'}); }
    catch (_) {
      return new Response(`<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>AuditForge — offline</title><body style="font:16px system-ui;background:#f2f5f7;color:#182b3b;padding:30px;max-width:520px;margin:auto"><h1>AuditForge is offline</h1><p>Reconnect to your AuditForge server to continue. No company documents or edits are available offline.</p><p>If using a local demo, check that the server is running and your device can reach it.</p><a href="/">Try again</a></body></html>`,{status:503,headers:{'Content-Type':'text/html; charset=utf-8','Cache-Control':'no-store'}});
    }
  })());
});
