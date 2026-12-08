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

    picks = [("ship", "1 Ship"), ("base", "2 Mining/defense")]
    buttons = "".join(
        f'<button type="button" aria-pressed="{"true" if i == 0 else "false"}" data-src="mock/tree_{p}.png" '
        f'data-alt="Station screen, upgrade tree, {lbl} page">{lbl}</button>' for i, (p, lbl) in enumerate(picks))
    tree_mock = f"""
<figure class="panel mock" data-mock id="mock-tree">
  <div class="stage"><img src="mock/tree_ship.png" width="1920" height="1080" alt="Station screen, upgrade tree, 1 Ship page"></div>
  <figcaption class="cap">
    <div class="toggle" role="group" aria-label="Tree page">{buttons}</div>
    <h3>The tree at the station</h3>
    <p class="muted">Press E at the station as now. Each branch is a row: its upgrades run left to right, joined by a line that lights up as you buy, and the signature unlock sits at the end in a double frame. Under every box is its price, gold when you can afford it. The second line in each box is the bonus that comes with it. The strip at the bottom explains the selected box and has the buy button. The <b>Ship</b> page here has boost at level 1, sniper at 2, turret maxed with Rampage next (850 credits short), hull at 1 and no shield yet. The <b>Mining/defense</b> page has supplies you can buy any time (drills, mines, repair), the mining branch up to the ring, the sentry branch, and a Build row where you buy sentries of the kinds you've unlocked.</p>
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
        chip = '<span class="chip">Recommended</span>' if rec else ""
        return f"""<div class="option{' rec' if rec else ''}">{chip}<h3>{esc(title)}</h3><div class="imgs">{media}</div><p class="muted">{text}</p></div>"""

    layout_q = f"""
<div class="panel decision" id="q-layout">
  <div class="q"><span class="num">1</span><h3>How big is the tree screen?</h3></div>
  <p class="muted">The station screen doesn't pause the game, so its size decides how much of the fight you can still see while shopping.</p>
  <div class="options">
    {option(True, "A. Rows in today's station panel", "", "What's drawn above. The tree fits the same box as today's shop on the right of the screen, so your ship, the station and anything coming at you stay in view. Two pages, one per hub. The cost: box labels are short (LV 1, +10% DMG), and the long explanation sits in the strip at the bottom.")}
    {option(False, "B. A full-screen tree", "", "The whole tree on one big screen, branching out from the two hubs like your drawing. Easier to take in at a glance and room for longer labels, but it covers the fight, so you'd need to clear the area before shopping. Not drawn yet; I'll mock it if you want to compare.")}
  </div>
</div>"""

    keys = [("E at the station", "Open or close the tree"), ("1 / 2", "Ship page / Mining-defense page"),
            ("Arrow keys or mouse", "Pick a box"), ("Enter or click Buy", "Buy the selected box"),
            ("V", "Invulnerability, once you own it"), ("R", "Place a sentry, as now")]
    keys_html = "".join(f"<li><kbd>{esc(k)}</kbd><span class=\"muted\">{esc(v)}</span></li>" for k, v in keys)

    page = f"""<title>BitMiner Upgrade Tree Art</title>
<meta name="claude:viewport-fit-sides" content="cover">
<meta name="claude:search" content="BitMiner upgrade tree art review: tree screen mocks, branch node states, chain counter, rampage, invulnerability, supernova, ring pulse and laser sentry animations">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;600&family=Silkscreen&display=swap">
<style>{CSS}{EXTRA_CSS}
.decision .imgs:empty {{ display: none; }}
</style>
<div class="wrap">

<header>
  <span class="eyebrow">Sprint 14 · Upgrade tree · Round 1</span>
  <h1>Upgrade tree art</h1>
  <p class="lead">Everything new that the upgrade tree needs, drawn on the game's 640×360 grid before any of it goes into the game: the tree at the station, its node boxes and icons, the kill chain counter, and the six signature power moves. Each power move has its own look and feeling, all in your cyan and white, with gold kept for credits. Prices and numbers are the plan's starting values.</p>
  <nav class="jump" aria-label="Sections">
    <a href="#tree">The tree</a><a href="#decisions">Your decision</a><a href="#pieces">Boxes and icons</a>
    <a href="#chain">Chain counter</a><a href="#moves">Power moves</a><a href="#keys">Keys</a><a href="#next">What's next</a>
  </nav>
</header>

<section id="tree">
  <div class="section-head">
    <h2>The tree</h2>
    <p class="muted">Switch pages with the buttons under the screen.</p>
  </div>
  {tree_mock}
</section>

<section id="decisions">
  <div class="section-head">
    <h2>Your decision</h2>
    <p class="muted">One call before the tree gets built. Everything else on this page just needs a yes or a change.</p>
  </div>
  <div class="decisions">{layout_q}</div>
</section>

