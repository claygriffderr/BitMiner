"""Write the sprint 14 review page (index.html) next to the images made by `art.review14`.

    python -m art.review14 DIR     # builds the images, then this page
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from .review_page import CSS, JS, esc, img_tag, tile
from .review_page6 import EXTRA_CSS


def build(dest: Path) -> Path:
    meta = json.loads((dest / "meta.json").read_text())

    def t(kind, name, title, size, text, **kw):
        return tile(meta, kind, name, title, size, text, **kw)

    picks = [("tree_ship", "Ship page"), ("tree_ship_bonus", "Bonus picked"), ("tree_base", "Mining/defense page")]
    alts = {"tree_ship": "Upgrade tree, full screen, Ship page with Sniper 3 picked",
            "tree_ship_bonus": "Upgrade tree scrolled down to the hull branch, with the Hull 1 bonus picked",
            "tree_base": "Upgrade tree, Mining/defense page, with the ring's bonus picked"}
    buttons = "".join(
        f'<button type="button" aria-pressed="{"true" if i == 0 else "false"}" data-src="mock/{p}.png" '
        f'data-alt="{alts[p]}">{lbl}</button>' for i, (p, lbl) in enumerate(picks))
    tree_mock = f"""
<figure class="panel mock" data-mock id="mock-tree">
  <div class="stage"><img src="mock/tree_ship.png" width="1920" height="1080" alt="{alts['tree_ship']}"></div>
  <figcaption class="cap">
    <div class="toggle" role="group" aria-label="Tree view">{buttons}</div>
    <h3>The tree, full screen</h3>
    <p class="muted">Press E at the station and the game pauses behind the tree (the PAUSED tag sits by your credits). Each page starts from its hub on the left; a trunk runs down to every branch, and each branch runs left to right to its signature unlock in a double frame. Every main upgrade now shows its price inside the box, and its bonus hangs underneath in its own smaller box, joined by a short line. The bonus is dark until you buy the upgrade above it. You can pick a bonus on its own (try <b>Bonus picked</b>): the panel at the bottom says what it does and which upgrade it comes with. Picking a main upgrade shows its bonus right next to the buy button, so the two always read as one. The tree scrolls inside its window with the mouse wheel, with a scroll bar on the right and fading edges where it runs on.</p>
  </figcaption>
</figure>"""

    def mock(name: str, title: str, text: str) -> str:
        return f"""
<figure class="panel mock" data-mock id="mock-{name}">
  <div class="stage"><img src="mock/{name}.png" width="1920" height="1080" alt="{esc(title)}, clean"></div>
  <figcaption class="cap">
    <div class="toggle" role="group" aria-label="Screen filter for {esc(title)}">
      <button type="button" aria-pressed="true" data-src="mock/{name}.png" data-alt="{esc(title)}, clean">Clean</button>
      <button type="button" aria-pressed="false" data-src="mock/{name}_crt.png" data-alt="{esc(title)}, CRT filter">CRT filter</button>
    </div>
    <h3>{esc(title)}</h3>
    <p class="muted">{text}</p>
  </figcaption>
</figure>"""

    def option(rec: bool, title: str, media: str, text: str) -> str:
        chip = '<span class="chip">Picked</span>' if rec else ""
        return f"""<div class="option{' rec' if rec else ''}">{chip}<h3>{esc(title)}</h3><div class="imgs">{media}</div><p class="muted">{text}</p></div>"""

    def gif(name: str, alt: str) -> str:
        w, h = meta["anims"].get(name, (960, 540))
        return f'<img src="anim/{name}.gif" width="{w}" height="{h}" alt="{esc(alt)}" loading="lazy">'

    rage_q = f"""
<div class="panel decision" id="q-rampage">
  <div class="q"><span class="num">1</span><h3>What does the auto cannon's Rampage unlock add? Picked: missile storm</h3></div>
  <p class="muted">Every player now gets the rampage at the chain cap: the payout plus 10 s of double speed, healing and damage. The auto cannon's signature adds one more thing on top. You picked B, the missile storm, as the more intense and more unique of the three. All three are drawn at the same moment of a rampage so you can compare.</p>
  <div class="options">
    {option(False, "A. Rage beam", gif("rage_beam", "Rage beam: a constant orange-red beam sweeping a swarm during a rampage"), "A constant orange-red beam for the whole 10 s that you aim like a gun. It's the most dramatic of the three and still different from the sniper's laser, which charges, runs out and is cyan. Shots it crosses are erased, like the laser.")}
    {option(True, "B. Missile storm (picked)", gif("missile_storm", "Missile storm: homing missiles pouring out during a rampage"), "Homing missiles pour out from both sides nonstop for the 10 s, on top of your auto cannon. Strong against a spread-out swarm, but it overlaps with the sniper's unlimited missiles.")}
    {option(False, "C. Enemies flee", "", "The original plan: every enemy turns and runs for 10 s and none of them fire. Safer than A or B but less of a power trip, now that the rampage already doubles your power.")}
  </div>
