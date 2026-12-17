// مشاهدات الموقع وتفاعله (since 2026-12-17): the page tells the school's portal that it was opened, so the school sees how
// many read each news item and album. No names and no cookies: the browser keeps a random number to count itself once a day;
// only where the visitor came from (WhatsApp, Facebook, Google, direct) is sent, never the address. Nothing from a third party.
// On a news item or an album: 👍 ❤️ 🌹, one per device, which a second press takes back.
(function () {
  var API = 'https://portal.albaraah.org/api/site/';
  var page = location.pathname.replace(/\.html$/, '').replace(/\/index$/, '').replace(/\/$/, '') || '/';
  if (!/^\/(?:[a-z0-9-]{1,60}(?:\/[a-z0-9-]{1,60})?)?$/.test(page)) return;
  var dev;
  try {
    dev = localStorage.getItem('albaraah-dev');
    if (!dev || !/^[A-Za-z0-9_-]{16,40}$/.test(dev)) {
      var bytes = new Uint8Array(18); crypto.getRandomValues(bytes);
      dev = btoa(String.fromCharCode.apply(null, bytes)).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
      localStorage.setItem('albaraah-dev', dev);
    }
  } catch (e) { return; }
  var host = '';
  try { host = document.referrer ? new URL(document.referrer).hostname : ''; } catch (e) { host = ''; }
  var ref = !host ? 'direct' : /whatsapp|(^|\.)wa\.me$|l\.wl\.co/.test(host) ? 'whatsapp' : /facebook|(^|\.)fb\.(com|me)$/.test(host) ? 'facebook'
    : /(^|\.)google\./.test(host) ? 'google' : host === location.hostname ? 'direct' : 'other';
  var h1 = document.querySelector('main h1, h1');
  var title = (h1 ? h1.textContent : document.title).replace(/\s+/g, ' ').trim().slice(0, 120);
  function send(path, body) {
    return fetch(API + path, { method: 'POST', headers: { 'Content-Type': 'text/plain' }, credentials: 'omit', body: JSON.stringify(body) })
      .then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; });
  }
  var KINDS = [['like', '👍', 'أعجبني'], ['heart', '❤️', 'أحببته'], ['rose', '🌹', 'وردة']];
  var bar = null;
  if (/^\/(news|albums)\/(?!daily$)[a-z0-9-]+$/.test(page)) {
    var main = document.querySelector('main');
    var share = main && main.querySelector('.share');
    var box = share ? share.parentNode : main && (main.querySelector('.wrap') || main);
    if (box) {
      bar = document.createElement('div');
      bar.className = 'react';
      bar.innerHTML = '<span>ما رأيكم؟</span>' + KINDS.map(function (k) {
        return '<button type="button" class="react-btn" data-react="' + k[0] + '" aria-label="' + k[2] + '" aria-pressed="false">' + k[1] + ' <b>0</b></button>';
      }).join('');
      if (share) box.insertBefore(bar, share); else box.appendChild(bar);
    }
  }
  function draw(r) {
    if (!bar || !r || !r.counts) return;
    KINDS.forEach(function (k) {
      var b = bar.querySelector('[data-react="' + k[0] + '"]');
      b.querySelector('b').textContent = r.counts[k[0]] || 0;
      b.setAttribute('aria-pressed', r.mine === k[0] ? 'true' : 'false');
    });
  }
  send('view', { page: page, title: title, dev: dev, ref: ref }).then(draw);
  if (bar) bar.addEventListener('click', function (e) {
    var b = e.target.closest('[data-react]');
    if (!b) return;
    var kind = b.getAttribute('aria-pressed') === 'true' ? null : b.getAttribute('data-react');
    bar.classList.add('busy');
    send('react', { page: page, dev: dev, kind: kind }).then(function (r) { bar.classList.remove('busy'); draw(r); });
  });
})();
