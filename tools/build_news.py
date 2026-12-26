"""Builds the news from news.json (newest first):
- news/<slug>.html: one page per item, with its own share picture and share buttons;
- news/index.html: «كل الأخبار», every item;
- the home page's news block (between <!-- news:start --> and <!-- news:end -->): the three newest.

Each item: slug, when, title, summary, image (/assets/…), share_image (/assets/… 1200×630, optional), image_alt, body (paragraphs; <strong> allowed),
until (optional, since 2026-12-07: '2026-12-10T20:00:00+03:00'). An item past its «until» leaves the home page and the one before
it shows again; news.js checks this in the visitor's browser, so nothing has to be rebuilt when it ends. The item keeps its page and
its place in «كل الأخبار», marked «انتهى». An item without «until» stays; the portal follows the same rule.
pinned (optional, true; since 2026-12-07): a standing announcement (registration). Home page order: the urgent items still running
(those with «until»), then the pinned ones, then the rest, each in news.json's order; the portal shows the first of that order.
fixed (optional, true; since 2026-12-19, registration): the main announcement. It has its own card above the news on the home page,
whatever is published after it, and is not one of the three news items there; pinned too since 2026-12-23 (the user), so the portal's card shows it;
news to show there before it gets pinned with a pin_until and stands above it in news.json.
video (optional, since 2026-12-11): {"src": "/media/….mp4", "poster": "/assets/….jpg", "title": "…"}; shown on the item's page
after its text, with controls, never autoplay (the file stays under Cloudflare Pages' 25 MiB limit).
image_small (written here, since 2026-12-26): the portal's card shows a copy 400 px wide, assets/small/<slug>.jpg, made from the item's
picture, so a weak connection loads some 25 KB instead of 150; the site itself keeps the full picture.
Run:  python tools/build_news.py   (then preview, commit and push)."""
import html
import io
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
SITE = 'https://albaraah.org'
NAME = 'أكاديمية البراءة التعليمية'
esc = html.escape
HOME_COUNT = 3
SMALL_WIDTH = 400


def ended(item, now=None):
    """Past its «until» (an unreadable one never ends an item)."""
    try:
        return datetime.fromisoformat(item['until']) <= (now or datetime.now(timezone.utc))
    except (KeyError, TypeError, ValueError):
        return False


def home_order(items):
    """Urgent (with «until») first, then pinned, then the rest; a stable sort keeps news.json's order within each."""
    return sorted(items, key=lambda i: 0 if i.get('until') else 1 if pinned(i) else 2)


def pinned(item, now=None):
    """Pinned, until its «pin_until» if it has one (2026-12-18): from then it is ordinary news; it did not end."""
    try:
        over = datetime.fromisoformat(item['pin_until']) <= (now or datetime.now(timezone.utc))
    except (KeyError, TypeError, ValueError):
        over = False
    return bool(item.get('pinned')) and not over


def until_attr(item):
    pin = (f' data-pin-until="{esc(item["pin_until"])}"' if item.get('pin_until') else ' data-pinned') if pinned(item) else ''
    return (f' data-until="{esc(item["until"])}"' if item.get('until') else '') + pin


def when(item):
    return esc(item['when']) + (' <span class="news-ended">انتهى</span>' if ended(item) else '')


def rel(path):
    """/assets/… whether news.json holds it relative or absolute."""
    return path[len(SITE):] if path.startswith(SITE) else path


def small_copy(item):
    """assets/small/<slug>.jpg for the portal's card; written again only when the picture changed."""
    from PIL import Image, ImageOps
    with Image.open(ROOT / item['image'].lstrip('/')) as im:
        im = ImageOps.exif_transpose(im).convert('RGB')
    im.thumbnail((SMALL_WIDTH, SMALL_WIDTH * 2), Image.LANCZOS)
    out = io.BytesIO()
    im.save(out, 'JPEG', quality=80, optimize=True, progressive=True)
    path = ROOT / 'assets' / 'small' / f"{item['slug']}.jpg"
    path.parent.mkdir(exist_ok=True)
    if not path.exists() or path.read_bytes() != out.getvalue():
        path.write_bytes(out.getvalue())
    return f"{SITE}/assets/small/{item['slug']}.jpg"


def url(item):
    return f"{SITE}/news/{item['slug']}"


