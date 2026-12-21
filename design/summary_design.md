# สนามแข่งเทรดทอง — design spec for the summary page ("toon" redesign)

Owner: designer · Implementer: web developer · Target: `arena/summary_page.py` → `docs/summary.html`
Reader: Thai, non-technical owner, mostly on a phone, glancing now and then.
One question the page must answer within 3 seconds on a phone: **"ทีมไหนได้ ทีมไหนเสีย ใครถือไม้อยู่?"**

---

## 1. Research takeaways

Network note: web.dev, nngroup.com and openpeeps.com were blocked from this session, so web.dev guidance was read from its source on GitHub (GoogleChrome/web.dev) and licenses were read from the repos' LICENSE files.

- **Tap targets ≈ 48px with space between them** (web.dev "Accessible tap targets": "A minimum recommended touch target size is around 48 device independent pixels… use additional padding"). WCAG 2.5.5 (Enhanced) sets 44×44 CSS px; 2.5.8 (Minimum) sets 24×24. → We use **48px** for nav chips and `<summary>` toggles, never below 44. Sources: https://github.com/GoogleChrome/web.dev/blob/main/src/site/content/en/accessible/accessible-tap-targets/index.md · https://github.com/w3c/wcag/blob/main/understanding/22/target-size-minimum.html
- **Reduce motion on request** — people with vestibular disorders ask the OS to minimise animation; honour `prefers-reduced-motion` (web.dev blog). → All idle "bob/blink" mascot motion is decoration and is turned off under `reduce`. https://github.com/GoogleChrome/web.dev/blob/main/src/site/content/en/blog/prefers-reduced-motion/index.md
- **Comfortable reading = size + line length + line spacing, and leave room for the script's marks** (web.dev Learn Design, Typography). Thai stacks tone marks and vowels above/below → body line-height 1.7, headings ≥1.3, never clip `overflow` on Thai text lines. https://github.com/GoogleChrome/web.dev/blob/main/src/site/content/en/learn/design/typography/index.md
- **Icon grid: 24×24, 2px stroke, `stroke="currentColor"`, round caps** (Tabler Icons, MIT). → Our UI icons use the same grid so they inherit text colour in both themes; toon look comes from a slightly heavier 2.25px stroke and a flat colour fill behind. Inspired-by only, not copied. https://github.com/tabler/tabler-icons (MIT)
- **Phosphor's "duotone" weight** (MIT): one outline + a 20%-opacity fill of the same colour reads as friendly and stays legible small. → Our status icons = ink outline + tinted fill. https://github.com/phosphor-icons/core (MIT)
- **Microsoft Fluent Emoji "Flat"** (MIT): friendly round faces built from a few circles and arcs; expression carried mostly by eyes + mouth. → Our mascots share one face kit (eyes/mouth swapped by state) on different bodies. Inspired-by only; we draw our own. https://github.com/microsoft/fluentui-emoji (MIT)
- **Primer primitives** (GitHub, MIT): colour is defined as *functional tokens* (fg.default, fg.muted, success, danger, attention) with separate light/dark values, and state is never carried by colour alone. → Our CSS vars are functional (`--buy`, `--sell`, `--wait`, `--dead`) and every state also has a word + icon. https://github.com/primer/primitives (MIT)
- **shadcn/ui & Tremor dashboard pattern** (MIT): KPI cards → list of cards → details behind disclosure; numbers big, labels small and muted. → Team cards with one big number; formula details behind `<details>`. https://github.com/shadcn-ui/ui (MIT) · https://github.com/tremorlabs/tremor (license file not reachable from this session; pattern only, nothing copied)
- **Thai fonts (Google Fonts, all OFL):** Mitr (Cadson Demak, 200–700, rounded-square, friendly, loopless) and Noto Sans Thai Looped (variable 100–900, looped "traditional" letterforms). Thai readers outside tech read looped body text most easily; loopless is fine for short display text. https://github.com/google/fonts/tree/main/ofl/mitr · https://github.com/google/fonts/tree/main/ofl/notosansthailooped (OFL-1.1)
- **Open Peeps / Humaaans** (CC0) show that a hand-drawn character system can be assembled from swappable parts (body + face + accessory). We take the *method* (parts kit), not the art; no image is embedded.

What the current page gets wrong (from `sum_phone.png`, 390×8120px): the team table stacks into ~5 labelled rows per team → 10 teams ≈ 2,500px of identical grey rows; no visual difference between "holding" and "waiting"; verdict/risk text competes with money; the GitHub table repeats the same problem.

---

## 2. Design principles

1. **One glance, one answer.** Every section headline states the finding (with the number) in Thai; the body is proof.
2. **Mascot = team, face = state.** The owner recognises a team by its character, and reads its state from its face + a word pill (Buy / Sell / รอ / ตาย). Never by colour alone.
3. **Money first.** On each card the biggest thing is equity in USD, then the +/- chip. Everything technical (EMA, ADX, ATR, risk %) goes behind "ดูสูตร".
4. **Cards, not tables, on phones.** No table on the page at all; bars and cards only.
5. **Toon, but calm.** Thick ink outlines and flat offset shadows give the cartoon feel; colour is limited to gold + 4 state colours + mascot body colours; no gradients.
6. **Honest.** "บัญชีจำลอง" is always visible at the top; backtest caveat sits next to the backtest, not in a footer.
7. **Same component in both themes.** Mascots sit on a light "sticker" disc so their colours never change between themes.

---

## 3. Visual tokens

### 3.1 Palette (all text pairs checked: AA ≥4.5:1)

