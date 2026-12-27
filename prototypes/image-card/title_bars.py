"""
Phase 2.7 title bar mockups. Throwaway: not used by the app.

    python prototypes/image-card/title_bars.py <corpus.json> <out dir>

Draws the real card page (image_card.py) with the head restyled three ways. corpus.json comes
from corpus.py. Fonts load from Google here; a real build would add the chosen ones to static/fonts/.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import image_card as ic
from horse_pose import assign_pose

EMOJI = "'Noto Color Emoji'"
BASE = """
.card-head { display: flex; align-items: center; gap: 4px 28px; text-align: left; padding: 14px 32px;
  background: #f0ead8; border-bottom: 5px solid #6b4423; }
.card .card-head .poem-view-title { margin: 0; flex: 1 1 auto; min-width: 0; text-shadow: none; color: #2d2316; line-height: 1.2; }
.card .poem-view-title-main { -webkit-line-clamp: 2; }
body.view-fancy .card .poem-view-title-after { color: #6b5430; text-shadow: none; }
.card .card-head .poem-view-attribution { flex: 0 0 auto; max-width: 42%; color: #6b5430; text-shadow: none;
  font-variant: normal; letter-spacing: 0; line-height: 1.3; }
body.card-page { --poem-top: 16px; --poem-bottom: 14px; }
"""
VARIANTS = {
  'A': ('Twin of the bottom bar: typewriter font, title left, author right', """
    .card .card-head .poem-view-title { font: 700 32px/1.2 'Courier Prime', %(e)s, monospace; color: #4a5e22; }
    .card .poem-view-title-after { font: 700 19px/1.3 'Courier Prime', %(e)s, monospace; }
    .card .card-head .poem-view-attribution { font: 700 21px/1.3 'Courier Prime', %(e)s, monospace; }"""),
  'B': ('Slab font like the logo, author underneath', """
    .card-head { flex-direction: column; align-items: stretch; }
    .card .card-head .poem-view-title { font: 700 36px/1.2 'Roboto Slab', %(e)s, serif; }
    .card .poem-view-title-after { font: 400 20px/1.35 'Roboto Slab', %(e)s, serif; }
    .card .card-head .poem-view-attribution { max-width: none; font: 400 22px/1.3 'Roboto Slab', %(e)s, serif; }"""),
  'C': ('Book font, title left, author right', """
    .card .card-head .poem-view-title { font: 700 34px/1.2 'Noto Serif', %(e)s, serif; }
    .card .poem-view-title-after { font: italic 400 20px/1.35 'Noto Serif', %(e)s, serif; }
    .card .card-head .poem-view-attribution { font: italic 400 22px/1.3 'Noto Serif', %(e)s, serif; }"""),
}
FONTS = ('<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Courier+Prime:wght@700&family=Roboto+Slab:wght@400;700'
         '&family=Noto+Serif:ital,wght@0,700;1,400&family=Noto+Color+Emoji&display=block">')


def html(poem, variant):
    page = ic.card_html(poem)
    if variant == 'now':
        return page
    return page.replace('</head>', FONTS + '<style>' + BASE + VARIANTS[variant][1] % {'e': EMOJI} + '</style></head>')


def load(path):
    poems = json.load(open(path, encoding='utf-8'))
    for p in poems:
        a = p['author']
        p.update(short_code=p['code'], inspired_by_text='', author_display_name='' if a == 'anonymous' else a.removeprefix('by '))
        for line in p['lines']:
            for h in line:
                assign_pose(h)
    return {p['code']: p for p in poems}


def serve(route, page_html):
    if '//fonts.g' in route.request.url:
        route.continue_()      # mockup only
    else:
        ic._serve(route, page_html)


def lay_out(browser, poem, variant, og=False, shot=None, scale=1):
    size = (*ic.OG_SIZE, ic.OG_SIZE[1], ic.OG_ZOOM) if og else (ic.CARD_WIDTH, ic.CARD_MIN_HEIGHT, ic.CARD_MAX_HEIGHT, ic.CARD_ZOOM)
    page = browser.new_page(viewport={'width': size[0], 'height': size[1]}, device_scale_factor=scale)
    page_html = html(poem, variant)
    page.route('**/*', lambda r: serve(r, page_html))
    page.goto(ic._ORIGIN + '/', wait_until='load')
    if og:
        page.evaluate("document.body.classList.add('card-og')")
    fit = ic._lay_out(page, *size)
    # Emoji fonts load only once their characters are laid out, which can change the head's height.
    fit = ic._lay_out(page, *size)
    fit['head'] = page.evaluate("document.querySelector('.card-head').offsetHeight")
    fit['clipped'] = page.evaluate("[...document.querySelectorAll('.poem-view-title-main,.poem-view-title-after,.poem-view-attribution')].some(e => e.scrollWidth > e.clientWidth + 1 || e.scrollHeight > e.clientHeight + 6)")
    if shot:
        page.screenshot(path=shot)
    page.close()
    return fit


def main():
    corpus, out = sys.argv[1:3]
    os.makedirs(out, exist_ok=True)
    poems = load(corpus)
    made_up = dict(poems['7l-8i75N6oc'], code='mixed', short_code='made-up-title', title='\u00c9clair \u017di\u017eka, \u041b\u043e\u0448\u0430\u0434\u044c \u03af\u03c0\u03c0\u03bf\u03c2 \u99ac \U0001f40e',
                   author_display_name='Zo\u00eb \u014ckami', inspired_by_text='Stopping by Woods on a Snowy Evening')
    poems['mixed'] = made_up
    picks = ['EHQskGRqbeM', 'Ly_1qXxeCEM', 'TFWuDIQ6DjA', 'mixed']
    with ic.card_browser() as b:
        for code in picks:
            for v in ('now', *VARIANTS):
                for og in (False, True):
                    lay_out(b, poems[code], v, og, f'{out}/{code}{"-og" if og else ""}-{v}.png')
        for og, name in ((False, 'cards'), (True, 'previews')):
            rows = ''
            for v in ('now', *VARIANTS):
                label = 'Now' if v == 'now' else f'{v}. {VARIANTS[v][0]}'
                rows += f'<h2>{label}</h2><div>' + ''.join(f'<img src="{c}{"-og" if og else ""}-{v}.png">' for c in picks) + '</div>'
            sheet = f'{out}/{name}.html'
            open(sheet, 'w', encoding='utf-8').write('<meta charset="utf-8"><style>body{margin:20px;background:#fff;font-family:Georgia}h2{font-size:24px;margin:18px 0 8px}'
                'div{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;align-items:start}img{width:100%}</style>' + rows)
            page = b.new_page(viewport={'width': 1900, 'height': 900})
            page.goto('file:///' + os.path.abspath(sheet).replace(os.sep, '/'))
            page.screenshot(path=f'{out}/{name}.png', full_page=True)


if __name__ == '__main__':
    main()
