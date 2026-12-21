"""Copy the site's horse art into the posing harness, so the harness opens ready to use.

A page opened from disk can't read the file next to it, so the art has to live inside
the harness. Run this from the repo root after changing the art, then re-bake:

    python prototypes/horse-embed-art.py            # checks: is the copy current?
    python prototypes/horse-embed-art.py --write    # refreshes it
"""
import re
import sys

ART = 'prototypes/horse-parts-template-Edit-NewTail-Mane.svg'  # the art the site's sprites are baked from
HARNESS = 'prototypes/horse-posing-harness.html'
BLOCK = re.compile(r'<!--@ART:begin-->.*?<!--@ART:end-->', re.S)

art = open(ART, encoding='utf-8').read().strip()
html = open(HARNESS, encoding='utf-8').read()
assert '</script' not in art
new = (f'<!--@ART:begin--><script type="text/plain" id="embed-art" data-name="{ART.split("/")[-1]}">\n'
       f'{art}\n</script><!--@ART:end-->')
assert len(BLOCK.findall(html)) == 1, 'the @ART block is missing from the harness'
current = BLOCK.search(html).group(0) == new
if '--write' in sys.argv:
    newline = '\r\n' if b'\r\n' in open(HARNESS, 'rb').read() else '\n'
    open(HARNESS, 'w', encoding='utf-8', newline=newline).write(BLOCK.sub(lambda m: new, html))
    print('refreshed')
else:
    print('current' if current else 'OUT OF DATE: run again with --write')
    sys.exit(0 if current else 1)