def share(item, pad):
    wa = 'https://wa.me/?text=' + quote(f"{item['title']} — {NAME}\n{url(item)}")
    fb = 'https://www.facebook.com/sharer/sharer.php?u=' + quote(url(item), safe='')
    p = ' ' * pad
    return (f'{p}<div class="share">\n{p}  <span>شاركوا الخبر:</span>\n'
            f'{p}  <a class="share-btn share-wa" href="{esc(wa)}" target="_blank" rel="noopener">واتساب</a>\n'
            f'{p}  <a class="share-btn share-fb" href="{esc(fb)}" target="_blank" rel="noopener">فيسبوك</a>\n'
            f'{p}  <button type="button" class="share-btn share-copy" data-copy="{url(item)}">نسخ الرابط</button>\n{p}</div>')


def head(title, description, canonical, image, kind='website', w=1200, h=630):
    return f'''<!doctype html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(title)} | {NAME}</title>
  <meta name="description" content="{esc(description)}">
  <link rel="canonical" href="{canonical}">
  <meta property="og:type" content="{kind}">
  <meta property="og:url" content="{canonical}">
  <meta property="og:site_name" content="{NAME}">
  <meta property="og:title" content="{esc(title)}">
  <meta property="og:description" content="{esc(description)}">
  <meta property="og:image" content="{SITE}{image}">
  <meta property="og:image:width" content="{w}">
  <meta property="og:image:height" content="{h}">
  <meta property="og:locale" content="ar_SY">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="theme-color" content="#a9612c">
  <link rel="icon" href="/assets/favicon.png" type="image/png">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Amiri:wght@700&family=Cairo:wght@400;600;700;800;900&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="/styles.css?v=2026-12-19-fixed">
</head>
<body>
  <header class="site-header">
    <div class="wrap header-row">
      <a class="brand" href="/">
        <img src="/assets/academy.jpg" alt="شعار {NAME}" width="52" height="52">
        <span><strong>{NAME}</strong><small>سوريا · حلب · الباب</small></span>
      </a>
      <nav class="sub-nav" aria-label="صفحات الموقع">
        <a href="/news/">الأخبار</a>
        <a href="/school">المدرسة</a>
        <a href="/institute">المعهد القرآني</a>
        <a href="/courses">الدورات</a>
        <a href="/albums/">📸 الألبومات</a>
        <a href="/honour/">🏆 لوحة الشرف</a>
        <a class="btn btn-outline" href="/">الرئيسية</a>
      </nav>
    </div>
  </header>
'''


FOOT = f'''  <footer class="site-footer">
    <div class="wrap footer-row">
      <p>© 2026 {NAME}</p>
      <p><a href="/">الصفحة الرئيسية</a> · <a href="https://portal.albaraah.org/" target="_blank" rel="noopener">بوابة المدرسة</a></p>
    </div>
  </footer>
  <script src="/share.js"></script>
  <script src="/news.js"></script>
</body>
</html>
'''


def card(item, pad, heading='h3', hidden=False):
    p = ' ' * pad
    return (f'{p}<article class="news-item"{until_attr(item)}{" hidden" if hidden else ""}>\n'
            f'{p}  <a href="/news/{item["slug"]}"><img src="{item["image"]}" alt="{esc(item.get("image_alt", ""))}" loading="lazy"></a>\n'
            f'{p}  <div class="news-body">\n'
            f'{p}    <p class="news-date">{when(item)}</p>\n'
            f'{p}    <{heading}><a href="/news/{item["slug"]}">{esc(item["title"])}</a></{heading}>\n'
            f'{p}    <p>{esc(item["summary"])}</p>\n'
            f'{p}    <p><a class="news-more" href="/news/{item["slug"]}">اقرأ الخبر ←</a></p>\n'
            f'{share(item, pad + 4)}\n'
            f'{p}  </div>\n{p}</article>')


def fixed_card(item):
    """The main announcement's card, above the home page's news («fixed»: true)."""
    wa = 'https://wa.me/963962899395?text=' + quote('السلام عليكم، أريد الاستفسار عن التسجيل')
    tour = '\n            <a class="btn btn-outline" href="/school#video">🎬 جولة في المدرسة</a>' if item.get('video') else ''
    return f'''        <div class="fixed-card">
          <a class="fixed-pic" href="/news/{item["slug"]}"><img src="{item["image"]}" alt="{esc(item.get("image_alt", ""))}" width="800" height="1000"></a>
          <div class="fixed-body">
            <p class="fixed-tag">📌 التسجيل مفتوح</p>
            <h2><a href="/news/{item["slug"]}">{esc(item["title"])}</a></h2>
            <p>{esc(item["summary"])}</p>
            <p class="fixed-actions">
            <a class="btn btn-gold" href="{wa}" target="_blank" rel="noopener">سجّل الآن عبر واتساب</a>{tour}
            </p>
            <p><a class="news-more" href="/news/{item["slug"]}">تفاصيل التسجيل ←</a></p>
          </div>
        </div>
'''


