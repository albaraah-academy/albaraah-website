"""Builds the albums, the honour board and the three entrance pages (since 2026-12-13), then the news (build_news.py).

- albums.json  → /albums/ (all albums) and /albums/<slug> (one album: its video, its photos, share buttons).
  Photos come from the foundation's archive (ARCHIVE/<folder>/<file>); each is made once into
  media/albums/<slug>/NN.jpg (1600 px, opens large) and NN-s.jpg (480×360, the grid), plus share.jpg (1200×630).
  Files already made are kept, so a rebuild does not need the archive. Check every photo by hand before adding it
  (nothing private: no papers with names, no car plates, no swimming, no offices).
- honour.json  → /honour/ (لوحة الشرف): terms → lists → students (full names, the user 2026-12-13; ceremony photos 2026-12-16;
  until the user decides otherwise).
- sections.json → /school, /institute, /courses (the three entrances): their text, their albums (album «section»)
  and their news (news item «section»), and their own registration button.
A new album: add it on top of albums.json, run  python tools/build_pages.py , preview, then announce it in news.json.
"""
import json
import sys
from pathlib import Path
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_news as bn  # noqa: E402
from build_news import ROOT, SITE, NAME, esc, head, FOOT  # noqa: E402

ARCHIVE = Path(r'D:\مؤسسة عثمان بن عفان الأكاديمية\مستندات المؤسسة\أرشيف الصور والفيديو')
WA = '963962899395'
SECTION_SLUGS = ('school', 'institute', 'courses')


def load(name):
    return json.loads((ROOT / name).read_text(encoding='utf-8'))


def page_urls():
    """Every page this script makes, for the sitemap (build_news.py calls this)."""
    urls = [(f'{SITE}/albums/', None)] + [(f'{SITE}/albums/{a["slug"]}', a.get('date')) for a in load('albums.json')['albums']]
    if (ROOT / 'honour.json').exists():
        urls.append((f'{SITE}/honour/', None))
    if (ROOT / 'sections.json').exists():
        urls += [(f'{SITE}/{s["slug"]}', None) for s in load('sections.json')['sections']]
    return urls


def share_links(title, link, pad, label='شاركوا الألبوم:'):
    wa = 'https://wa.me/?text=' + quote(f'{title} — {NAME}\n{link}')
    fb = 'https://www.facebook.com/sharer/sharer.php?u=' + quote(link, safe='')
    p = ' ' * pad
    return (f'{p}<div class="share">\n{p}  <span>{label}</span>\n'
            f'{p}  <a class="share-btn share-wa" href="{esc(wa)}" target="_blank" rel="noopener">واتساب</a>\n'
            f'{p}  <a class="share-btn share-fb" href="{esc(fb)}" target="_blank" rel="noopener">فيسبوك</a>\n'
            f'{p}  <button type="button" class="share-btn share-copy" data-copy="{link}">نسخ الرابط</button>\n{p}</div>')


def wa_button(text, label='سجّل الآن عبر واتساب'):
    return f'<a class="btn btn-gold" href="https://wa.me/{WA}?text={quote(text)}" target="_blank" rel="noopener">{label}</a>'


