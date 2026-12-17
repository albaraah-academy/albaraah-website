// «نسخ الرابط»: copies the news link; the button says so for a moment.
document.addEventListener('click', function (e) {
  var b = e.target.closest && e.target.closest('[data-copy]');
  if (!b) return;
  var done = function () { var t = b.textContent; b.textContent = 'تم النسخ ✓'; setTimeout(function () { b.textContent = t; }, 1800); };
  if (navigator.clipboard) navigator.clipboard.writeText(b.dataset.copy).then(done, function () { prompt('انسخ الرابط:', b.dataset.copy); });
  else prompt('انسخ الرابط:', b.dataset.copy);
});

// مشاهدات الموقع وتفاعله (2026-12-17): every page that has this script also loads the counter (stats.js).
(function () { var s = document.createElement('script'); s.src = '/stats.js?v=2026-12-17'; s.defer = true; document.head.appendChild(s); })();