</div>"""

    keys = [("E at the station", "Open the tree and pause; E again resumes"), ("1 / 2", "Ship page / Mining-defense page"),
            ("Mouse wheel", "Scroll the tree"), ("Arrow keys or mouse", "Pick a box, upgrade or bonus"),
            ("Enter or click Buy", "Buy the picked upgrade"),
            ("V", "Invulnerability, once you own it"), ("R", "Place a sentry, as now")]
    keys_html = "".join(f"<li><kbd>{esc(k)}</kbd><span class=\"muted\">{esc(v)}</span></li>" for k, v in keys)

    page = f"""<title>BitMiner Upgrade Tree Art</title>
<meta name="claude:viewport-fit-sides" content="cover">
<meta name="claude:search" content="BitMiner upgrade tree art review round 2: full-screen paused tree with bonus nodes and purchase glow, orange-red rampage, rage beam and missile storm options, power move animations">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;600&family=Silkscreen&display=swap">
<style>{CSS}{EXTRA_CSS}
.decision .imgs:empty {{ display: none; }}
</style>
<div class="wrap">

<header>
  <span class="eyebrow">Sprint 14 · Upgrade tree · Round 2</span>
  <h1>Upgrade tree art</h1>
  <p class="lead">Round 2, after your notes. The tree is now a full-screen page that pauses the game, with more room, one grid for everything, and every bonus in its own box hung under the upgrade it comes with. Buying an upgrade sends a glow round its box and down the line to light the bonus. The rampage now belongs to everyone and burns orange-red, and the auto cannon's unlock adds a missile storm.</p>
  <nav class="jump" aria-label="Sections">
    <a href="#changed">What changed</a><a href="#tree">The tree</a><a href="#buying">Buying</a><a href="#rampage">Rampage</a>
    <a href="#decisions">Your decision</a><a href="#pieces">Boxes and icons</a><a href="#moves">Other power moves</a><a href="#keys">Keys</a><a href="#next">What's next</a>
  </nav>
</header>

<section id="changed">
  <div class="panel next">
    <h2>What changed since round 1</h2>
    <ul>
      <li>The tree takes the whole screen and the game pauses while it's open.</li>
      <li>It sits in a scrolling window, so branches get room to breathe: wider boxes, wider gaps, group headings, and a hub with a trunk on the left.</li>
      <li>Every bonus is its own box under its upgrade, joined by a line, and you can pick it to read about it.</li>
      <li>Buying an upgrade runs a glow round its box and down the line, then lights the bonus.</li>
      <li>Rampage is orange-red. At the chain cap the chain bar and the screen's edges turn the same orange-red, and for 10 s your speed, healing and damage double. That's for everyone; the auto cannon's unlock adds a missile storm.</li>
    </ul>
  </div>
</section>

<section id="tree">
  <div class="section-head">
    <h2>The tree</h2>
    <p class="muted">Switch views with the buttons under the screen.</p>
  </div>
  {tree_mock}
  <div class="grid">
    {t("anims", "tree_scroll", "Scrolling the tree", "Mouse wheel", "The ship page is taller than the window, so it scrolls. The scroll bar on the right shows where you are, and the top and bottom edges fade where there's more.", wide=True)}
  </div>
</section>

<section id="buying">
  <div class="section-head">
    <h2>Buying an upgrade</h2>
    <p class="muted">The glow is what ties an upgrade to its bonus.</p>
  </div>
  <div class="grid">
    {t("anims", "bonus_glow", "Buying Sniper 3", "Close-up, 4x", "Press Enter: the box flashes and the price becomes OWNED. Two sparks run round the box's edge from the top, lighting it as they go, meet at the bottom, run down the line together, then wrap round the bonus box, which flashes and lights up for good. About 1.5 s, and you can keep shopping while it plays.", wide=True)}
  </div>
</section>

<section id="rampage">
  <div class="section-head">
    <h2>Rampage</h2>
    <p class="muted">Orange-red is new to the palette: hotter than the pink-red of enemy fire, so it never reads as getting hit.</p>
  </div>
  <div class="grid">
    {t("anims", "rampage", "Rampage at the chain cap", "Everyone", "The chain hits 50: RAMPAGE in orange-red and the +1,000 CR payout. For 10 s (shortened here) the chain bar becomes a countdown, the screen's edges burn orange-red, your shots turn orange, you fly twice as fast with a streak behind you, every hit does double (the X2 pops), and your hull heals twice as fast. Enemies keep fighting. When it ends the edges fade and the chain starts over.", wide=True)}
    {t("sprites", "chain_states", "Chain counter", "112×16 px", "Dim before the 5th kill, then the gold multiplier climbs 0.1 for every 5 kills. The bar drains between kills and turns pink when the chain is about to break. At 50 the frame blinks orange-red, then the whole counter turns into the rampage countdown.", wide=True)}
  </div>
  {mock("in_game", "Mid-fight with a chain going", "Wave 21, 31 kills into a chain at x1.6. The counter sits top centre, under the wave banner. The invulnerability slot sits left of the console with its key, V. Switch on the CRT filter to compare.")}
