'use strict';
(() => {
  let promptEvent = null;
  const standalone = () => matchMedia('(display-mode: standalone)').matches || navigator.standalone === true;
  const buttons = () => document.querySelectorAll('.install-app');
  const update = () => buttons().forEach(b => {b.hidden = standalone();});
  function guide() {
    const ua = navigator.userAgent || '';
    const appleMobile = /iPhone|iPad|iPod/.test(ua) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
    const android = /Android/i.test(ua);
    let text;
    if (!window.isSecureContext) text = 'You can use the website now, but installation normally requires HTTPS (or localhost on the server computer). Open the deployed HTTPS URL for installation. A browser shortcut may also be available.';
    else if (appleMobile) text = 'In Safari, tap Share, then Add to Home Screen. If you are inside a different app, open this address in Safari first.';
    else if (android) text = 'In Chrome or a compatible browser, open the menu and choose Install app or Add to Home screen. If installation is unavailable, keep using the browser.';
    else text = 'In Chrome or Edge, look for Install in the address bar or browser menu. On macOS, Safari may offer Add to Dock. If unavailable, use the browser normally.';
    document.querySelector('#installInstructions').textContent = text;
    const dialog = document.querySelector('#installGuide');
    if (!dialog.open) dialog.showModal();
  }
  window.addEventListener('beforeinstallprompt', event => {event.preventDefault();promptEvent=event;update();});
  window.addEventListener('appinstalled', () => {promptEvent=null;update();});
  document.addEventListener('click', async event => {
    if (event.target.closest('#closeInstallGuide')) {document.querySelector('#installGuide').close();return;}
    if (!event.target.closest('.install-app')) return;
    if (!promptEvent) {guide();return;}
    const pending=promptEvent;promptEvent=null;
    try {await pending.prompt();await pending.userChoice;} catch (_) {guide();}
    update();
  });
  const network = () => {document.querySelector('#connectionNotice').hidden=navigator.onLine;};
  window.addEventListener('online',network);window.addEventListener('offline',network);
  document.addEventListener('DOMContentLoaded',()=>{
    update();network();
    if (window.isSecureContext && 'serviceWorker' in navigator) navigator.serviceWorker.register('/service-worker.js',{scope:'/'}).catch(()=>{});
  });
})();