| Token | Light | Dark | Use |
|---|---|---|---|
| `--bg` | `#FFF8E7` (warm paper) | `#1E1A14` (cocoa) | page |
| `--card` | `#FFFFFF` | `#2A241B` | cards |
| `--ink` | `#2B2118` | `#FFF3DC` | text, outlines (14.9 / 15.8:1) |
| `--mute` | `#6B5A45` | `#C9B99E` | secondary text (6.3 / 8.0:1) |
| `--line` | `#2B2118` | `#0E0B07` | toon outlines on cards |
| `--shadow` | `#2B2118` | `#0E0B07` | flat offset shadow |
| `--gold` | `#F4B400` | `#F6C343` | gold fills, hero band; text on it is always `#2B2118` (8.5 / 9.6:1) |
| `--gold-soft` | `#FFE9A8` | `#3A3020` | gold-tinted panels |
| `--gold-text` | `#8A5A00` | `#F6C343` | gold used as text (5.6 / 9.4:1) |
| `--buy` | `#1A7A40` | `#6BD495` | Buy, profit text (5.4 / 8.4:1) |
| `--buy-bg` | `#DDF3E3` | `#1F3A28` | Buy pill bg (text `--buy` 4.6:1 light) |
| `--sell` | `#B42F25` | `#FF8F80` | Sell, loss text (6.2 / 7.0:1) |
| `--sell-bg` | `#FFE1DB` | `#45231F` | Sell pill bg |
| `--wait` | `#2E6DA4` | `#86BEEB` | waiting (5.5 / 7.7:1) |
| `--wait-bg` | `#DDEBF7` | `#1E2E3D` | waiting pill bg |
| `--dead` | `#6E665B` | `#A89F92` | dead text (4.8 on `#EFEBE4` / 5.9:1) |
| `--dead-bg` | `#EFEBE4` | `#332D25` | dead card bg |
| `--sticker` | `#FFF1C9` | `#FFF1C9` (same!) | disc behind every mascot, both themes |

Dark theme is cocoa-brown, not black/navy; gold is used for fills and highlights only, never as the whole page tone. No gradients anywhere.

