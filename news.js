// News that end (since 2026-12-07): an item may carry data-until (its «until» in news.json). Past it, the item leaves the
// home page's list (data-live = how many to show) and the next one shows; elsewhere it stays, marked «انتهى».
(function () {
  var now = Date.now();
  var over = function (el) { var t = Date.parse(el.getAttribute('data-until')); return !isNaN(t) && t <= now; };
  document.querySelectorAll('[data-until]').forEach(function (el) {
    if (!over(el)) return;
    if (el.closest('[data-live]')) { el.remove(); return; }
    var date = el.querySelector('.news-date');
    if (date && !date.querySelector('.news-ended')) date.insertAdjacentHTML('beforeend', ' <span class="news-ended">انتهى</span>');
  });
  document.querySelectorAll('[data-live]').forEach(function (list) {
    var count = +list.getAttribute('data-live') || 3;
    Array.prototype.forEach.call(list.children, function (el, n) { el.hidden = n >= count; });
  });
})();