# ------------------------------------------------------------------ photos
def make_photos(album):
    """media/albums/<slug>/NN.jpg + NN-s.jpg for each photo, share.jpg from the cover; returns the list of (large, small)."""
    from PIL import Image, ImageOps
    out = ROOT / 'media' / 'albums' / album['slug']
    out.mkdir(parents=True, exist_ok=True)
    made = []
    # photos: file names in ARCHIVE/<folder>; stills: {"video": full path, "t": seconds} when only a montage is left.
    for n, name in enumerate((album.get('photos') or []) + (album.get('stills') or []), 1):
        big, small = out / f'{n:02d}.jpg', out / f'{n:02d}-s.jpg'
        if not (big.exists() and small.exists()):
            if isinstance(name, dict) and 'file' in name:   # a full path, with a caption (2026-12-16: the honour ceremony)
                im = ImageOps.exif_transpose(Image.open(name['file'])).convert('RGB')
            elif isinstance(name, dict):
                import cv2
                cap = cv2.VideoCapture(name['video'])
                cap.set(cv2.CAP_PROP_POS_MSEC, name['t'] * 1000)
                ok, frame = cap.read()
                if not ok:
                    raise SystemExit(f'no frame at {name["t"]} s in {name["video"]}')
                im = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            elif name.startswith('/'):                # a picture already on the site (/assets/…)
                im = ImageOps.exif_transpose(Image.open(ROOT / name.lstrip('/'))).convert('RGB')
            else:
                im = ImageOps.exif_transpose(Image.open(ARCHIVE / album['folder'] / name)).convert('RGB')
            b = im.copy()
            b.thumbnail((1600, 1600))
            b.save(big, quality=76, optimize=True, progressive=True)
            size, centre = ((360, 480), (0.5, 0.3)) if album.get('portrait') else ((480, 360), (0.5, 0.5))
            ImageOps.fit(im, size, Image.LANCZOS, centering=centre).save(small, quality=72, optimize=True)
        made.append((f'/media/albums/{album["slug"]}/{n:02d}.jpg', f'/media/albums/{album["slug"]}/{n:02d}-s.jpg'))
    share = out / 'share.jpg'
    if not share.exists() and album.get('portrait'):   # tall photos: five side by side make the 1200×630 picture
        sheet = Image.new('RGB', (1200, 630), '#fffdf9')
        pick = album.get('share_photos') or list(range(min(5, len(made))))
        for k, i in enumerate(pick[:5]):
            im = ImageOps.exif_transpose(Image.open(ROOT / made[i][0].lstrip('/'))).convert('RGB')
            sheet.paste(ImageOps.fit(im, (236, 630), Image.LANCZOS, centering=(0.5, 0.3)), (1200 - (k + 1) * 240 + 2, 0))
        sheet.save(share, quality=82, optimize=True)
    if not share.exists():
        Image_ = Image
        cover = cover_path(album, made)
        im = ImageOps.exif_transpose(Image_.open(ROOT / cover.lstrip('/').replace('-s.jpg', '.jpg'))).convert('RGB')
        ImageOps.fit(im, (1200, 630), Image_.LANCZOS, centering=(0.5, 0.4)).save(share, quality=80, optimize=True)
    return made


def cover_path(album, made):
    c = album.get('cover', 0)
    if isinstance(c, str):
        return c
    return made[c][1] if made else album['video']['poster']


# ------------------------------------------------------------------ albums
def album_card(a, cover, pad, count):
    """A big card: the cover with «▶ فيديو» and the photo count on it, the title, the date and «افتح الألبوم»."""
    p = ' ' * pad
    badges = (f'<span class="album-badge">▶ فيديو</span>' if a.get('video') else '') + \
             (f'<span class="album-badge">📷 {count} صورة</span>' if count else '')
    return (f'{p}<a class="album-card" href="/albums/{a["slug"]}">\n'
            f'{p}  <span class="album-cover"><img src="{cover}" alt="{esc(a["title"])}" loading="lazy" width="480" height="360">'
            f'<span class="album-badges">{badges}</span></span>\n'
            f'{p}  <span class="album-meta">{esc(a["when"])}</span>\n'
            f'{p}  <strong>{esc(a["title"])}</strong>\n'
            f'{p}  <span class="album-open">افتح الألبوم ←</span>\n{p}</a>')


def featured_block(a, count, pad):
    """The main album (featured: true, the school's daily life): a wide block of four photos above the other albums."""
    p = ' ' * pad
    thumbs = ''.join(f'<img src="/media/albums/{a["slug"]}/{n:02d}-s.jpg" alt="" loading="lazy" width="480" height="360">'
                     for n in range(1, min(count, 4) + 1))
    return (f'{p}<a class="album-featured" href="/albums/{a["slug"]}">\n'
            f'{p}  <span class="album-featured-photos">{thumbs}</span>\n'
            f'{p}  <span class="album-featured-text">\n'
            f'{p}    <span class="album-meta">📷 {count} صورة · {esc(a["when"])}</span>\n'
            f'{p}    <strong>{esc(a["title"])}</strong>\n'
            f'{p}    <span>{esc(a["summary"])}</span>\n'
            f'{p}    <span class="album-open">شاهد الصور ←</span>\n'
            f'{p}  </span>\n{p}</a>')


