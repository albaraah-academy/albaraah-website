// News that end (since 2026-12-07): an item may carry data-until (its «until» in news.json). Past it, the item leaves the
// home page's list (data-live = how many to show) and the next one shows; elsewhere it stays, marked «انتهى».
(function () {
  var now = Date.now();
  var past = function (el, name) { var t = Date.parse(el.getAttribute(name)); return !isNaN(t) && t <= now; };
  var over = function (el) { return past(el, 'data-until'); };
  document.querySelectorAll('[data-until]').forEach(function (el) {
    if (!over(el)) return;
    if (el.closest('[data-live]')) { el.remove(); return; }
    var date = el.querySelector('.news-date');
    if (date && !date.querySelector('.news-ended')) date.insertAdjacentHTML('beforeend', ' <span class="news-ended">انتهى</span>');
  });
  document.querySelectorAll('[data-live]').forEach(function (list) {
    // A pinned item past its data-pin-until (2026-12-18) steps down behind the urgent and the pinned ones; it did not end.
    Array.prototype.slice.call(list.children).reverse().forEach(function (el) {
      if (!past(el, 'data-pin-until')) return;
      el.removeAttribute('data-pin-until');
      list.insertBefore(el, Array.prototype.find.call(list.children, function (x) { return x !== el && !x.matches('[data-until], [data-pinned], [data-pin-until]'); }) || null);
    });
    var count = +list.getAttribute('data-live') || 3;
    Array.prototype.forEach.call(list.children, function (el, n) { el.hidden = n >= count; });
  });
})();