<section id="pieces">
  <div class="section-head">
    <h2>Boxes and icons</h2>
    <p class="muted">Every box uses the same four states, so you can read a whole branch at a glance.</p>
  </div>
  <div class="grid">
    {t("sprites", "node_states", "Box states", "66×22 px", "Owned boxes are lit cyan. The next one you can buy has a bright blinking edge and a gold price. Next but too expensive: a dim edge and a grey price. Locked (buy the one before it first): dark and grey. Signature unlocks get a second frame and bright corners.", wide=True)}
    {t("sprites", "icons_main", "Upgrade icons", "13 px", "Today's icons for boost, sniper, turret (auto cannon), shield, lasso, ring, drill, mine and repair, plus a new one for the hull: your ship's plating with a cyan cross.", wide=True)}
    {t("sprites", "icons_sig", "Signature icons", "13 to 17 px", "Unlimited missiles (a missile with an infinity sign), the laser, rampage (shots bursting outward), invulnerability (a white shield with a gold edge), supernova, ring pulse (rings rolling out), the laser sentry, and the chain for the HUD.", wide=True)}
  </div>
</section>

<section id="chain">
  <div class="section-head">
    <h2>Chain counter</h2>
    <p class="muted">Your kill chain sits top centre, right under the wave banner, where your eye already goes.</p>
  </div>
  <div class="grid">
    {t("sprites", "chain_states", "How it reads", "112×16 px", "Before the 5th kill it's dim and pays x1.0. From the 5th kill it lights up and the gold multiplier climbs 0.1 for every 5 kills. The thin bar along the bottom drains while you go without a kill and turns pink when the chain is about to break. At 50 kills it reads MAX X2.0 and the frame blinks gold.", wide=True)}
  </div>
  {mock("in_game", "Mid-fight with a chain going", "Wave 21, 31 kills into a chain at x1.6. Kill pops show what each kill pays with the chain applied. The invulnerability slot sits left of the console with its key, V, and lights up when it's ready. Switch on the CRT filter to compare. The console's armor row will show your hull level instead, since the ship armor upgrade moves into the hull branch.")}
</section>

<section id="moves">
  <div class="section-head">
    <h2>Power moves</h2>
    <p class="muted">One per branch, each with its own feeling. Timings are the plan's starting values and are shortened only where the caption says so.</p>
  </div>
  <div class="grid">
    {t("anims", "laser_spin", "Laser: burn through anything", "Sniper branch", "Hold fire to charge for 1.2 s (the ring round your ship fills like a clock), then a 4 s beam. Swing it in a full circle: every small ship it touches is gone, enemy shots it sweeps through are erased, and the tank only takes damage. One of 3 charges is used.", wide=True)}
    {t("anims", "rampage", "Rampage: they're afraid of you", "Turret branch", "The chain hits its cap of 50. Everyone gets the gold +1,000 CR payout. With the Rampage unlock, every enemy also turns and runs for 10 s (shortened here) with a small green exclamation mark over it, and none of them fire.", wide=True)}
    {t("anims", "invuln", "Invulnerability: untouchable", "Hull branch", "Press V and a white shell with crawling gold glints wraps your ship for 5 s. Shots that reach it just flash and vanish. You can't shoot, but you can fly into the swarm and drop a sentry with R. A bar under the ship shows the time left, then the slot counts down its 60 s cooldown.", wide=True)}
    {t("anims", "supernova", "Supernova: hit me, I dare you", "Shield branch", "Enemies pound your shield up close until it pops, and the pop blasts out as a bright ring that takes out everything near you. It rearms only once your shield has refilled completely.", wide=True)}
    {t("anims", "ring_pulse", "Ring pulse: this is my turf", "Mining branch", "A raid piles onto the ring and wears its health down. Once 10 or more enemies are close, or its health runs low, the ring fires on its own: a double shockwave rolls out from the band, wipes small ships off it and shoves guards away. Then it recharges.", wide=True)}
    {t("anims", "laser_sentry", "Laser sentry: the fortress bites back", "Sentry branch", "Today's laser on a sentry. It turns to line up as many enemies as it can, shows a faint dashed line along the shot, charges for 2 s while its lens fills, then fires a short beam. It's back in about 22 s, twice as fast as your own laser.", wide=True)}
    {t("sprites", "laser_sentry", "Laser sentry turret", "On the tier 1 base", "A thick emitter with cooling fins, so it reads as different from the twin-barrel auto cannon, the long sniper barrel and the missile pods. Its lens goes from dark to white as it charges.", span2=True)}
    {t("sprites", "cooldown", "Power move slot", "22 px", "Invulnerability is the only power move on a key, so it's the only one with a console slot: lit and blinking when ready, a dark wedge shrinking while it recharges.")}
  </div>
</section>

<section id="keys">
  <div class="panel next">
    <h2>Keys</h2>
    <p class="muted">V is new. Everything else works as it does now.</p>
    <ul class="keys">{keys_html}</ul>
  </div>
</section>

<section id="next">
  <div class="panel next">
    <h2>What's next</h2>
    <p>Once you've looked this over, sprint 14 builds the tree into the game: the tree data file and screen, every main upgrade and bonus, kill pay and chains, unlimited missiles, single-type sentries with shared upgrades, drills with no limit, and the tougher self-mending ring. The power moves come in the next two sprints. Every number goes in the data files and the in-game tuning menu.</p>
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