def main():
    data = json.loads((ROOT / 'news.json').read_text(encoding='utf-8'))
    items = data['items']
    for item in items:
        item['image'] = rel(item['image'])
        if item.get('share_image'):
            item['share_image'] = rel(item['share_image'])
    (ROOT / 'news').mkdir(exist_ok=True)
    for item in items:
        img = item.get('share_image') or item['image']
        body = '\n'.join(f'      <p>{p}</p>' for p in item.get('body') or [item['summary']])
        v = item.get('video')
        if v:
            body += (f'\n      <figure class="news-video">\n'
                     f'        <video controls preload="metadata" playsinline poster="{v["poster"]}" title="{esc(v.get("title", ""))}">\n'
                     f'          <source src="{v["src"]}" type="video/mp4">\n        </video>\n'
                     + (f'        <figcaption>{esc(v["title"])}</figcaption>\n' if v.get('title') else '') +
                     '      </figure>')
        page = (head(item['title'], item['summary'], url(item), img, 'article') +
                f'''  <main class="section">
    <article class="wrap news-page"{until_attr(item)}>
      <p class="eyebrow">أخبارنا</p>
      <p class="news-date">{when(item)}</p>
      <h1>{esc(item["title"])}</h1>
      <img class="news-hero" src="{item["image"]}" alt="{esc(item.get("image_alt", ""))}">
{body}
{share(item, 6)}
    </article>
  </main>
''' + FOOT)
        (ROOT / 'news' / f'{item["slug"]}.html').write_text(page, encoding='utf-8')
    archive = (head('كل الأخبار', f'أخبار {NAME} وأنشطة طلابها.', f'{SITE}/news/', '/assets/share.jpg') +
               '  <main class="section">\n    <div class="wrap">\n      <p class="eyebrow">أخبارنا</p>\n      <h1>كل الأخبار</h1>\n      <div class="news-list">\n' +
               '\n'.join(card(i, 8, 'h2') for i in items) + '\n      </div>\n    </div>\n  </main>\n' + FOOT)
    (ROOT / 'news' / 'index.html').write_text(archive, encoding='utf-8')
    home = ROOT / 'index.html'
    s = home.read_text(encoding='utf-8')
    a, b = s.index('<!-- fixed:start -->'), s.index('<!-- fixed:end -->')
    s = s[:a] + '<!-- fixed:start -->\n' + ''.join(fixed_card(i) for i in items if i.get('fixed') and not ended(i)) + '        ' + s[b:]
    a, b = s.index('<!-- news:start -->'), s.index('<!-- news:end -->')
    more = '\n          <p class="center"><a class="btn btn-outline" href="/news/">كل الأخبار</a></p>'
    # The home page: every item still running, the first three shown; news.js drops those that end later and shows the next.
    live = home_order([i for i in items if not ended(i) and not i.get('fixed')])
    block = (f'<!-- news:start -->\n        <div class="news-list" data-live="{HOME_COUNT}">\n' +
             '\n'.join(card(i, 10, hidden=n >= HOME_COUNT) for n, i in enumerate(live)) + '\n        </div>' + more + '\n        ')
    home.write_text(s[:a] + block + s[b:], encoding='utf-8')
    # news.json keeps an absolute link and picture for the portal's card.
    for item in items:
        item['link'] = url(item)
        item['image_small'] = small_copy(item)
        item['image'] = SITE + item['image']          # the portal shows pictures of the site only, by full address
    (ROOT / 'news.json').write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    # The sitemap lists the home page, the archive and every news page, so Google finds a new item by itself.
    from datetime import date
    today = date.today().isoformat()
    urls = [(f'{SITE}/', today), (f'{SITE}/news/', today)] + [(url(i), i.get('date') or today) for i in items]
    from build_pages import page_urls            # albums, honour board, the three entrances (since 2026-12-13)
    urls += [(u, d or today) for u, d in page_urls()]
    lines = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    lines += [f'  <url><loc>{u}</loc><lastmod>{d}</lastmod></url>' for u, d in urls]
    (ROOT / 'sitemap.xml').write_text('\n'.join(lines + ['</urlset>']) + '\n', encoding='utf-8')
    print(len(items), 'news items built')


if __name__ == '__main__':
    main()
