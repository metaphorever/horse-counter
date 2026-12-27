Phase 2.7 sample cards (throwaway; the build replaces it). Not used by the app.

    mkdir out out/cards
    python corpus.py out          # samples 75 public poems from poet.horse
    cp card.html out/
    python render.py out <repo>   # writes out/cards/*.jpg, *.png and sheet.png

Loads Google Fonts over the network; the real build self-hosts them.

`title_bars.py`: three title bar mockups for the restyle (ROADMAP 2.7), drawn on the real card page.
