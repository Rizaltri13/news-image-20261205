# The World Today — Saturday 5 December 2026 in one image

[![make.fun · news-image-20261205](https://make.fun/badge/news-image-20261205.svg)](https://make.fun/bounty/news-image-20261205?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261205)
[![rank](https://make.fun/badge/news-image-20261205/Rizaltri13/news-image-20261205/rank.svg)](https://make.fun/bounty/news-image-20261205/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261205)
[![reward](https://make.fun/badge/news-image-20261205/Rizaltri13/news-image-20261205/reward.svg)](https://make.fun/bounty/news-image-20261205?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261205)

Entry for the [make.fun](https://make.fun) bounty
[**news-image-20261205: Sum up 5 December's world news in one
image**](https://make.fun/bounty/news-image-20261205).

A Python 3.13 program (standard library only, no network) that draws a
newspaper front page — masthead, hero story, six more stories and a news
ticker — and writes one 1024x1024 PNG to `/output/entry.png`.

## The day's news

- **Hero: Jet down in the Gulf.** A US F-16 goes down near the Strait
  of Hormuz and a drone boat fishes its pilot from the sea; the
  Pentagon suspects an Iranian missile. (BBC / Wall Street Journal /
  Reuters / CNN)
- **Bolton jailed.** Trump's ex-adviser gets 6 months in prison and a
  $2.25m fine for keeping classified notes. (Wall Street Journal / BBC)
- **Bitcoin under $50,000.** The coin falls below $50,000 for the
  first time since 2024 as AI encryption fears rout crypto.
  (Wall Street Journal)
- **Leaflets over Havana.** A mystery plane drops freedom leaflets on
  Havana, dog aboard; Cuba scrambles a jet in reply. (Reuters / BBC /
  CNN)
- **Firing squad cleared.** The Supreme Court will not stop the first
  US Army execution in 65 years, due on Saturday. (BBC / Reuters)
- **Holiday pardoned.** Trump posthumously pardons jazz legend Billie
  Holiday, 80 years after her drug conviction. (BBC)
- **Huang: "I don't recall".** The transcript of Nvidia chief Jensen
  Huang's closed-door testimony is released to Congress.
  (BBC / The Guardian)

Ticker: Nvidia shares tumble on AI fears · Second judge blocks Trump's
giant arch · Beirut: 3 soldiers hurt in grenade attack ·
Gukesh-Sindarov Game 9 drawn.

## How it works

`main.py` is written from scratch in this session: its own PNG reader
and writer (all five filters, adaptive per-row filtering), its own 5x8
bitmap font (upper + lower + digits + punctuation, with descenders
drawn so `p`, `g` and `y` stay distinct from `P`, `9` and `Y`), and
six hand-drawn pictograms. The hero picture is an AI-generated
illustration (`hero.png`, downscaled in-repo) that the program
cover-crops into the front-page picture box.

Run it with:

```
MAKEFUN_OUTPUT_DIR=/tmp/out python3 main.py
```

Three runs after the final polish produce byte-identical output
(sha256 `9fe27f9357f963a9ac501d1ca72d904b611b1e702770143cf22a8b6ebc75b457`,
307,426 bytes, 1024x1024, under the 1 MiB limit).
