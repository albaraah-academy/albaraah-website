// An album page (since 2026-12-13): a photo opens large; arrows, keys and a swipe move between photos; a click outside closes.
// Without this script the links still open each photo by itself.
(function () {
  var viewer = document.getElementById('viewer'), grid = document.querySelector('[data-album]');
  if (!viewer || !grid || !viewer.showModal) return;
  var big = viewer.querySelector('img'), count = viewer.querySelector('.viewer-count'), caption = viewer.querySelector('.viewer-caption');
  var links = [].slice.call(grid.querySelectorAll('a.album-photo')), current = 0, startX = null;
  function show(i) {
    current = (i + links.length) % links.length;
    big.src = links[current].href;
    big.alt = links[current].querySelector('img').alt;
    count.textContent = (current + 1) + ' / ' + links.length;
    var cap = links[current].querySelector('.album-caption');               // the name under a photo (honour ceremony, 2026-12-16)
    if (caption) caption.textContent = cap ? cap.textContent : '';
    var next = new Image(); next.src = links[(current + 1) % links.length].href;   // the next photo loads in advance
  }
  links.forEach(function (a, n) {
    a.addEventListener('click', function (e) { e.preventDefault(); show(n); viewer.showModal(); });
  });
  viewer.querySelector('.viewer-next').addEventListener('click', function (e) { e.stopPropagation(); show(current + 1); });
  viewer.querySelector('.viewer-prev').addEventListener('click', function (e) { e.stopPropagation(); show(current - 1); });
  viewer.querySelector('.viewer-close').addEventListener('click', function () { viewer.close(); });
  viewer.addEventListener('click', function (e) { if (e.target === viewer) viewer.close(); });
  big.addEventListener('click', function () { show(current + 1); });
  document.addEventListener('keydown', function (e) {
    if (!viewer.open) return;
    if (e.key === 'ArrowLeft') show(current + 1);      // right-to-left: left is «next»
    if (e.key === 'ArrowRight') show(current - 1);
  });
  viewer.addEventListener('touchstart', function (e) { startX = e.touches[0].clientX; }, { passive: true });
  viewer.addEventListener('touchend', function (e) {
    if (startX === null) return;
    var dx = e.changedTouches[0].clientX - startX; startX = null;
    if (Math.abs(dx) > 40) show(current + (dx > 0 ? 1 : -1));
  });
})();