</section>

<section id="decisions">
  <div class="section-head">
    <h2>Your decision</h2>
    <p class="muted">One pick before the tree gets built. Everything else on this page just needs a yes or a change.</p>
  </div>
  <div class="decisions">{rage_q}</div>
</section>

<section id="pieces">
  <div class="section-head">
    <h2>Boxes and icons</h2>
    <p class="muted">Every box uses the same states, so you can read a whole branch at a glance.</p>
  </div>
  <div class="grid">
    {t("sprites", "node_states", "Box states", "84×26 and 64×15 px", "Owned upgrades are lit cyan and say OWNED. The next one you can buy has a bright blinking edge and a gold price. Next but too expensive: a dim edge and a grey price. Locked: dark and grey. Signature unlocks get a second frame and bright corners. Bonus boxes are dark until their upgrade is bought, then lit; the picked box gets a white frame.", wide=True)}
    {t("sprites", "icons_main", "Upgrade icons", "13 px", "Today's icons for boost, sniper, auto cannon, shield, lasso, ring, drill, mine and repair, plus a new one for the hull: your ship's plating with a cyan cross.", wide=True)}
    {t("sprites", "icons_sig", "Signature icons", "13 to 17 px", "Unlimited missiles, the laser, the missile storm and rampage (both orange-red), invulnerability, supernova, ring pulse, the laser sentry, and the chain for the HUD.", wide=True)}
  </div>
</section>

<section id="moves">
  <div class="section-head">
    <h2>Other power moves</h2>
    <p class="muted">Unchanged from round 1. One per branch, each with its own feeling.</p>
  </div>
  <div class="grid">
    {t("anims", "laser_spin", "Laser: burn through anything", "Sniper branch", "Hold fire to charge for 1.2 s, then a 4 s beam. Swing it in a full circle: every small ship it touches is gone, enemy shots it sweeps through are erased, and the tank only takes damage.", wide=True)}
    {t("anims", "invuln", "Invulnerability: untouchable", "Hull branch", "Press V and a white shell wraps your ship for 5 s. Shots that reach it just flash and vanish. You can't shoot, but you can fly into the swarm and drop a sentry. Then a 60 s cooldown.", wide=True)}
    {t("anims", "supernova", "Supernova: hit me, I dare you", "Shield branch", "Enemies pound your shield up close until it pops, and the pop blasts out as a bright ring that takes out everything near you. It rearms once your shield has refilled.", wide=True)}
    {t("anims", "ring_pulse", "Ring pulse: this is my turf", "Mining branch", "Once 10 or more enemies are close to the ring, or its health runs low, the ring fires on its own: a double shockwave wipes small ships off it and shoves guards away. Then it recharges.", wide=True)}
    {t("anims", "laser_sentry", "Laser sentry: the fortress bites back", "Sentry branch", "It turns to line up as many enemies as it can, charges for 2 s, then fires a short beam. Back in about 22 s.", wide=True)}
    {t("sprites", "laser_sentry", "Laser sentry turret", "On the tier 1 base", "A thick emitter with cooling fins, so it reads as different from the other sentries. Its lens goes from dark to white as it charges.", span2=True)}
    {t("sprites", "cooldown", "Power move slot", "22 px", "Invulnerability is the only power move on a key, so it's the only one with a console slot.")}
  </div>
</section>

<section id="keys">
  <div class="panel next">
    <h2>Keys</h2>
    <p class="muted">V and the mouse wheel in the tree are new. Everything else works as it does now.</p>
    <ul class="keys">{keys_html}</ul>
  </div>
</section>

<section id="next">
  <div class="panel next">
    <h2>What's next</h2>
    <p>Signed off 2026-12-08: sprint 14 builds the tree into the game: the tree data file and the full-screen tree that pauses the game, every main upgrade and bonus, kill pay, chains and the rampage, unlimited missiles, single-type sentries with shared upgrades, drills with no limit, and the tougher self-mending ring. The power moves come in the next two sprints. Every number goes in the data files and the in-game tuning menu.</p>
    <p class="muted">Everything here is drawn by code in the repo, so changes are quick. The source is in <code>art/tree.py</code>.</p>
  </div>
</section>

</div>
<script>{JS}</script>
"""
    out = dest / "index.html"
    out.write_text(page)
    return out


if __name__ == "__main__":
    print(build(Path(sys.argv[1])))