def video_block(v, pad):
    p = ' ' * pad
    poster = f' poster="{v["poster"]}"' if v.get('poster') else ''
    return (f'{p}<figure class="news-video">\n'
            f'{p}  <video controls preload="metadata" playsinline{poster} title="{esc(v.get("title", ""))}">\n'
            f'{p}    <source src="{v["src"]}" type="video/mp4">\n{p}  </video>\n'
            + (f'{p}  <figcaption>{esc(v["title"])}</figcaption>\n' if v.get('title') else '') + f'{p}</figure>')


def build_albums(albums):
    covers = {}
    for a in albums:
        made = make_photos(a)
        covers[a['slug']] = (cover_path(a, made), len(made))
        link = f'{SITE}/albums/{a["slug"]}'
        caps = [x.get('caption', '') if isinstance(x, dict) else '' for x in (a.get('photos') or []) + (a.get('stills') or [])]
        w, h = (360, 480) if a.get('portrait') else (480, 360)
        grid = '\n'.join(f'        <a class="album-photo{" tall" if a.get("portrait") else ""}" href="{big}"><img src="{small}" alt="{esc(caps[n - 1] or a["title"] + " – صورة " + str(n))}" loading="lazy" width="{w}" height="{h}">'
                         + (f'<span class="album-caption">{esc(caps[n - 1])}</span>' if caps[n - 1] else '') + '</a>'
                         for n, (big, small) in enumerate(made, 1))
        page = (head(a['title'], a['summary'], link, f'/media/albums/{a["slug"]}/share.jpg', 'article') +
                f'''  <main class="section">
    <article class="wrap album-page">
      <p class="eyebrow"><a href="/albums/">ألبومات الأكاديمية</a></p>
      <p class="news-date">{esc(a["when"])}</p>
      <h1>{esc(a["title"])}</h1>
      <p class="lead">{esc(a["summary"])}</p>
{video_block(a["video"], 6) if a.get("video") else ""}
      <div class="album-grid" data-album>
{grid}
      </div>
{share_links(a["title"], link, 6)}
    </article>
  </main>
  <dialog class="viewer album-viewer" id="viewer" aria-label="عرض الصورة">
    <img alt="">
    <button type="button" class="viewer-close" aria-label="إغلاق">×</button>
    <button type="button" class="viewer-prev" aria-label="الصورة السابقة">›</button>
    <button type="button" class="viewer-next" aria-label="الصورة التالية">‹</button>
    <span class="viewer-count" dir="ltr"></span>
    <span class="viewer-caption"></span>
  </dialog>
  <script src="/album.js?v=2026-12-16"></script>
''' + FOOT)
        (ROOT / 'albums').mkdir(exist_ok=True)
        (ROOT / 'albums' / f'{a["slug"]}.html').write_text(page, encoding='utf-8')
    top = ''.join(featured_block(a, covers[a['slug']][1], 6) + '\n' for a in albums if a.get('featured'))
    cards = '\n'.join(album_card(a, *covers[a['slug']][:1], 8, covers[a['slug']][1]) for a in albums if not a.get('featured'))
    index = (head('ألبومات الأكاديمية', f'صور وفيديوهات من رحلات {NAME} وحفلاتها وأيامها الدراسية.', f'{SITE}/albums/', '/assets/albums-share.jpg') +
             f'''  <main class="section">
    <div class="wrap">
      <p class="eyebrow">من يومياتنا</p>
      <h1>ألبومات الأكاديمية</h1>
      <p class="lead">لكلّ مناسبةٍ في الأكاديمية ألبومُها: صورٌ وفيديوهات من حفلاتنا ورحلاتنا. اضغطوا على أيّ ألبوم لتروا صوره، وعلى أيّ صورة لتكبر.</p>
{top}      <h2 class="albums-sub">ألبومات المناسبات</h2>
      <div class="album-list">
{cards}
      </div>
{share_links("ألبومات الأكاديمية", f"{SITE}/albums/", 6, "شاركوا الألبومات:")}
    </div>
  </main>
''' + FOOT)
    (ROOT / 'albums' / 'index.html').write_text(index, encoding='utf-8')
    return covers


