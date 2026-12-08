"""Images and animations for the sprint 14 review page (the upgrade tree and its power moves).

    python -m art.review14 DIR      # writes DIR/img, DIR/anim, DIR/mock, DIR/meta.json and DIR/index.html
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw

from . import effects as E, haul as Hl, hud, items as I, mockups, pix, pixfont, sprites as S, tree as T
from .palette import rgba
from .review6 import Review, _top, label, ship_parts

OUTLINE = I.OUTLINE
TAU = math.tau


def draw_ship(sc: pix.Scene, pos, angle: float, f: int = 0, thrust: bool = False, missiles: int = 6) -> None:
    body, fl = ship_parts(missiles, ("W",) if thrust else (), f)
    sc.blit_smooth(body, pos[0], pos[1], angle=angle, outline=OUTLINE, overlay=fl)


def ang_to(p0, p1) -> float:
    return mockups.heading(p0, p1)


def fwd(p, angle: float, dist: float) -> tuple[float, float]:
    a = math.radians(angle)
    return p[0] + math.sin(a) * dist, p[1] - math.cos(a) * dist


def ang_diff(a: float, b: float) -> float:
    return (a - b + 180) % 360 - 180


class Foe:
    def __init__(self, kind: str, pos, seed: int = 0):
        self.kind = kind
        self.pos = list(pos)
        self.vel = [0.0, 0.0]
        self.dead = -1          # frames since it blew up, -1 while alive
        self.seed = seed
        self.angle = 0.0
        self.flee = False
        self.hp = 1.0

    @property
    def alive(self) -> bool:
        return self.dead < 0

    def kill(self) -> None:
        if self.alive:
            self.dead = 0

    def draw(self, sc: pix.Scene, f: int, target=None) -> None:
        if self.alive:
            if target is not None and not self.flee:
                self.angle = ang_to(self.pos, target)
            spr = {"infantry": lambda: S.infantry((f + self.seed) % 2, angle=self.angle),
                   "guard": lambda: S.guard((f + self.seed) % 2, 0, angle=self.angle),
                   "tank": lambda: S.tank(f % 2, True, angle=self.angle),
                   "rapid": lambda: S.rapid_assault((f + self.seed) % 2, angle=self.angle)}[self.kind]()
            sc.blit(spr, *self.pos)
            if self.flee:
                sc.blit(T.flee_mark(f + self.seed), self.pos[0], self.pos[1] - 11, glow=0.3)
            if self.kind == "tank":
                sc.blit(E.health_bar(22, self.hp), self.pos[0], self.pos[1] - 19, glow=0.2)
        elif self.dead < 6:
            sc.blit(S.explosion(self.dead, "enemy", 25, self.seed + 3), *self.pos)
            self.dead += 1


class Shot:
    def __init__(self, pos, target, speed: float = 3.0):
        self.pos = list(pos)
        dx, dy = target[0] - pos[0], target[1] - pos[1]
        n = math.hypot(dx, dy) or 1
        self.v = (dx / n * speed, dy / n * speed)
        self.gone = -1

    def step(self) -> None:
        if self.gone < 0:
            self.pos[0] += self.v[0]
            self.pos[1] += self.v[1]

    def draw(self, sc: pix.Scene, f: int) -> None:
        if self.gone < 0:
            sc.blit(S.shot_infantry(f % 2), *self.pos)
        elif self.gone < 2:
            sc.blit(E.flare("player", self.gone), *self.pos)
            self.gone += 1


def backdrop(w: int, h: int, seed: int) -> Image.Image:
    return mockups.space_backdrop(w, h, seed=seed)


def ring_of(kind: str, centre, n: int, r0: float, r1: float, seed: int, phase: float = 0.0) -> list[Foe]:
    rng = pix.seeded(seed)
    out = []
    for i in range(n):
        a = phase + TAU * i / n + rng.uniform(-0.15, 0.15)
        r = rng.uniform(r0, r1)
        out.append(Foe(kind, (centre[0] + r * math.cos(a), centre[1] + r * math.sin(a)), seed=i))
    return out


# ---------------------------------------------------------------- boards

def boards(r: Review) -> None:
    kinds = [("BOOST", "boost"), ("SNIPER", "sniper"), ("AUTO CANNON", "auto"), ("HULL", "hull"), ("SHIELD", "shield"),
             ("LASSO", "lasso"), ("RING", "ring"), ("DRILL", "drill"), ("MINE", "mine"), ("REPAIR", "repair")]
    r.board("icons_main", [(lbl, S.tight(T.icon(k))) for lbl, k in kinds], 3, gap=10, zoom=2)
    sigs = [("MISSILES", "missiles_inf"), ("LASER", "laser"), ("STORM", "storm"), ("RAMPAGE", "rampage"), ("INVULN", "invuln"),
            ("NOVA", "supernova"), ("PULSE", "pulse"), ("LASER SENTRY", "sentry_laser"), ("CHAIN", "chain")]
    r.board("icons_sig", [(lbl, S.tight(T.icon(k))) for lbl, k in sigs], 3, gap=12, zoom=2)

    br = T.ship_page({"auto": 1})[2]
    n1, sig = br.nodes[1], br.nodes[3]
    items = [("OWNED", T.node_box(br.nodes[0], "owned")), ("CAN BUY", T.node_box(n1, "next")),
             ("CAN'T AFFORD", T.node_box(n1, "short")), ("LOCKED", T.node_box(br.nodes[2], "locked")),
             ("SIGNATURE", T.node_box(sig, "next")), ("SIG LOCKED", T.node_box(sig, "locked")),
             ("BONUS, LIT", T.bonus_box(br.nodes[0], True)), ("BONUS, DARK", T.bonus_box(br.nodes[1], False)),
             ("BONUS, PICKED", T.bonus_box(br.nodes[0], True, selected=True))]
    r.board("node_states", items, 3, gap=10, hud_piece=True)

    chains = [("3 KILLS", T.chain_counter(3, 0.8)), ("12", T.chain_counter(12, 0.9)),
              ("31, RUNNING OUT", T.chain_counter(31, 0.2)), ("50, MAX", T.chain_counter(50, 1.0, 0)),
              ("RAMPAGE, 6 S LEFT", T.chain_counter(50, 1.0, 0, rage=0.6))]
    r.board("chain_states", chains, 3, gap=10, hud_piece=True)

    ls = [("EMPTY", T.laser_sentry(0, 0.0)), ("CHARGING", T.laser_sentry(0, 0.5)), ("READY", T.laser_sentry(0, 1.0)),
          ("FIRING", T.laser_sentry(0, 1.0, firing=True)), ("AUTO", I.sentry("auto", 1)), ("SNIPER", I.sentry("sniper", 1)),
          ("MISSILE", I.sentry("missile", 1))]
    r.board("laser_sentry", ls, 3, gap=10, zoom=2)

    cds = [("READY", T.cooldown_slot(1.0, ready=True)), ("ACTIVE", T.cooldown_slot(0.05)),
           ("HALF", T.cooldown_slot(0.5)), ("ALMOST", T.cooldown_slot(0.9))]
    r.board("cooldown", cds, 3, gap=10, hud_piece=True, zoom=2)


# ---------------------------------------------------------------- animations

def laser_spin(r: Review) -> None:
    """Charge 1.2 s, then a 4 s beam swung through a full circle. Small ships vanish, enemy shots it
    sweeps through are erased, and the tank only takes damage."""
    W, H, k = 320, 180, 3
    bg = backdrop(W, H, 61)
    me = (160, 92)
    foes = ring_of("infantry", me, 11, 52, 86, 5, 0.3)
    tank = Foe("tank", (262, 52))
    foes.append(tank)
    rng = pix.seeded(9)
    shots: list[Shot] = []
    frames = []
    start = -60.0
    charge_n, beam_n, tail_n = 12, 40, 10
    L = 140
    for f in range(charge_n + beam_n + tail_n):
        sc = pix.Scene(W, H, k, )
        sc.base.paste(bg)
        # Enemy fire: a few shots fly in throughout.
        if f % 3 == 0:
            live = [e for e in foes if e.alive and e.kind == "infantry"]
            if live:
                src = live[rng.randrange(len(live))]
                shots.append(Shot(src.pos, me, 2.6))
        firing = charge_n <= f < charge_n + beam_n
        if f < charge_n:
            ang = start
        elif firing:
            ang = start + 360 * (f - charge_n) / (beam_n - 1)
        else:
            ang = start + 360
        for s in shots:
            s.step()
            if s.gone < 0 and math.hypot(s.pos[0] - me[0], s.pos[1] - me[1]) < 9:
                s.gone = 0
                s.v = (0, 0)
            if firing and s.gone < 0:
                sa = ang_to(me, s.pos)
                if abs(ang_diff(sa, ang)) < 7 and math.hypot(s.pos[0] - me[0], s.pos[1] - me[1]) < L:
                    s.gone = 0
        for e in foes:
            if not e.alive:
                continue
            ea = ang_to(me, e.pos)
            if firing and abs(ang_diff(ea, ang)) < 6 and math.hypot(e.pos[0] - me[0], e.pos[1] - me[1]) < L:
                if e.kind == "tank":
                    e.hp = max(0.35, e.hp - 0.06)
                    sc.blit(E.beam_contact("player", f), *e.pos)
                else:
                    e.kill()
            elif e.kind == "infantry":
                # Creep in a little.
                dx, dy = me[0] - e.pos[0], me[1] - e.pos[1]
                n = math.hypot(dx, dy) or 1
                e.pos[0] += dx / n * 0.25
                e.pos[1] += dy / n * 0.25
        for e in foes:
            e.draw(sc, f, me)
        for s in shots:
            s.draw(sc, f)
        if f < charge_n:
            I.draw_laser_charge(sc, me[0], me[1], ang, (f + 1) / charge_n, f)
        if firing:
            j = f - charge_n
            beam = I.laser_burst(L, j) if j < 2 else S.laser_player(L, f)
            c = fwd(me, ang, 9 + L / 2)
            sc.blit_smooth(beam, c[0], c[1], angle=ang, glow=1.0)
        draw_ship(sc, me, ang, f)
        charges = 3 if f < charge_n else 2
        for i in range(3):
            pip = hud.level_pips(1 if i < charges else 0, 1, size=4)
            sc.blit(pip, 8 + i * 7, H - 12, center=False, glow=0, hud=True)
        label(sc, "LASER", 31, H - 13, "hud_dim", centre=False)
        txt = "CHARGING 1.2 S" if f < charge_n else ("4 S BEAM. SPIN WITH IT" if firing else "BACK IN 45 S")
        label(sc, txt, W // 2, 6, "hud_text")
        frames.append(sc.render())
    r.anim("laser_spin", frames, 100, (W * k, H * k))


def _rage_hud(sc: pix.Scene, W: int, H: int, f: int, rage: float, strength: float) -> None:
    if strength > 0:
        sc.blit(T.rage_edges(W, H, strength, f), 0, 0, center=False, glow=0.5, hud=True)


def _streak(sc: pix.Scene, trail: list) -> None:
    """Orange afterimages behind the ship while the rampage doubles its speed."""
    d = sc.draw()
    tones = ("rage_hi", "rage", "rage", "rage_dark", "rage_dark")
    for j in range(1, min(len(trail), 6)):
        p0, p1 = trail[-j], trail[-j - 1]
        tone = tones[min(j - 1, len(tones) - 1)]
        d.line([p0, p1], fill=rgba(tone), width=2 if j < 3 else 1)


def _hull_gauge(sc: pix.Scene, value: float, rage: bool, H: int) -> None:
    g = hud.bar(54, value, "rage_hi" if rage else "ion", "console_mid", h=4)
    sc.blit(g, 30, H - 11, center=False, glow=0.3, hud=True)
    label(sc, "HULL", 6, H - 12, "rage_hi" if rage else "hud_dim", centre=False)


def rampage(r: Review) -> None:
    """The chain hits its cap: everyone gets the payout and a rampage. For 10 s the chain bar and the
    screen's edges burn orange-red, and the ship moves, heals and hits twice as hard."""
    W, H, k = 320, 180, 3
    bg = backdrop(W, H, 73)
    home = (150, 100)
    rng = pix.seeded(17)
    foes = ring_of("infantry", home, 12, 46, 88, 11, 0.0)
    foes += [Foe("rapid", (40, 40), 3), Foe("guard", (272, 150), 4), Foe("rapid", (290, 30), 5)]
    for e in foes:
        e.hp = 2
    pshots: list[list] = []     # [x, y, vx, vy, foe, rage]
    eshots: list[Shot] = []
    trail = []
    frames = []
    kills, cap_at = 46, None
    pos = list(home)
    aim = 0.0
    hull = 0.45
    N = 84
    rage_n = 60
    for f in range(N):
        sc = pix.Scene(W, H, k)
        sc.base.paste(bg)
        age = None if cap_at is None else f - cap_at
        raging = age is not None and age < rage_n
        strength = 0.0
        if age is not None:
            strength = min(1.0, (age + 1) / 4) if age < rage_n else max(0.0, 1 - (age - rage_n) / 5)
        # Move: slow drift before, fast loops during the rampage.
        if raging:
            t = age / rage_n * TAU * 1.5
            new = (home[0] + 70 * math.sin(t), home[1] + 32 * math.sin(2 * t))
        else:
            new = (pos[0] + (home[0] - pos[0]) * 0.2, pos[1] + (home[1] - pos[1]) * 0.2)
        trail.append(tuple(pos))
        pos = list(new)
        trail = trail[-8:]
        live = [e for e in foes if e.alive]
        # Refill the swarm during the rampage.
        if raging and f % 3 == 0 and len(live) < 15:
            side = rng.randrange(4)
            p = [(rng.uniform(10, W - 10), -6), (W + 6, rng.uniform(10, H - 10)),
                 (rng.uniform(10, W - 10), H + 6), (-6, rng.uniform(10, H - 10))][side]
            e = Foe("infantry", p, seed=f)
            e.hp = 2
            foes.append(e)
        live = [e for e in foes if e.alive]
        for e in live:
            dx, dy = pos[0] - e.pos[0], pos[1] - e.pos[1]
            n = math.hypot(dx, dy) or 1
            if n > 40:
                e.pos[0] += dx / n * 0.5
                e.pos[1] += dy / n * 0.5
        # Fire: every 2 frames, twice as often and twice as hard in the rampage.
        if live and (f % 2 == 0 or raging) and (cap_at is None or raging or age > rage_n + 3):
            tgt = min(live, key=lambda e: math.hypot(e.pos[0] - pos[0], e.pos[1] - pos[1]))
            want = ang_to(pos, tgt.pos)
            aim += max(-40, min(40, ang_diff(want, aim)))
            dx, dy = tgt.pos[0] - pos[0], tgt.pos[1] - pos[1]
            n = math.hypot(dx, dy) or 1
            sp = 9.0
            pshots.append([pos[0], pos[1], dx / n * sp, dy / n * sp, tgt, raging])
        for s in pshots:
            if s[4] is None:
                continue
            s[0] += s[2]
            s[1] += s[3]
            tgt = s[4]
            if tgt.alive and math.hypot(tgt.pos[0] - s[0], tgt.pos[1] - s[1]) < 6:
                tgt.hp -= 2 if s[5] else 1
                if raging:
                    sc.blit(pixfont.render("X2", "rage_hi"), tgt.pos[0] + 7, tgt.pos[1] - 9, glow=0.3, hud=True)
                if tgt.hp <= 0:
                    tgt.kill()
                    if cap_at is None:
                        kills += 1
                        if kills >= 50:
                            cap_at = f
                s[4] = None
            elif not (0 <= s[0] < W and 0 <= s[1] < H) or not tgt.alive:
                s[4] = None
        pshots = [s for s in pshots if s[4] is not None]
        # They keep shooting at you.
        if f % 4 == 0 and live:
            src = live[rng.randrange(len(live))]
            eshots.append(Shot(src.pos, pos, 2.4))
        eshots = eshots[-14:]
        for s in eshots:
            s.step()
        # Healing: twice as fast in the rampage.
        hull = min(1.0, hull + (0.012 if raging else 0.004))
        for e in foes:
            e.draw(sc, f, pos)
        for s in eshots:
            s.draw(sc, f)
        if raging:
            _streak(sc, trail + [tuple(pos)])
        for s in pshots:
            spr = T.rage_shot(S.shot_auto()) if s[5] else S.shot_auto()
            sc.blit_smooth(spr, s[0], s[1], angle=ang_to((0, 0), (s[2], s[3])))
        draw_ship(sc, pos, aim, f, thrust=raging)
        _rage_hud(sc, W, H, f, 0, strength)
        if raging:
            ch = T.chain_counter(50, 1.0, f, rage=1 - age / rage_n)
        else:
            ch = T.chain_counter(min(kills, 50) if cap_at is None else 0, 1.0 if f % 6 == 5 else 0.75, f)
        sc.blit(ch, (W - ch.width) // 2, 6, center=False, hud=True)
        _hull_gauge(sc, hull, raging, H)
        if age is not None and age < 26:
            if age < 18 or age % 2 == 0:
                b = T.banner("RAMPAGE", "rage", 2)
                sc.blit(b, (W - b.width) // 2, 30, center=False, glow=0.7, hud=True)
            sc.blit(T.payout_pop(1000), pos[0], pos[1] - 18 - min(10, age // 2), glow=0.4, hud=True)
        if raging:
            label(sc, "X2 SPEED, DAMAGE AND HEALING FOR 10 S", W // 2 + 30, H - 12, "rage_hi")
        elif age is not None:
            label(sc, "BACK TO NORMAL. THE CHAIN STARTS OVER", W // 2 + 30, H - 12, "hud_dim")
        else:
            label(sc, f"{50 - kills} MORE KILLS TO THE CAP", W // 2 + 30, H - 12, "hud_dim")
        frames.append(sc.render())
    r.anim("rampage", frames, 90, (W * k, H * k))


def _rage_scene(W, H, k, bg, f, age, rage_n) -> pix.Scene:
    sc = pix.Scene(W, H, k)
    sc.base.paste(bg)
    return sc


def rage_beam(r: Review) -> None:
    """Option: the auto cannon's signature turns every rampage into a 10 s constant beam you aim like a gun."""
    W, H, k = 320, 180, 3
    bg = backdrop(W, H, 91)
    me = (96, 104)
    foes = ring_of("infantry", (220, 90), 16, 10, 62, 23, 0.0)
    foes += [Foe("rapid", (250, 30), 2), Foe("rapid", (280, 150), 6)]
    tank = Foe("tank", (250, 120))
    tank.hp = 1.0
    foes.append(tank)
    rng = pix.seeded(5)
    eshots: list[Shot] = []
    frames = []
    N, rage_n = 60, 60
    L = 230
    ang = 40.0
    for f in range(N):
        sc = pix.Scene(W, H, k)
        sc.base.paste(bg)
        live = [e for e in foes if e.alive]
        # Sweep the beam back and forth across the swarm, which keeps pouring in.
        ang = 72 + 38 * math.sin(f / N * TAU * 1.5)
        if f % 2 == 0 and len(live) < 22:
            p = (W + 6, rng.uniform(15, H - 15)) if f % 4 else (rng.uniform(170, W - 10), -6 if f % 8 else H + 6)
            foes.append(Foe("infantry" if f % 6 else "rapid", p, seed=f))
        for e in live:
            if e.kind == "tank":
                continue
            dx, dy = me[0] - e.pos[0], me[1] - e.pos[1]
            n = math.hypot(dx, dy) or 1
            if n > 60:
                e.pos[0] += dx / n * 1.2
                e.pos[1] += dy / n * 1.2
        if f % 4 == 0 and live:
            src = live[rng.randrange(len(live))]
            eshots.append(Shot(src.pos, me, 2.4))
        for s in eshots:
            s.step()
            if s.gone < 0:
                sa = ang_to(me, s.pos)
                if abs(ang_diff(sa, ang)) < 5 and math.hypot(s.pos[0] - me[0], s.pos[1] - me[1]) < L:
                    s.gone = 0
        for e in live:
            ea = ang_to(me, e.pos)
            if abs(ang_diff(ea, ang)) < 5 and math.hypot(e.pos[0] - me[0], e.pos[1] - me[1]) < L:
                if e.kind == "tank":
                    e.hp = max(0.0, e.hp - 0.05)
                    sc.blit(pix.recolor(E.beam_contact("player", f), T.ION_TO_RAGE), *e.pos)
                    if e.hp <= 0:
                        e.kill()
                else:
                    e.kill()
        for e in foes:
            e.draw(sc, f, me)
        for s in eshots:
            s.draw(sc, f)
        eshots = eshots[-12:]
        beam = T.rage_shot(I.laser_burst(L, f) if f < 2 else S.laser_player(L, f))
        c = fwd(me, ang, 9 + L / 2)
        sc.blit_smooth(beam, c[0], c[1], angle=ang, glow=1.0)
        draw_ship(sc, me, ang, f, thrust=True)
        _rage_hud(sc, W, H, f, 0, 1.0)
        ch = T.chain_counter(50, 1.0, f, rage=1 - f / rage_n)
        sc.blit(ch, (W - ch.width) // 2, 6, center=False, hud=True)
        label(sc, "RAGE BEAM: ON FOR THE WHOLE RAMPAGE", W // 2, H - 12, "rage_hi")
        frames.append(sc.render())
    r.anim("rage_beam", frames, 90, (W * k, H * k))


def missile_storm(r: Review) -> None:
    """Option: the auto cannon's signature pours out homing missiles nonstop for the rampage's 10 s."""
    W, H, k = 320, 180, 3
    bg = backdrop(W, H, 97)
    me = (96, 104)
    foes = ring_of("infantry", (220, 90), 16, 10, 62, 23, 0.0)
    foes += [Foe("rapid", (250, 30), 2), Foe("rapid", (280, 150), 6)]
    tank = Foe("tank", (250, 120))
    foes.append(tank)
    rng = pix.seeded(8)
    eshots: list[Shot] = []
    missiles: list[list] = []   # x, y, vx, vy, target, boom frame
    frames = []
    N, rage_n = 60, 60
    aim = 70.0
    for f in range(N):
        sc = pix.Scene(W, H, k)
        sc.base.paste(bg)
        live = [e for e in foes if e.alive]
        if f % 2 == 0 and live:
            side = 1 if (f // 2) % 2 else -1
            a = math.radians(aim + 90 * side)
            tgt = live[rng.randrange(len(live))]
            missiles.append([me[0], me[1], math.sin(a) * 2.5, -math.cos(a) * 2.5, tgt, -1])
        if f % 4 == 0 and live:
            src = live[rng.randrange(len(live))]
            eshots.append(Shot(src.pos, me, 2.4))
        eshots = eshots[-12:]
        if f % 3 == 0 and len(live) < 22:
            foes.append(Foe("infantry", (W + 6, rng.uniform(20, H - 20)), seed=f))
        for e in live:
            if e.kind != "tank" and e.pos[0] > 200:
                e.pos[0] -= 1.0
        for s in eshots:
            s.step()
        for m in missiles:
            if m[5] >= 0:
                continue
            tgt = m[4]
            if not tgt.alive:
                alive = [e for e in foes if e.alive]
                if not alive:
                    m[5] = 0
                    continue
                tgt = m[4] = min(alive, key=lambda e: math.hypot(e.pos[0] - m[0], e.pos[1] - m[1]))
            dx, dy = tgt.pos[0] - m[0], tgt.pos[1] - m[1]
            n = math.hypot(dx, dy) or 1
            m[2] += dx / n * 1.6
            m[3] += dy / n * 1.6
            sp = math.hypot(m[2], m[3])
            if sp > 6.5:
                m[2] *= 6.5 / sp
                m[3] *= 6.5 / sp
            m[0] += m[2]
            m[1] += m[3]
            if n < 9:
                m[5] = 0
                if tgt.kind == "tank":
                    tgt.hp = max(0.0, tgt.hp - 0.12)
                    if tgt.hp <= 0:
                        tgt.kill()
                else:
                    tgt.kill()
        for e in foes:
            e.draw(sc, f, me)
        for s in eshots:
            s.draw(sc, f)
        for m in missiles:
            if m[5] < 0:
                sc.blit_smooth(S.missile_player(f), m[0], m[1], angle=ang_to((0, 0), (m[2], m[3])))
                d = sc.draw()
                d.line([(m[0] - m[2] * 0.6, m[1] - m[3] * 0.6), (m[0] - m[2] * 1.4, m[1] - m[3] * 1.4)], fill=rgba("rage_hi"))
                d.point((m[0] - m[2] * 2, m[1] - m[3] * 2), fill=rgba("rage_dark"))
            elif m[5] < 5:
                sc.blit(S.explosion(m[5], "player", 16, 3), m[0], m[1])
                m[5] += 1
        draw_ship(sc, me, aim, f, thrust=True)
        _rage_hud(sc, W, H, f, 0, 1.0)
        ch = T.chain_counter(50, 1.0, f, rage=1 - f / rage_n)
        sc.blit(ch, (W - ch.width) // 2, 6, center=False, hud=True)
        label(sc, "MISSILE STORM: NONSTOP MISSILES FOR THE RAMPAGE", W // 2, H - 12, "rage_hi")
        frames.append(sc.render())
    r.anim("missile_storm", frames, 90, (W * k, H * k))


def invulnerability(r: Review) -> None:
    """Press V: 5 s where nothing can touch you. You can't shoot, but you can fly in and build."""
    W, H, k = 320, 180, 3
    bg = backdrop(W, H, 88)
    foes = ring_of("infantry", (170, 92), 9, 62, 90, 21, 0.5)
    rng = pix.seeded(4)
    shots: list[Shot] = []
    path = [(70, 120), (110, 106), (150, 96), (172, 92), (176, 90)]
    frames = []
    on_from, on_to = 6, 46
    placed = None
    for f in range(60):
        sc = pix.Scene(W, H, k)
        sc.base.paste(bg)
        t = min(1.0, f / 30)
        from .review9 import path_point
        me = path_point(path, t)
        nxt = path_point(path, min(1.0, t + 0.04))
        heading = ang_to(me, nxt) if t < 1 else 90
        if f % 2 == 0:
            src = foes[rng.randrange(len(foes))]
            shots.append(Shot(src.pos, me, 3.0))
        on = on_from <= f < on_to
        for s in shots:
            s.step()
            if s.gone < 0 and math.hypot(s.pos[0] - me[0], s.pos[1] - me[1]) < (16 if on else 8):
                s.gone = 0
                s.v = (0, 0)
        for e in foes:
            e.draw(sc, f, me)
        if f == 34:
            placed = (me[0] + 2, me[1] + 14)
        if placed:
            sc.blit(I.sentry("auto", 1, angle=ang_to(placed, foes[2].pos), frame=f), *placed)
            if f < 38:
                sc.blit(E.ring(6 + (f - 34) * 3, "player", f - 34), *placed)
        for s in shots:
            s.draw(sc, f)
        draw_ship(sc, me, heading, f, thrust=t < 1)
        if on:
            fade = 1.0 if f < on_to - 6 else (on_to - f) / 6
            sc.blit(T.invuln_shell(14, f, fade), *me, glow=0.8)
            left = (on_to - f) / (on_to - on_from)
            sc.blit(hud.bar(28, left, "ion_hi", "console_mid", h=3), me[0], me[1] + 21, glow=0.2)
        if f < on_from:
            label(sc, "PRESS V", W // 2, 6, "hud_text")
        elif on:
            label(sc, "5 S UNTOUCHABLE. YOU CAN'T SHOOT", W // 2, 6, "hud_text")
            if f >= 34:
                label(sc, "R: SENTRY DOWN", W // 2, 15, "ion_hi")
        else:
            label(sc, "BACK IN 60 S", W // 2, 6, "hud_dim")
        share = 1.0 if f < on_from else (0.0 if on else (f - on_to) / 120)
        slot = T.cooldown_slot(share, ready=f < on_from, frame=f)
        sc.blit(slot, W - slot.width - 8, H - slot.height - 8, center=False, hud=True)
        frames.append(sc.render())
    r.anim("invuln", frames, 100, (W * k, H * k))


def supernova(r: Review) -> None:
    """Your shield takes a beating up close, pops, and the pop blasts everything near you."""
    W, H, k = 320, 180, 3
    bg = backdrop(W, H, 95)
    me = (160, 96)
    foes = ring_of("infantry", me, 10, 26, 46, 31, 0.2) + ring_of("infantry", me, 5, 95, 120, 7, 0.9)
    frames = []
    pop_at = 18
    shield = 1.0
    for f in range(56):
        sc = pix.Scene(W, H, k)
        sc.base.paste(bg)
        for e in foes:
            e.draw(sc, f, me)
        if f < pop_at:
            # Shots landing on the shield.
            for i, e in enumerate(foes[:10]):
                if (f + i) % 4 == 0:
                    p = (e.pos[0] + (me[0] - e.pos[0]) * 0.55, e.pos[1] + (me[1] - e.pos[1]) * 0.55)
                    sc.blit(S.shot_infantry(f % 2), *p)
            shield = max(0.0, 1 - f / pop_at)
            sc.blit(I.shield_bubble(3, 14, f), *me, glow=0.6)
            if f % 3 == 0:
                sc.blit(S.shield_hit(f % 4), me[0], me[1] - 13)
        else:
            age = f - pop_at
            if age < 4:
                sc.blit(E.shield_break(14, age), *me)
            if age < 14:
                rad = int(8 + age * 6)
                sc.blit(T.nova(rad, age / 14), *me, glow=1.0)
                for e in foes:
                    if e.alive and math.hypot(e.pos[0] - me[0], e.pos[1] - me[1]) < rad:
                        e.kill()
            shield = 0.0 if age < 12 else min(1.0, (age - 12) / 30)
        draw_ship(sc, me, 20, f)
        sb = hud.bar(40, shield, "ion", "console_mid", h=3)
        sc.blit(sb, 8, H - 12, center=False, glow=0, hud=True)
        label(sc, "SHIELD", 8, H - 21, "hud_dim", centre=False)
        if f < pop_at:
            label(sc, "SHIELD UNDER FIRE", W // 2, 6, "hud_dim")
        elif f < pop_at + 16:
            label(sc, "SUPERNOVA", W // 2, 6, "ion_hi")
        else:
            label(sc, "REARMS WHEN THE SHIELD IS FULL", W // 2, 6, "hud_dim")
        frames.append(sc.render())
    r.anim("supernova", frames, 90, (W * k, H * k))


def ring_pulse(r: Review) -> None:
    """A raid piles onto the ring. Once enough crowd it (or its health runs low) it fires on its own:
    small ships on the band are wiped off and big ones shoved away. Then it recharges."""
    W, H, k = 640, 360, 2
    bg = backdrop(W, H, 41)
    c = (320, 186)
    rocks = [(96, 515, 14), (64, 4242, 10), (48, 106, 6)]
    foes = ring_of("infantry", c, 15, Hl.R_OUT + 10, Hl.R_OUT + 30, 17, 0.4)
    foes += [Foe("guard", (c[0] + 150, c[1] - 40), 2), Foe("guard", (c[0] - 158, c[1] + 30), 5)]
    frames = []
    fire_at = 22
    health = 0.8
    for f in range(54):
        sc = pix.Scene(W, H, k)
        sc.base.paste(bg)
        sc.blit(Hl.ring_field(f), *c, glow=0.6)
        for i, (d, seed, ore) in enumerate(rocks):
            p = Hl.slot_point(c, i)
            sc.blit(Hl.rock_hold(d, f), *p, glow=0.5)
            sc.blit(S.asteroid(d, seed, ore), *p)
        sc.blit(Hl.collector_ring(f, health, ()), *c)
        if f < fire_at:
            for i, e in enumerate(foes):
                if e.alive and e.kind == "infantry":
                    dx, dy = c[0] - e.pos[0], c[1] - e.pos[1]
                    n = math.hypot(dx, dy)
                    if n > Hl.R_OUT + 8:
                        e.pos[0] += dx / n * 0.6
                        e.pos[1] += dy / n * 0.6
                    if (f + i) % 5 == 0:
                        p = (e.pos[0] + dx / n * 5, e.pos[1] + dy / n * 5)
                        sc.blit(S.shot_infantry(f % 2), *p)
            health = 0.8 - 0.25 * f / fire_at
        else:
            age = f - fire_at
            if age < 12:
                rad = Hl.R_OUT + 4 + age * 9
                sc.blit(T.ring_pulse(rad, age / 12), *c, glow=1.0)
                for e in foes:
                    dist = math.hypot(e.pos[0] - c[0], e.pos[1] - c[1])
                    if e.alive and dist < rad:
                        if e.kind == "infantry":
                            e.kill()
                        elif not getattr(e, "shoved", False):
                            e.shoved = True
                            e.vel = [(e.pos[0] - c[0]) / dist * 5, (e.pos[1] - c[1]) / dist * 5]
            for e in foes:
                if e.kind == "guard" and getattr(e, "shoved", False):
                    e.pos[0] += e.vel[0]
                    e.pos[1] += e.vel[1]
                    e.vel = [e.vel[0] * 0.85, e.vel[1] * 0.85]
        for e in foes:
            e.draw(sc, f, c)
        bar = I.struct_bar(64, health)
        sc.blit(bar, c[0], c[1] - Hl.PAD_R - Hl.PAD_HALF - 8, glow=0.3)
        crowd = sum(1 for e in foes if e.alive and e.kind == "infantry"
                    and math.hypot(e.pos[0] - c[0], e.pos[1] - c[1]) < Hl.R_OUT + 24)
        if f < fire_at:
            label(sc, f"{crowd} ENEMIES ON THE RING", W // 2, 8, "hud_dim")
        elif f < fire_at + 14:
            label(sc, "RING PULSE: FIRES ON ITS OWN", W // 2, 8, "ion_hi")
        else:
            label(sc, "RECHARGING", W // 2, 8, "hud_dim")
        label(sc, "TRIGGERS: 10 OR MORE ENEMIES CLOSE, OR RING HEALTH LOW", W // 2, H - 14, "hud_dim")
        frames.append(sc.render())
    r.anim("ring_pulse", frames, 90, (W * k, H * k))


def laser_sentry(r: Review) -> None:
    """The laser sentry turns to line up as many enemies as it can, charges 2 s, and fires a short beam."""
    W, H, k = 320, 180, 3
    bg = backdrop(W, H, 57)
    pos = (64, 132)
    line_ang = 62.0
    foes = []
    for i, dist in enumerate((60, 92, 128, 170, 205)):
        p = fwd(pos, line_ang, dist)
        foes.append(Foe("infantry", (p[0] + (i % 2) * 4 - 2, p[1] + ((i + 1) % 2) * 4 - 2), seed=i))
    foes += [Foe("infantry", (150, 40), 7), Foe("infantry", (60, 60), 8)]
    frames = []
    charge_n, fire_n = 20, 6
    aim = -20.0
    L = 230
    for f in range(charge_n + fire_n + 14):
        sc = pix.Scene(W, H, k)
        sc.base.paste(bg)
        if f < charge_n:
            aim += max(-6, min(6, ang_diff(line_ang, aim)))
        charge = min(1.0, f / charge_n) if f < charge_n else (0.0 if f >= charge_n + fire_n else 1.0)
        firing = charge_n <= f < charge_n + fire_n
        if f < charge_n and abs(ang_diff(line_ang, aim)) < 1:
            T.aim_line(sc, fwd(pos, aim, 12), fwd(pos, aim, L), f)
        if firing:
            for e in foes:
                if e.alive and abs(ang_diff(ang_to(pos, e.pos), aim)) < 4:
                    e.kill()
        for e in foes:
            e.draw(sc, f, pos)
        if firing:
            j = f - charge_n
            beam = I.laser_burst(L, j) if j < 2 else S.laser_player(L, f)
            cc = fwd(pos, aim, 10 + L / 2)
            sc.blit_smooth(beam, cc[0], cc[1], angle=aim, glow=1.0)
        sc.blit(I.sentry_base(1, f), *pos)
        tur = S._finish(T.laser_turret_interior(charge, firing), OUTLINE, aim)
        sc.blit(tur, *pos)
        if f < charge_n:
            label(sc, "LINING UP. CHARGING 2 S", W // 2, 6, "hud_text")
        elif firing:
            label(sc, "FIRE", W // 2, 6, "ion_hi")
        else:
            label(sc, "RECHARGING, ABOUT 22 S", W // 2, 6, "hud_dim")
        frames.append(sc.render())
    r.anim("laser_sentry", frames, 100, (W * k, H * k))


# ---------------------------------------------------------------- mocks

SHIP_OWNED = {"boost": 1, "sniper": 2, "auto": 1, "hull": 1, "shield": 0}
BASE_OWNED = {"mining": 3, "sentries": 2}


def frozen_game() -> Image.Image:
    """The fight behind the tree, frozen: the menu pauses the game."""
    sc = pix.Scene()
    sc.blit(mockups.space_backdrop(seed=31), 0, 0, center=False)
    mockups.scatter_asteroids(sc, 12, 14, [(0, 0, 640, 360)], sizes=(8, 10, 12, 16))
    base = (300, 190)
    sc.blit(S.home_base(0), *base)
    for i, e in enumerate(ring_of("infantry", (470, 120), 8, 10, 50, 3, 0.0)):
        sc.blit(S.infantry(i % 2, angle=ang_to(e.pos, base)), *e.pos)
    return sc.base


def tree_mock(page: str, selected, scroll: int = 0) -> pix.Scene:
    if page == "ship":
        branches, owned = T.ship_page(SHIP_OWNED), SHIP_OWNED
    else:
        branches = T.base_page(BASE_OWNED)
    screen = T.tree_screen(page, branches, 3150, selected, scroll, frozen=frozen_game())
    sc = pix.Scene()
    sc.blit(screen, 0, 0, center=False, glow=0.55)
    return sc


def in_game_mock() -> pix.Scene:
    """Mid-fight with a long chain going: the counter sits top centre, under the wave banner."""
    sc = pix.Scene()
    sc.blit(mockups.space_backdrop(seed=67), 0, 0, center=False)
    keep = [(150, 60, 520, 300), (0, 0, 640, 40), (440, 200, 640, 360)]
    mockups.scatter_asteroids(sc, 29, 12, keep, sizes=(8, 10, 12, 14, 18))
    me = (300, 196)
    swarm = ring_of("infantry", (420, 150), 14, 10, 60, 44, 0.0)
    for i, e in enumerate(swarm):
        if i in (2, 7, 11):
            sc.blit(S.explosion(1 + i % 3, "enemy", 25, i), *e.pos)
            sc.blit(pixfont.render("+16", "ore"), e.pos[0] + 6, e.pos[1] - 12, glow=0.3, hud=True)
        else:
            sc.blit(S.infantry(i % 2, angle=ang_to(e.pos, me)), *e.pos)
            if i % 3 == 0:
                p = (e.pos[0] + (me[0] - e.pos[0]) * 0.4, e.pos[1] + (me[1] - e.pos[1]) * 0.4)
                sc.blit(S.shot_infantry(i % 2), *p)
    aim = ang_to(me, (420, 150))
    for t in (0.15, 0.3, 0.45, 0.6, 0.75):
        p = (me[0] + (420 - me[0]) * t + (t * 37 % 5) - 2, me[1] + (150 - me[1]) * t + (t * 53 % 5) - 2)
        sc.blit_smooth(S.shot_auto(), *p, angle=aim)
    sc.blit(S.tank(0, True, angle=ang_to((200, 90), me)), 200, 90)
    sc.blit(E.health_bar(22, 0.6), 200, 71, glow=0.2)
    draw_ship(sc, me, aim, 0, thrust=True)
    _top(sc, wave="WAVE 21", state="SPOTTED", state_color="danger_pink_hi", credits="7,480")
    ch = T.chain_counter(31, 0.8)
    sc.blit(ch, (640 - ch.width) // 2, 24, center=False, hud=True)
    con = hud.campaign_console(weapons=("auto", "sniper", "missiles", "laser"), current="auto", missiles=6,
                               shield_level=2, shield=0.7, hull=0.9, armor_level=1, boost_level=1, boost=1.0,
                               drills=0, mines=3, sentries=1)
    cx = 640 - con.width - 6
    cy = 360 - con.height - 16
    sc.blit(con, cx, cy, center=False, hud=True)
    slot = T.cooldown_slot(1.0, ready=True)
    sc.blit(slot, cx - slot.width - 6, 360 - slot.height - 18, center=False, hud=True)
    return sc


def mocks(r: Review) -> None:
    hull_y = T.tree_layout(T.ship_page(SHIP_OWNED)).main[(3, 0)][1]
    shots = [("tree_ship", tree_mock("ship", (1, 2, "main"))),
             ("tree_ship_bonus", tree_mock("ship", (3, 0, "bonus"), scroll=hull_y - 30)),
             ("tree_base", tree_mock("base", (1, 2, "bonus")))]
    for name, sc in shots:
        sc.render().save(r.dest / "mock" / f"{name}.png", optimize=True)
    sc = in_game_mock()
    sc.render().save(r.dest / "mock" / "in_game.png", optimize=True)
    sc.render(crt=True).save(r.dest / "mock" / "in_game_crt.png", optimize=True)


def bonus_glow(r: Review) -> None:
    """Buying Sniper 3: a glow runs round its box, down the line, and lights its +20% bonus."""
    before = T.ship_page(SHIP_OWNED)
    after = T.ship_page({**SHIP_OWNED, "sniper": 3})
    key = (1, 2)
    lay = T.tree_layout(before)
    x0, y0 = lay.main[(1, 1)]
    cx0, cy0 = T.VIEW_X + x0 - 14, T.VIEW_Y + y0 - 12
    W, H, k = 300, 72, 4
    frozen = frozen_game()
    frames = []
    run_n = 34
    N = 8 + 2 + run_n + 14
    for f in range(N):
        if f < 8:
            content = T.tree_content("SHIP", before, 3150, (1, 2, "main"), blink=(f // 3) % 2 == 0)
            credits = 3150
            branches = before
        else:
            credits = 350
            branches = after
            if f < 10:
                img, ly = T.tree_content("SHIP", after, credits, None, pending=key)
                bx, by = ly.main[key]
                img.alpha_composite(T.node_box(after[1].nodes[2], "owned", flash=True), (bx, by))
                content = (img, ly)
            elif f < 10 + run_n:
                t = (f - 10) / (run_n - 1)
                img, ly = T.tree_content("SHIP", after, credits, None, pending=key)
                node = after[1].nodes[2]
                flash = T.glow_run(img, ly, key, t, node)
                if flash > 0:
                    bx, by = ly.bonus[key]
                    img.alpha_composite(T.bonus_box(node, True, flash=1 - flash if flash < 1 else 0.0), (bx, by))
                content = (img, ly)
            else:
                content = T.tree_content("SHIP", after, credits, (1, 2, "main"))
        screen = T.tree_screen("ship", branches, credits, (1, 2, "main"), 0, content=content, frozen=frozen)
        sc = pix.Scene(W, H, k)
        sc.blit(screen.crop((cx0, cy0, cx0 + W, cy0 + H)), 0, 0, center=False, glow=0.7)
        frames.append(sc.render())
    r.anim("bonus_glow", frames, 45, (W * k, H * k))


def tree_scroll(r: Review) -> None:
    """The tree sits in a window you scroll with the wheel. The game waits behind it."""
    branches = T.ship_page(SHIP_OWNED)
    lay = T.tree_layout(branches)
    top = max(0, lay.height - T.VIEW_H)
    frozen = frozen_game()
    content = T.tree_content("SHIP", branches, 3150, (1, 2, "main"))
    frames = []
    seq = [0] * 8 + [int(top * (1 - math.cos(math.pi * i / 19)) / 2) for i in range(20)] + [top] * 8 + \
          [int(top * (1 + math.cos(math.pi * i / 19)) / 2) for i in range(20)]
    for s in seq:
        screen = T.tree_screen("ship", branches, 3150, (1, 2, "main"), s, content=content, frozen=frozen)
        sc = pix.Scene(640, 360, 2)
        sc.blit(screen, 0, 0, center=False, glow=0.55)
        frames.append(sc.render())
    r.anim("tree_scroll", frames, 60, (1280, 720))


def anims(r: Review) -> None:
    bonus_glow(r)
    tree_scroll(r)
    rampage(r)
    rage_beam(r)
    missile_storm(r)
    laser_spin(r)
    invulnerability(r)
    supernova(r)
    ring_pulse(r)
    laser_sentry(r)


def build(dest: Path) -> dict:
    r = Review(dest)
    boards(r)
    mocks(r)
    anims(r)
    (dest / "meta.json").write_text(json.dumps(r.meta, indent=1))
    return r.meta


if __name__ == "__main__":
    out = Path(sys.argv[1])
    build(out)
    from . import review_page14
    print(review_page14.build(out))