Theme switch: keep the current mechanism (`light-dark()` + `:root[data-theme=dark|light]`), and add the same values under `@media (prefers-color-scheme: dark)` only if `light-dark()` is dropped. Mascot SVG fills are hard-coded hex (they don't change with theme); outline in mascots is always `#2B2118`.

Mascot body colours (fixed): see §4.

### 3.2 Type

Google Fonts URL (one request):
`https://fonts.googleapis.com/css2?family=Mitr:wght@400;500;600&family=Noto+Sans+Thai+Looped:wght@400;600&display=swap`

- **Display / headings / big numbers: Mitr** 500–600. Rounded-square, chunky, cartoon-friendly, Thai + Latin digits match well. Short text only.
- **Body / labels / microcopy: Noto Sans Thai Looped** 400/600. Looped letterforms are what non-technical Thai readers find easiest for sentences; stays clear at 15–16px. (Mali/Itim are cuter but tire at paragraph length; Kanit/Prompt are loopless and feel corporate; Chakra Petch is techy-angular — wrong mood.)
- Fallback: `system-ui, sans-serif`. Numbers: `font-variant-numeric: tabular-nums`.

| Role | Phone (390) | Desktop (1280) | Font / weight | line-height |
|---|---|---|---|---|
| h1 hero | 30px | 44px (`clamp(30px,4.5vw,44px)`) | Mitr 600 | 1.3 |
| Hero gold price | 40px | 56px | Mitr 600 | 1.1 |
| h2 section | 24px | 30px | Mitr 600 | 1.35 |
| Card money | 30px | 32px | Mitr 600 | 1.1 |
| h3 / card title | 19px | 20px | Mitr 500 | 1.35 |
| Body | 16px | 17px | Looped 400 | 1.7 |
| Lead | 17px | 18px | Looped 400, `--mute` | 1.7 |
| Pill / chip | 15px | 15px | Looped 600 | 1.2 |
| Meta (smallest) | 14px (13px absolute floor) | 14px | Looped 400 | 1.5 |

Max line length 65ch for paragraphs.

### 3.3 Spacing, radius, outlines, shadow ("toon")

- Spacing scale: 4, 8, 12, 16, 24, 32, 48, 64. Page side padding 16px phone, 24px desktop; max content width 1200px.
- Section gap: 48px phone, 64px desktop.
- Radius: cards 20px, pills 999px, sticker disc 50%, small boxes 12px.
- **Toon card:** `border: 2.5px solid var(--line); box-shadow: 4px 4px 0 var(--shadow); background: var(--card);` (dark: line/shadow `#0E0B07`, plus a 1px inner highlight `inset 0 0 0 1px #FFFFFF14` so the edge still shows).
- Pills: `border: 2px solid currentColor` on tinted bg, height ≥32px (not interactive) / ≥48px when interactive.
- Icons: 24×24 viewBox, `stroke-width 2.25`, `stroke-linecap/linejoin: round`, `stroke: currentColor`, fills use the matching `-bg` token.
- Mascots: 64×64 viewBox, outline `stroke:#2B2118; stroke-width:2.5`, flat fills, one white "shine" ellipse per body (opacity .6) for the toon look.
- Dividers: dashed 2px `--line` at 25% opacity (`border-top: 2px dashed color-mix(in srgb,var(--ink) 25%,transparent)`).

### 3.4 Motion

- Mascots holding a trade: gentle bob, `translateY(0 → -3px)`, 2.4s ease-in-out infinite, staggered by team index × 0.2s.
- Waiting mascots: "z" fades up 0→1→0 every 3s.
- Card press: `:active { transform: translate(2px,2px); box-shadow: 2px 2px 0 var(--shadow) }`.
- `<details>` open: no height animation (keeps it simple).
- `@media (prefers-reduced-motion: reduce) { *, *::before, *::after { animation: none !important; transition: none !important; } }`
- Dead mascots never animate.

---

## 4. Mascot system

### 4.1 Build kit (one Python function: `mascot(key, state, size=72, child=False, gen=1)`)

Each mascot SVG = `<svg viewBox="0 0 64 64" role="img" aria-label="{team name}: {state word}">`
1. **Sticker disc**: `<circle cx=32 cy=32 r=31 fill="#FFF1C9" stroke="#2B2118" stroke-width=2.5/>`
2. **Body** (team-specific, 4–12 elements, below)
3. **Face** at the team's face anchor `(fx, fy)` — shared kit, swapped by state (2–5 elements)
4. **State badge** bottom-right, circle r=9 at (52,52) — shared kit (2 elements)
5. Optional **child badge** top-left (2 elements)

Total 10–25 elements per mascot. Outline everything except face details with `#2B2118` 2.5px.

**Face kit** (coordinates relative to anchor; eyes 8px apart; all `stroke:#2B2118; stroke-width:2.5; stroke-linecap:round; fill:none` unless noted):

| State | Eyes | Mouth | Extra |
|---|---|---|---|
| `buy` (holding Buy) — happy | two up-arcs "^ ^": `M-6,0 q2,-3 4,0` and `M2,0 q2,-3 4,0` | open smile: `M-4,5 q4,5 8,0 z` fill `#2B2118` | 2 blush circles r=2.5 fill `#F7A8A0` at (±8,4) |
| `sell` (holding Sell) — determined | dots r=2.2 filled + angry brows `M-7,-5 l4,2` / `M7,-5 l-4,2` | flat firm line `M-3,6 h6` | sweat drop optional, skip |
| `wait` — idle/sleepy | closed lines `M-6,0 h4` / `M2,0 h4` | small "o": circle r=1.6 at (0,6) | "z" text in badge area (see badge) |
| `dead` | X eyes: two crosses 4×4 | wavy `M-4,6 q2,-2 4,0 q2,2 4,0` | whole SVG `filter:grayscale(1)` + `opacity:.6`; sticker disc fill `#E5E0D8` |

**State badge** (circle r=9 at 52,52, stroke `#2B2118` 2px):
- buy: fill `#2FB463`, white up-arrow path `M52,57 v-9 m-4,4 l4,-4 l4,4`
- sell: fill `#E0533F`, white down-arrow `M52,47 v9 m-4,-4 l4,4 l4,-4`
- wait: fill `#7FB3E0`, ink "z" path `M48.5,48.5 h7 l-7,7 h7`
- dead: fill `#9C9384`, ghost/skull mini: white circle r=4 + two ink dots
(The badge duplicates, never replaces, the text pill on the card.)

**Child badge** (spawned team, gen ≥2): child uses the parent's mascot body, drawn at 88% scale (`transform="translate(4 6) scale(.88)"`), sticker disc `stroke-dasharray="5 4"`, plus a top-left egg-shell badge: gold circle r=9 at (12,12) `fill:#F4B400` + zig-zag crack line `M5,12 l3,-3 l3,3 l3,-3 l3,3` and the generation as text on the card ("รุ่น 2 · ลูกของ เต่าทะเล"). If the parent key is unknown, use the T08 owl body.

### 4.2 The ten team mascots

Coordinates are in the 64×64 box; face anchor = (fx,fy).

| Team | Thai name / strategy | Character & concept | Shapes (approx. elements) | Body colours | Face anchor |
|---|---|---|---|---|---|
| T01 | นักล่าเทรนด์ · EMA+ADX trend | **เหยี่ยว "พรานลม"** — a hawk riding the trend. | Round body ellipse (32,36 rx17 ry16); two wing triangles each side (path); beak = small triangle pointing right at (40,34); head crest = 3-point zigzag on top; tail = 2 feathers lower-left. 8 el. | body `#E07A3F`, belly ellipse `#F7C59F`, beak `#F4B400` | (30,31) |
| T02 | สวนกระแส · RSI+Bollinger mean reversion | **ปลาแซลมอน "ทวนน้ำ"** — swims against the current; literally สวนกระแส. Faces LEFT (against the waves drawn flowing right). | Fish body ellipse (34,34 rx18 ry12); tail triangle on right; dorsal fin arc; two wave lines under it `M8,50 q6,-4 12,0 t12,0 t12,0` with small arrow tip pointing right (the current). 7 el. | body `#F7907C`, belly `#FFD2C4`, waves `#5BA8D8` | (24,32) |
| T03 | เต่าทะเล · Turtle breakout | **เต่าทะเล "ใจเย็น"** — patient, waits for the breakout. | Shell dome = half-ellipse (34,38 rx18 ry14); 3 hexagon-ish patches (circles r4 lighter); head circle r8 at (16,36); 2 front flippers (ellipses rotated); tiny tail. 9 el. | shell `#5FAE5A`, patches `#A8D98C`, head/flippers `#B9E08F` | (15,35) |
| T04 | ซูเปอร์เทรนด์ · Supertrend (ATR) | **ฮีโร่ "ซูเปอร์ทอง"** — blob superhero; the chest emblem is a step-line (the supertrend line). | Round blob body circle r16 at (32,36); cape = wide trapezoid path behind body; eye-mask = rounded band across face; chest emblem: step path `M26,44 h5 v-4 h5 v-4 h4` in gold; fist circle raised. 8 el. | body `#6EC1F0`, cape `#E5483B`, mask `#2B2118` (eyes drawn white over mask), emblem `#F4B400` | (32,31) — on mask: eyes drawn in white |
| T05 | บีบแล้วระเบิด · squeeze then breakout | **จรวดขวด "ปู้ม"** — sits still (squeezed), then blasts off. | Capsule body rounded rect (24,12 w16 h34 r8) slightly tilted 10°; nose cone path; 2 fins triangles; flame = 3-lobe path below (only in buy/sell states; in wait replace with 3 little "squeeze" lines `||` either side). 8 el. | body `#F48FB1`, fins `#C2185B`, window/face plate `#FFFFFF`, flame `#F4B400`+`#E07A3F` | (32,28) inside a round window r8 |
| T06 | ย่อซื้อในขาขึ้น · buy the pullback 4h | **แพะภูเขา "ย่อแล้วกระโดด"** — crouches on a ledge, then climbs. | Staircase 3 steps under it (path, rising right); body ellipse on middle step; head circle r9; two curled horns (spiral arcs); small beard triangle; 2 legs. 10 el. | body `#F3E6CF`, horns `#A0704C`, steps `#C9B28A` | (38,24) |
| T07 | สโตแคสติกตามน้ำ · stochastic, with the trend | **นาก "ลอยตามน้ำ"** — floating on its back down a calm wave, goes with the flow. | Body long ellipse lying horizontal (32,38 rx18 ry9); head circle r10 at (20,32); round ears 2 small circles; belly ellipse lighter; one wave line under it flowing right; little paws up. 9 el. | body `#A0704C`, belly/face `#E8C9A6`, wave `#5BA8D8` | (20,32) |
| T08 | สภาโหวต · ensemble vote 4h | **นกฮูก "ท่านประธาน"** — wise owl holding a vote board with 5 dots. | Egg body ellipse (32,36 rx16 ry18); 2 ear tufts triangles; big eye discs 2 circles r6 white (face eyes sit inside); beak small triangle; vote card rounded rect at bottom with 5 dots r1.8 (3 filled `--buy` green, 2 hollow) . 13 el. | body `#4FB3A9`, belly `#BFE6E0`, card `#FFFFFF` | (32,28) |
| T09 | เบรกกรอบเอเชีย · Asian range breakout | **แมวกวัก "โผล่กล่อง"** (maneki-neko inspired) — sits in a box (the Asian range), pops out at London/NY open. | Box: front rect (14,40 w36 h18) + 2 flap parallelograms; cat head circle r12 at (32,32) rising out; 2 triangle ears with pink inner; raised paw (rounded rect) at right; small red collar + gold bell circle. 11 el. In `wait`: draw the head lower (cy 38) so only top of head + eyes show above the box. | cat `#FFFFFF`, ears inner `#F7A8A0`, box `#D9A066`, collar `#E5483B`, bell `#F4B400` | (32,32) (wait: (32,38)) |
| T10 | เบรก High/Low เมื่อวาน · previous-day high/low breakout | **กบ "กระโดดข้ามเส้น"** — jumps over yesterday's line. | Horizontal bar = rounded rect (8,44 w48 h4) with two short posts (the high/low line); frog body ellipse mid-air above bar; 2 big eye bumps circles on top (face eyes inside them); back legs = 2 bent paths; small motion arcs behind. 11 el. In `sell` the frog is drawn *below* the bar (mirrored vertically: dove through the low). | frog `#B5D643`, belly `#E3F0A8`, bar `#2B2118` | (32,22) (sell: (32,52) — move badge to top-right (52,12)) |

Expression per state applies to every team through the face kit. Extra per-team state touches (optional, nice to have): T05 flame only when holding; T09 head height; T10 above/below bar. Dead: same body, grayscale, X eyes, ghost badge.

Card-size: 72px in team cards, 40px in verdict/backtest lists, 120px in hero (one "host" mascot, see §6.1).

### 4.3 Host mascot (page guide)

**ทองน้อย** — a gold bar with a face, used in the hero and empty states (not a team). Trapezoid path (12,40 → 52,40 → 46,24 → 18,24) fill `#F4B400`, top face `#FFD95A`, shine stripe white .6, face kit at (32,32). Says the hero headline in a speech bubble on desktop; on phone it sits right of the gold price. Empty states use it in `wait` face.

---

## 5. Icon set (24×24, stroke `currentColor` 2.25, round joins; duotone fill = matching `-bg` token)

| Icon | id | Drawing |
|---|---|---|
| Buy | `i-buy` | circle r10 fill `--buy-bg`; arrow up `M12,17 V7 M7.5,11.5 L12,7 l4.5,4.5` |
| Sell | `i-sell` | circle r10 fill `--sell-bg`; arrow down `M12,7 v10 M7.5,12.5 L12,17 l4.5,-4.5` |
| Waiting | `i-wait` | hourglass: `M7,4 h10 M7,20 h10 M8,4 c0,5 8,5 8,8 c0,3 -8,3 -8,8 M16,4 c0,5 -8,5 -8,8 c0,3 8,3 8,8`, sand triangle fill `--wait-bg` |
| Stop Loss (SL) | `i-sl` | shield/stop: octagon path around (12,12) r9 fill `--sell-bg`; horizontal bar `M8,12 h8` |
| Take Profit (TP) | `i-tp` | flag: pole `M6,21 V4`, flag path `M6,4 h11 l-3,4 l3,4 H6` fill `--buy-bg` |
| Entry | `i-entry` | target: circles r9 and r4, centre dot r1.5 filled |
| Clock / schedule | `i-clock` | circle r9; hands `M12,7 v5 l3,2` |
| Calendar (weekly) | `i-cal` | rounded rect (4,5,16,15,r3); top line `M4,10 h16`; rings `M8,3 v4 M16,3 v4`; one filled square (14,13,3,3) |
| Book / learning | `i-book` | open book: `M12,6 c-2,-1.5 -5,-2 -8,-1.5 v13 c3,-.5 6,0 8,1.5 c2,-1.5 5,-2 8,-1.5 v-13 c-3,-.5 -6,0 -8,1.5 z M12,6 v13` fill `--gold-soft` |
| GitHub-learned | `i-gh` | **not the GitHub logo** (trademark): a box of code + lightbulb: rounded rect (3,6,12,12,r2) with `M6.5,10.5 l-1.5,1.5 1.5,1.5 M11.5,10.5 l1.5,1.5 -1.5,1.5`; bulb circle r3.5 at (18,7) fill `--gold-soft` + base `M17,11.5 h2` |
| Verdict: keep (คงไว้) | `i-keep` | thumbs-free: circle r10 fill `--buy-bg` + check `M7.5,12.5 l3,3 6,-6.5` |
| Verdict: watch (เฝ้าดู) | `i-watch` | eye: `M2.5,12 c3,-5.5 16,-5.5 19,0 c-3,5.5 -16,5.5 -19,0 z` fill `--gold-soft`; pupil circle r3 filled |
| Verdict: retrain (ส่งไปเรียนใหม่) | `i-retrain` | graduation cap: diamond `M2,9 l10,-5 10,5 -10,5 z` fill `--sell-bg`; `M6,11 v4.5 c3,2.5 9,2.5 12,0 V11`; tassel `M21,9 v5` |
| Trophy / spawn | `i-trophy` | cup `M7,4 h10 v5 a5,5 0 0 1 -10,0 z` fill `--gold-soft`; handles `M7,6 H4.5 a2.5,2.5 0 0 0 5,4` mirrored; stem `M12,14 v3`; base `M8,20 h8`; small "+" top-right `M19,2 v4 M17,4 h4` |
| Death | `i-ghost` | ghost: `M5,20 V11 a7,7 0 0 1 14,0 v9 l-2.3,-2 -2.4,2 -2.3,-2 -2.4,2 -2.3,-2 z` fill `--dead-bg`; X eyes small crosses at (9.5,11) and (14.5,11) |
| Gold bar | `i-gold` | trapezoid `M3,18 h18 l-3,-8 H6 z` fill `#F4B400` (fixed), top edge `M6,10 l1.5,-3 h9 l1.5,3` fill `#FFD95A`; shine `M8,13 l2,0` white |
| Team of 3 | `i-team` | three heads: circles r3 at (6,9),(12,7),(18,9) + shoulders arcs under each |
| Wallet / money | `i-wallet` | rounded rect (3,7,18,13,r3) fill `--gold-soft`; flap `M3,10 h18`; clasp rounded rect (15,12,6,4,r2) |
| Warning (caveat) | `i-warn` | rounded triangle `M12,3 L22,20 H2 z` fill `--gold-soft`; `M12,9 v5`; dot r1.2 at (12,17) |
| Chevron (details) | `i-chev` | `M8,10 l4,4 4,-4` — rotates 180° when `[open]` |

Define each once in a hidden `<svg><symbol id="i-…">` sprite at the top of `<body>`, use `<svg class="i" aria-hidden="true"><use href="#i-buy"/></svg>`. Icons are always next to a text label, so `aria-hidden` is correct. Size: 20px inline, 24px in pills, 32px in rule cards.

---

## 6. Page layout (mobile-first, 390px → 1280px)

Global: no tables. Sticky top nav of chips (horizontal scroll inside itself only, `overflow-x:auto`, page never scrolls sideways). Order of sections below is final. Headlines are templates — the developer fills numbers from data; wording shown is the default for the current data.

### 6.0 Nav (sticky top, bg `--bg`, bottom border dashed)
Chips, 48px tall, pill style, icon + word: `ทีม` (i-team) · `ไม้ล่าสุด` (i-entry) · `กติกา` (i-trophy) · `เวลา` (i-clock) · `หัวหน้า` (i-watch) · `ย้อนหลัง` (i-cal) · `GitHub` (i-gh). Cut "ต่อจากนี้" from nav (merged into footer card).

### 6.1 Hero (gold band, `--gold` bg, ink text, toon bottom edge = 2.5px ink line)
- Top row pill: `บัญชีจำลอง · ไม่ใช่เงินจริง` (ink outline pill, always visible).
- **h1 (finding):**
  - nobody traded yet: `ตลาดเปิดแล้ว ทั้ง 10 ทีมยังรอจังหวะ`
  - some holding: `{n} ทีมถือไม้อยู่ · เงินรวม {+x.x%}`
  - someone died this week: prefix `{n} ทีมตายแล้ว · `
- Sub line (meta 14px): `สัปดาห์ที่ {week} · อัปเดต {date time} น.`
- Right/below: **gold price card** (white card, toon outline): `i-gold` + `ราคาทองตอนนี้` / big `3,652.92` / `USD ต่อออนซ์`. Host mascot ทองน้อย (72px phone / 120px desktop) peeks from the card's top-right corner.
- **Scoreboard strip** (4 mini cards, 2×2 on phone, 4 in a row desktop; each = icon + big number + label):
  1. i-team `10/10` `ทีมยังรอด`
  2. i-wallet `10,000` `เงินรวม USD` + chip `+0.0%`
  3. i-buy/i-sell `0` `ทีมถือไม้` + tiny breakdown `Buy 0 · Sell 0`
  4. i-wait `10` `ทีมรอจังหวะ`
  (Replaces the old KPI "ไม้ที่ปิดแล้วทั้งสนาม" — move that count to the ไม้ล่าสุด headline.)

Desktop (≥900px): h1 + meta left (60%), price card right (40%); scoreboard full width below.

### 6.2 ทีม — team cards (replaces the team table)
- **h2:** template `ใครได้ ใครเสีย: {best team} นำ {+x%} · {worst team} {−y%}`; when all flat: `ยังไม่มีใครได้หรือเสีย ทุกทีมยังมี 1,000 USD เท่ากัน`.
- Lead (one line): `เงิน = เงินในบัญชีรวมกำไร/ขาดทุนของไม้ที่ยังถืออยู่`
- **Grid:** 1 column <600px, 2 columns 600–1023px, 3 columns ≥1024px; gap 16px.
- **Sort:** holding a trade first (by |floating P&L| desc) → waiting (by equity desc) → children → dead last.
- **Card anatomy** (toon card, padding 16px):
  ```
  [mascot 72]  T03 · เต่าทะเล                 [verdict chip]
               ใจเย็น รอทะลุกรอบ (1-line nickname)
  ───────────────────────────────────────────────
  1,000.00 USD                         [ +0.0% ]   ← Mitr 30px; chip coloured buy/sell/neutral
  ┌ state pill ─────────────────────────────────┐
  │ i-buy  ถือ Buy 0.03 lot · ตอนนี้ +12.40 USD │  (or i-wait "รอจังหวะ · ยังไม่มีไม้")
  └─────────────────────────────────────────────┘
  [price ruler — only when holding, see below]
  ▸ ดูสูตรและความเสี่ยง   (details, 48px tall)
  ```
  - **Verdict chip** (top-right, from manager_notes): i-keep `คงไว้` (buy colours) / i-watch `เฝ้าดู` (gold-soft bg, `--gold-text`) / i-retrain `เรียนใหม่` (sell colours).
  - **Nickname line** (new, short, from the mascot table): e.g. T01 `เหยี่ยวไล่เทรนด์`, T02 `ปลาว่ายทวนน้ำ`, T03 `เต่าใจเย็น รอทะลุกรอบ`, T04 `ฮีโร่ตามเส้นซูเปอร์เทรนด์`, T05 `จรวดรอจุดระเบิด`, T06 `แพะรอย่อแล้วปีน`, T07 `นากลอยตามน้ำ`, T08 `นกฮูกนับโหวต 5 เสียง`, T09 `แมวรอโผล่จากกล่องเอเชีย`, T10 `กบกระโดดข้ามเส้นเมื่อวาน`. Children: `ลูกของ {parent} · รุ่น {gen}`.
  - **Floating P&L** = `equity − balance` (pos has no pnl field).
  - **Price ruler** (holding only): a 100%-wide horizontal track 8px tall, rounded, `--sell-bg` left part → `--buy-bg` right part for Buy (mirror for Sell). Three markers with labels underneath: `i-sl SL 3,610.00` at one end, `i-entry เข้า 3,650.00`, `i-tp TP 3,720.00` at the other end; current price = small ink triangle ▼ above the track positioned at `(price−SL)/(TP−SL)` clamped 0–100%. Labels 14px, tabular nums; if they would collide on 390px, put SL left-aligned, TP right-aligned and entry on a second line centered.
  - **Details (collapsed):** idea sentence; `กรอบเวลา 1 ชม. · Buy อย่างเดียว` (or `Buy และ Sell`); `เสี่ยงต่อไม้ 3.7% ของเงิน`; `หัวหน้าว่า: {note, first sentence}`; `ความเสี่ยง {m.risk} · โอกาสเงินหมด {p_bust}%`; `เทรดแล้ว {n} ไม้ · ชนะ {wins}`.
  - **Dead card:** bg `--dead-bg`, mascot dead state, money struck through with `ตายเมื่อ {date}` and cause in one line, no ruler, details still available.
- Above the grid, a **filter-free summary row** of 4 small pills: `i-buy ถือ Buy {n}` `i-sell ถือ Sell {n}` `i-wait รอ {n}` `i-ghost ตาย {n}` (non-interactive).

### 6.3 ไม้ล่าสุด (recent closed trades)
- **h2:** `ไม้ที่ปิดแล้ว {N} ไม้ · ได้ {a} เสีย {b}`; if none: `ยังไม่มีไม้ที่ปิด`.
- List (max 8), each row = 40px mascot + `เต่าทะเล · Buy 0.02 lot` / right side `+18.20 USD` coloured + under it meta `ปิดเพราะถึง TP · 21 ธ.ค. 14:00`. Row min-height 56px, dashed divider.
- Empty state: host mascot ทองน้อย (wait face, 96px) + `ทีมจะออกไม้เองเมื่อสัญญาณของสูตรครบ ไม่ต้องทำอะไร`.

### 6.4 กติกา (rules) — merge "ทีมละ 3 คน / บัญชี / ตาย / ขยายทีม"
- **h2:** `กติกา: เงินหมดคือตาย กำไรแรงได้แตกทีม`
- 4 toon cards, 1 col phone / 2×2 tablet / 4 in a row desktop. Each: icon 32px in a gold-soft circle 56px, title, ≤2 short lines.
  1. i-team `ทีมละ 3 ตำแหน่ง` — `คนคิดจังหวะ · คนดูตลาด · คนกดเทรด`
  2. i-wallet `ทุนทีมละ 1,000 USD` — `ไม้ละ 0.01–0.05 lot · เลเวอเรจ 1:100` (spread/stop-out → details `ดูตัวเลขบัญชี`)
  3. i-ghost `เงินหมด = ตาย` — `เปิดไม้เล็กสุดไม่ได้แล้ว ทีมจบ ไม่เติมเงิน`
  4. i-trophy `กำไรแรง = แตกทีม` — `สัปดาห์เดียว +50% ได้ทีมลูก 1 ทีม · +100% ได้ 2 ทีม`
- Under card 4, a tiny inline illustration: parent mascot → arrow → 2 child mascots (40px) with egg badges.

### 6.5 เวลา (schedule)
- **h2:** `ระบบเดินเอง: เช็คทุกชั่วโมง เรียนทุกคืน สรุปทุกเสาร์`
- Vertical timeline on phone (left rail 4px gold, nodes = 40px gold circles with icon), horizontal 4-step on desktop:
  1. i-clock `ทุกชั่วโมง` — `ทุกทีมดูกราฟใหม่ แล้วตัดสินใจเปิด/ปิดไม้`
  2. i-book `{next_learn date}` badge `ครั้งถัดไป` — `เรียนรู้ประจำวัน: ลองปรับสูตร เก็บเฉพาะที่ทดสอบแล้วดีขึ้น`
  3. i-cal `{next_review date}` badge `ครั้งถัดไป` — `สรุปสัปดาห์ที่ {week}: นับกำไร แตกทีม เก็บทีมที่ตาย`
  4. i-gh `ทุกเสาร์` — `หัวหน้ารีวิว และหาวิธีใหม่จาก GitHub มาสอบ`
- "Next" items get a gold-soft highlight bg.

### 6.6 หัวหน้าว่าไง (manager verdicts)
- **h2:** `หัวหน้าว่า: เก็บไว้ {k} ทีม เฝ้าดู {w} ทีม ส่งเรียนใหม่ {r} ทีม` (current: 3 / 5 / 2).
- Three verdict lanes (stacked on phone, 3 columns desktop), each a toon card with header icon + word + count, and inside a wrap of 40px mascots with name under each (`เต่าทะเล`). Lane colours: keep = buy-bg header, watch = gold-soft, retrain = sell-bg.
- Below: **"หัวหน้าสรุป"** speech-bubble card (toon bubble, tail pointing to a 56px ทองน้อย host mascot) showing the first 2 summary bullets; rest in `<details>` `อ่านที่หัวหน้าเขียนทั้งหมด ({n} ข้อ)`.

### 6.7 ผลย้อนหลัง 2 ปี (backtest)
- **h2:** `ย้อนหลัง 2 ปี: {x} จาก 10 ทีมชนะการถือทองเฉยๆ` (compute from study.json vs buy_hold).
- Lead: `ทดสอบกับช่วงที่ทีมไม่เคยเห็นตอนเรียน · ทุน 1,000 USD · ถือทองเฉยๆ ได้ {+bh%}`
- Horizontal bar list sorted desc. Row: 40px mascot · name (16px) + meta `ลดลงหนักสุด {dd}%` (14px) · value right (Mitr 18px, coloured). Bar on its own line under the name on phone (full width), inline on desktop. Bars: fill `--gold` with 2px ink outline and 3px flat shadow (toon); negative bars `--sell-bg` fill growing left from a zero line. A dashed vertical reference line at the buy-and-hold value labelled `ถือทองเฉยๆ {+bh%}`.
- **Caveat card** right after (i-warn, gold-soft bg, 2.5px ink border): keep the current note text but split into 2 short sentences: `ช่วงนั้นทองขึ้นแรง ตัวเลขจึงดูดีกว่าที่ควรหวัง` / `ตอนทองร่วง (ก.ย.–พ.ย. 2026) ทีมเทรนด์ชั้นนำขาดทุน 38–40%`. Leverage sentence goes to details.

### 6.8 เรียนจาก GitHub (replaces the GitHub table)
- **h2:** `เรียนจาก GitHub: ผ่านการสอบ {p} จาก {n} วิธี`
- Lead (1 line): `อ่านโค้ดที่คนแชร์ไว้ แล้วเขียนใหม่ในระบบเรา สอบแบบเดียวกับทีมหลัก`
- Card grid (1 col phone, 2 tablet, 3 desktop). Each card:
  - top-right **stamp**: passed = rotated −8° rounded rect, 2.5px `--buy` border, text `ผ่าน · เข้าห้องสมุด`; failed = `--sell` border `ตกรอบ`.
  - title (Mitr 19px) + i-gh + source as a link `freqtrade/freqtrade-strategies` (link text = repo path, 48px tall tap area via padding).
  - 3 mini stats in a row: `สอบ 2 ปี +151%` · `ลดลงหนักสุด 30%` · `ตอนทองร่วง +31%` (each label 14px above value 18px).
- Note card (i-warn): keep "ระบบความผันผวน…" + "ข้าม repo ที่ดูเป็นมัลแวร์" as 2 bullets.

### 6.9 Footer (merge "ต่อจากนี้" + links + disclaimer)
- Toon card `ต่อจากนี้` with ทองน้อย: 2 bullets max (`ตอนนี้ระบบเดินจากเครื่องของ Claude` / `สร้าง repo trading-arena บน GitHub (Public) แล้วจะมีหน้าเว็บสดที่ขยับทุก 5 วินาที`).
- Links row (48px chips): `ผล backtest เต็ม` · `รายงานหัวหน้า` · `ย้อนหลัง 3 เดือน`.
- Disclaimer 14px: `บัญชีจำลอง ไม่ได้ส่งคำสั่งไปโบรกเกอร์ใดๆ ไม่ใช่คำแนะนำการลงทุน`. Footer bg `--gold-soft`, not the dark band.

### What to cut / merge from the current page
- Cut: all 3 tables; the `.stack` table CSS and the MutationObserver script; dark header band; "ไม้ที่ปิดแล้วทั้งสนาม" KPI (moved into 6.3 h2); "ต่อจากนี้" section & nav item (→ footer); risk/p_bust/tf/risk% from card face (→ details); "PAXG แทน XAUUSD" from the price card face (→ meta line `อ้างอิงราคา PAXG` 14px).
- Merge: rules 4 cards keep, but shorten copy; manager section = verdict lanes + bubble (the per-team verdict also shows as a chip on each card).
- Add: mascots, state pill, price ruler, verdict lanes, buy-and-hold reference line, GitHub stamps.
- Keep the `claude:search` meta but update its description to mention the cartoon team cards.

Target phone height: ≤ 6,500px with current data (was 8,120px), and the 10 team cards should fit in ≈ 2,600px (≈ 250px per waiting card).

---

## 7. Thai microcopy guidelines

1. **Plain words before jargon.** Say `ถือไม้` / `ยังไม่มีไม้` / `รอจังหวะ`, not "open position". Keep `Buy`, `Sell`, `SL`, `TP`, `lot` in English (the owner knows them) but always pair once with Thai: `SL (จุดตัดขาดทุน)` in the rules card; in cards use the short form.
2. **Headline = finding with a number.** `8 จาก 10 ทีมชนะการถือทองเฉยๆ`, not `ผลการทดสอบย้อนหลัง`.
3. **≤ 2 lines per item on a phone** (~40 Thai chars per line at 16px/390px). If longer, cut or move to details.
4. **Numbers:** `1,000.00 USD` for money, `+12.4%` with sign always, thin space not needed; dates `21 ธ.ค. 14:00 น.` (Thai month abbrev, 24-h, Thai time). Never Buddhist/Gregorian mix: use ค.ศ. year only where a year is needed (`2026`), consistent with current page.
5. **Friendly, not cute-silly.** Nicknames add personality (`เต่าใจเย็น`), but state lines stay factual (`ถือ Sell 0.02 lot · ตอนนี้ −8.10 USD`).
6. **Use ค่ะ/ครับ nowhere** (neutral voice), no exclamation marks except the hero when a team spawns (`แตกทีมใหม่แล้ว!`).
7. Examples:
   - waiting: `รอจังหวะ · ยังไม่มีไม้`
   - holding: `ถือ Buy 0.03 lot · ตอนนี้ +12.40 USD`
   - dead: `ตายแล้ว · เงินหมดเมื่อ 3 ม.ค.`
   - child: `ทีมลูกของ เต่าทะเล · รุ่น 2`
   - verdicts: `คงไว้` / `เฝ้าดู` / `เรียนใหม่` (shorter than "ส่งไปเรียนใหม่" in chips; full phrase in lane header)
   - details toggle: `ดูสูตรและความเสี่ยง`
   - empty trades: `ยังไม่มีไม้ที่ปิด ทีมจะออกไม้เองเมื่อสัญญาณครบ`

---

## 8. Acceptance checklist

Layout & responsiveness
- [ ] At 390px and 1280px: `document.documentElement.scrollWidth === innerWidth` (no horizontal scroll), in light and dark.
- [ ] No `<table>` elements on the page.
- [ ] Team grid: 1 col at 390, 3 cols at 1280; cards sorted holding → waiting → child → dead.
- [ ] Phone page height ≤ 6,500px with current data.

Type & readability
- [ ] Fonts load: Mitr (headings/numbers) and Noto Sans Thai Looped (body); Thai tone marks are not clipped anywhere (check h1, pills, stamps).
- [ ] Body text ≥16px; no computed font-size <13px anywhere (script check over all text nodes); meta ≥14px.
- [ ] Every h2 states a finding with a number from data (not a plain label).

Colour & a11y
- [ ] All text/background pairs ≥4.5:1 (large Mitr ≥24px may be ≥3:1) in both themes; mascots look identical in both themes (sticker disc).
- [ ] Root `data-theme="dark"`, `"light"` and none (OS preference) all render correctly.
- [ ] State is readable without colour: each card has the word Buy / Sell / รอจังหวะ / ตายแล้ว and an icon.
- [ ] Every interactive element (nav chips, details summaries, links) ≥44×44px (target 48).
- [ ] Mascot SVGs have `role="img"` + Thai `aria-label` (`เต่าทะเล: ถือ Buy`); icon SVGs are `aria-hidden="true"` next to visible text.
- [ ] `prefers-reduced-motion: reduce` → no animations at all.
- [ ] No emoji characters used as icons; no `<img>` with remote `src`; only Google Fonts as external resource.

Toon look
- [ ] Cards have 2.5px ink outline + 4px flat offset shadow; no gradients; no purple; page bg is warm paper / cocoa, not navy or black.
- [ ] 10 distinct team mascots, each 10–25 SVG elements, recognisable at 40px; face changes for buy / sell / wait / dead; child = parent body + egg badge + dashed disc; dead = grey + X eyes.
- [ ] Icon sprite defined once; icons use `currentColor`.

Data correctness
- [ ] Equity, % vs 1,000, floating P&L (`equity − balance`), lots/entry/SL/TP match `docs/live.json` for each team.
- [ ] Price ruler only on holding teams; current-price marker clamped inside the track.
- [ ] Verdict chips & lane counts match `state/manager_notes.json` (current: คงไว้ 3, เฝ้าดู 5, ส่งไปเรียนใหม่ 2).
- [ ] Backtest "x จาก 10 ชนะถือทองเฉยๆ" and GitHub "ผ่าน p จาก n" are computed, not hard-coded.
- [ ] Generator still writes one self-contained `docs/summary.html` with `python3 -m arena.summary_page` (or current entry point); also test with a fake live.json containing one Buy, one Sell, one dead and one gen-2 child team so every state is rendered.
- [ ] `บัญชีจำลอง · ไม่ใช่เงินจริง` visible in the first screen on phone.