# ------------------------------------------------------------------ honour board
def build_honour(data):
    """By class (2026-12-16): each student's card with the ceremony photo (opens large) or a medal, and which list.
    honour.json: terms → lists → students {name, class, photo: index in the album «album»}."""
    order = ['الصف الأول', 'الصف الثاني', 'الصف الثالث', 'الصف الرابع', 'الصف الخامس', 'الصف السادس']
    album = data.get('album')
    blocks = []
    for term in data['terms']:
        classes = {}
        for group in term['lists']:
            for s in group['students']:
                classes.setdefault(s['class'], []).append((s, group['title']))
        rows = []
        for c in sorted(classes, key=lambda c: order.index(c) if c in order else 9):
            cards = []
            for s, title in classes[c]:
                badge = f'<span class="honour-badge{" star" if "نجوم" in title else ""}">{esc(title)}</span>'
                if album and s.get('photo') is not None:
                    n = s['photo'] + 1
                    pic = (f'<a class="album-photo honour-pic" href="/media/albums/{album}/{n:02d}.jpg">'
                           f'<img src="/media/albums/{album}/{n:02d}-s.jpg" alt="{esc(s["name"])} – {esc(c)}" loading="lazy" width="360" height="480">'
                           f'<span class="album-caption" hidden>{esc(s["name"])} – {esc(c)}</span></a>')
                else:
                    pic = '<span class="honour-pic honour-medal" aria-hidden="true">🏅</span>'
                cards.append(f'            <div class="honour-card">{pic}<b>{esc(s["name"])}</b>{badge}</div>')
            rows.append(f'''        <section class="honour-class">
          <h3>{esc(c)}</h3>
          <div class="honour-cards">
{chr(10).join(cards)}
          </div>
        </section>''')
        blocks.append(f'''      <div class="honour-term" data-album>
        <h2>{esc(term["title"])}</h2>
{chr(10).join(rows)}
      </div>''')
    more = (f'      <p><a class="btn btn-gold" href="/albums/{album}">📸 صور حفل التكريم</a></p>\n' if album else '')
    page = (head('لوحة الشرف', f'طلاب {NAME} المتفوّقون: أوائل الصفوف ونجوم المواد.', f'{SITE}/honour/',
                 f'/media/albums/{album}/share.jpg' if album else '/assets/share.jpg') +
            f'''  <main class="section">
    <div class="wrap honour-page">
      <p class="eyebrow">نفخر بهم</p>
      <h1>🏆 لوحة الشرف</h1>
      <p class="lead">{esc(data.get("intro", ""))}</p>
{more}{chr(10).join(blocks)}
{share_links("لوحة الشرف", f"{SITE}/honour/", 6, "شاركوا لوحة الشرف:")}
    </div>
  </main>
  <dialog class="viewer album-viewer" id="viewer" aria-label="عرض الصورة">
    <img alt="">
    <button type="button" class="viewer-close" aria-label="إغلاق">×</button>
    <button type="button" class="viewer-prev" aria-label="الصورة السابقة">›</button>
    <button type="button" class="viewer-next" aria-label="الصورة التالية">‹</button>
    <span class="viewer-count" dir="ltr"></span>
    <span class="viewer-caption"></span>
  </dialog>
  <script src="/album.js?v=2026-12-16"></script>
''' + FOOT)
    (ROOT / 'honour').mkdir(exist_ok=True)
    (ROOT / 'honour' / 'index.html').write_text(page, encoding='utf-8')


# ------------------------------------------------------------------ the three entrances
def build_sections(data, albums, covers, news):
    for s in data['sections']:
        def here(x):                                   # «section» may be one slug or a list of them
            v = x.get('section')
            return s['slug'] in (v if isinstance(v, list) else [v])
        mine = [a for a in albums if here(a)]
        items = bn.home_order([i for i in news if here(i) and not bn.ended(i)])
        cards = '\n'.join(f'''          <div class="card {s.get("tone", "card-brown")}">
            <h4>{esc(c["title"])}</h4>
            {f'<p class="card-tag">{esc(c["tag"])}</p>' if c.get("tag") else ""}
            <ul>{"".join(f"<li>{esc(x)}</li>" for x in c.get("points", []))}</ul>
          </div>''' for c in s['cards'])
        news_html = ''
        if items:
            news_html = ('    <section class="section section-tint">\n      <div class="wrap">\n        <p class="eyebrow">الأخبار</p>\n        <h2>آخر الأخبار</h2>\n'
                         '        <div class="news-list">\n' + '\n'.join(bn.card(i, 10) for i in items[:3]) + '\n        </div>\n      </div>\n    </section>\n')
        albums_html = ''
        if mine:
            albums_html = ('    <section class="section">\n      <div class="wrap">\n        <p class="eyebrow">من يومياتنا</p>\n        <h2>📸 صور المدرسة</h2>\n' +
                           ''.join(featured_block(a, covers[a['slug']][1], 8) + '\n' for a in mine if a.get('featured')) +
                           '        <div class="album-list">\n' + '\n'.join(album_card(a, covers[a['slug']][0], 10, covers[a['slug']][1]) for a in mine if not a.get('featured')) +
                           '\n        </div>\n        <p class="center"><a class="btn btn-outline" href="/albums/">كل الألبومات</a></p>\n      </div>\n    </section>\n')
        video_html = ''                                # «video» of the section: {"src", "poster", "title", "lead"}
        if s.get('video'):
            v = s['video']
            video_html = ('    <section class="section section-tint entrance-video" id="video">\n      <div class="wrap">\n        <p class="eyebrow">شاهدوا</p>\n'
                          f'        <h2>🎬 {esc(v["title"])}</h2>\n' + (f'        <p class="lead">{esc(v["lead"])}</p>\n' if v.get('lead') else '') +
                          video_block({'src': v['src'], 'poster': v.get('poster')}, 8) + '\n      </div>\n    </section>\n')
        paras = '\n'.join(f'            <p>{p}</p>' for p in s['intro'])
        photo = (f'          <img class="entrance-photo" src="{s["photo"]}" alt="{esc(s.get("photo_alt", ""))}" width="800" height="600">'
                 if s.get('photo') else '')
        h = s.get('highlight')
        highlight = (f'''    <section class="section entrance-highlight">
      <div class="wrap highlight-box">
        <div>
          <p class="eyebrow">{esc(h["eyebrow"])}</p>
          <h2>{esc(h["title"])}</h2>
          <p>{h["text"]}</p>
          <p><a class="btn btn-gold" href="{h["link"]}">{esc(h["label"])}</a></p>
        </div>
        {f'<img src="{h["image"]}" alt="{esc(h["title"])}" width="400" height="500">' if h.get("image") else ""}
      </div>
    </section>
''' if h else '')
        page = (head(s['title'], s['description'], f'{SITE}/{s["slug"]}', s.get('share', '/assets/share.jpg')) +
                f'''  <main>
    <section class="section entrance-hero">
      <div class="wrap">
        <p class="eyebrow">{esc(s["eyebrow"])}</p>
        <div class="entrance-grid">
          <div>
            <h1>{esc(s["title"])}</h1>
{paras}
            <p>{wa_button(s["wa_text"])}</p>
          </div>
{photo}
        </div>
      </div>
    </section>
{video_html}{albums_html}{highlight}
    <section class="section section-tint">
      <div class="wrap">
        <div class="cards">
{cards}
        </div>
      </div>
    </section>
{news_html}    <section class="section">
      <div class="wrap center">
        <h2>{esc(s["register_title"])}</h2>
        <p class="lead">{esc(s["register_text"])}</p>
        <p>{wa_button(s["wa_text"])} <a class="btn btn-outline" href="tel:+{WA}">اتصل بنا</a></p>
      </div>
    </section>
  </main>
''' + FOOT)
        (ROOT / f'{s["slug"]}.html').write_text(page, encoding='utf-8')


def build_gates(data):
    """The home page's three entrances: cards between <!-- gates:start --> and <!-- gates:end -->, and (since 2026-12-19)
    buttons in the top banner between <!-- hero-gates:start --> and <!-- hero-gates:end -->."""
    home = ROOT / 'index.html'
    s = home.read_text(encoding='utf-8')
    tops = '\n'.join(f'          <a class="hero-gate" href="/{g["slug"]}"><span aria-hidden="true">{g.get("icon", "")}</span><strong>{esc(g["title"])}</strong></a>'
                     for g in data['sections'])
    a, b = s.index('<!-- hero-gates:start -->'), s.index('<!-- hero-gates:end -->')
    s = s[:a] + '<!-- hero-gates:start -->\n        <nav class="hero-gates" aria-label="أقسام الأكاديمية">\n' + tops + '\n        </nav>\n        ' + s[b:]
    a, b = s.index('<!-- gates:start -->'), s.index('<!-- gates:end -->')
    gates = '\n'.join(f'''          <a class="gate" href="/{g["slug"]}">
            <strong>{esc(g["title"])}</strong>
            <span class="gate-tag">{esc(g["home_tag"])}</span>
            <span>{esc(g["home_text"])}</span>
            <span>ادخل ←</span>
          </a>''' for g in data['sections'])
    home.write_text(s[:a] + '<!-- gates:start -->\n        <div class="gates">\n' + gates + '\n        </div>\n        ' + s[b:], encoding='utf-8')


def build_home_honour(data, count=5):
    """The home page's honour strip (2026-12-16): a few ceremony photos and a button to /honour/,
    between <!-- honour:start --> and <!-- honour:end -->."""
    home = ROOT / 'index.html'
    s = home.read_text(encoding='utf-8')
    a, b = s.index('<!-- honour:start -->'), s.index('<!-- honour:end -->')
    album = data.get('album')
    people = [st for term in data['terms'] for g in term['lists'] for st in g['students'] if st.get('photo') is not None]
    total = sum(len(g['students']) for term in data['terms'] for g in term['lists'])
    step = max(1, len(people) // count)
    pick = people[::step][:count]
    thumbs = ''.join(f'<img src="/media/albums/{album}/{st["photo"] + 1:02d}-s.jpg" alt="{esc(st["name"])} – {esc(st["class"])}" loading="lazy" width="360" height="480">'
                     for st in pick) if album else ''
    block = f'''<!-- honour:start -->
        <a class="honour-strip" href="/honour/">
          <span class="honour-strip-text">
            <span class="eyebrow">نفخر بهم</span>
            <strong>🏆 لوحة الشرف</strong>
            <span>{total} طالباً وطالبة من أوائل الصفوف ونجوم اللغة العربية والرياضيات في مذاكرات {esc(data["terms"][0]["title"].split(" – ")[0])}، بأسمائهم وصورهم من حفل التكريم.</span>
            <span class="btn btn-gold">شاهدوا لوحة الشرف ←</span>
          </span>
          <span class="honour-strip-photos">{thumbs}</span>
        </a>
        '''
    home.write_text(s[:a] + block + s[b:], encoding='utf-8')


def main():
    albums = load('albums.json')['albums']
    covers = build_albums(albums)
    # Held until the user asks (2026-12-13): the honour board waits for the ceremony photos, the three entrances for later.
    # Their data sits in D:\\OthmanCentral\\website-held; copy honour.json / sections.json here to publish them.
    if (ROOT / 'honour.json').exists():
        build_honour(load('honour.json'))
        build_home_honour(load('honour.json'))
    bn.main()                                   # news pages, home news block, sitemap (with page_urls above)
    if (ROOT / 'sections.json').exists():
        news = load('news.json')['items']
        for i in news:
            i['image'] = bn.rel(i['image'])
        build_sections(load('sections.json'), albums, covers, news)
        build_gates(load('sections.json'))
    print(len(albums), 'albums,', sum(c[1] for c in covers.values()), 'photos')


if __name__ == '__main__':
    main()
