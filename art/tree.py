"""The upgrade tree (sprint 14): node icons, the station's tree pages, the chain counter and the six
signature power moves (laser spin, rampage, invulnerability, supernova, ring pulse, laser sentry).

Everything is drawn at the game's 640x360 resolution, in the player's cyan, with gold only for
credits. The prices and numbers here are only for the mockups; the game reads them from its data files.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageDraw

from . import hud, items as I, pix, pixfont, sprites as S
from .palette import rgba

OUTLINE = I.OUTLINE

# ---------------------------------------------------------------- node icons (13x13)

ICONS = {
    "hull": [
        "......L......",
        ".....LlL.....",
        ".....lml.....",
        "....LlmlL....",
        "....lm.ml....",
        "...Llm.mlL...",
        "...lm.w.ml...",
        "..Llm.w.mlL..",
        "..lm.www.ml..",
        ".Llm..w..mlL.",
        ".lmmm.w.mmml.",
        "Llddmmmmmddl.",
        "dd..d...d..dd",
    ],
    "rampage": [
        "w.....h.....w",
        ".h....i....h.",
        "..i.......i..",
        ".............",
        ".....jij.....",
        "h.i.jihij.i.h",
        "....iwwwi....",
        ".....jij.....",
        ".............",
        "..i.......i..",
        ".h....i....h.",
        "w.....h.....w",
        ".............",
    ],
    "invuln": [
        "..OOOOOOOOO..",
        ".OwwwwwwwwwO.",
        ".Ow.......wO.",
        ".Ow..w.w..wO.",
        ".Ow...w...wO.",
        ".Ow..w.w..wO.",
        ".Ow.......wO.",
        "..Ow.....wO..",
        "..Ow.....wO..",
        "...Ow...wO...",
        "....Ow.wO....",
        ".....OwO.....",
        "......O......",
    ],
    "supernova": [
        "......w......",
        "..h...h...h..",
        "...h..i..h...",
        "....j.i.j....",
        ".....hwh.....",
        "whiijwwwjiihw",
        ".....hwh.....",
        "....j.i.j....",
        "...h..i..h...",
        "..h...h...h..",
        "......w......",
        ".............",
        ".............",
    ],
    "pulse": [
        "....jjjjj....",
        "..jj.....jj..",
        ".j..iiiii..j.",
        ".j.i.....i.j.",
        "j.i..hhh..i.j",
        "j.i.h.w.h.i.j",
        "j.i.hwwwh.i.j",
        "j.i.h.w.h.i.j",
        "j.i..hhh..i.j",
        ".j.i.....i.j.",
        ".j..iiiii..j.",
        "..jj.....jj..",
        "....jjjjj....",
    ],
    "chain": [
        ".............",
        "..hhh........",
        ".h...h.......",
        ".h..iiii.....",
        ".h.i.h..i....",
        "..hih...i....",
        "...i...hih...",
        "...i..h.i.h..",
        "....iiii..h..",
        ".......h..h..",
        "........hhh..",
        ".............",
        ".............",
    ],
    "infinite": [
        "..hh...hh..",
        ".h..h.h..h.",
        ".h...w...h.",
        ".h..h.h..h.",
        "..hh...hh..",
    ],
}
_LEGEND = {"w": "ion_white", "h": "ion_hi", "i": "ion", "j": "ion_dark",
           "L": "hull_hi", "l": "hull_light", "m": "hull_mid", "d": "hull_dark", "O": "ore_hi"}


def _grey(img: Image.Image) -> Image.Image:
    a = np.array(img)
    lum = a[:, :, :3].mean(axis=2, keepdims=True) * 0.55
    a[:, :, :3] = lum.astype(np.uint8)
    return Image.fromarray(a)


def icon(kind: str, greyed: bool = False) -> Image.Image:
    """A node icon. Kinds: everything hud.item_icon knows, plus hull, rampage, invuln, supernova, pulse,
    chain, missiles_inf (missiles with an infinity sign) and sentry_laser."""
    if kind == "missiles_inf":
        img = pix.pad(hud.item_icon("missiles"), (15, 15))
        inf = pix.from_grid(ICONS["infinite"], _LEGEND)
        img.alpha_composite(inf, (4, 10))
    elif kind == "storm":
        img = pix.recolor(pix.pad(hud.item_icon("missiles"), (15, 15)), ION_TO_RAGE)
    elif kind == "sentry_laser":
        img = S.tight(laser_sentry(0.0, charge=0.6))
    elif kind in ICONS:
        img = pix.from_grid(ICONS[kind], _LEGEND)
        if kind == "rampage":
            img = pix.recolor(img, ION_TO_RAGE)
    else:
        return hud.item_icon(kind, greyed)
    return _grey(img) if greyed else img


# ---------------------------------------------------------------- the laser sentry

def laser_turret_interior(charge: float = 0.0, firing: bool = False) -> Image.Image:
    """A thick emitter on a round body, on the same 11x21 canvas as the other turrets. The tip fills
    with light as it charges."""
    w, h = I.TURRET_CANVAS
    cx, cy = w // 2, h // 2
    yy, xx = np.mgrid[0:h, 0:w]
    out = np.zeros((h, w, 4), dtype=np.uint8)

    def put(mask, tones):
        sh = pix.bevel(mask, *tones)
        out[mask] = sh[mask]

    body = np.hypot(xx - cx, yy - cy) <= 3.4
    put(body, ("hull_hi", "hull_light", "hull_mid"))
    barrel = (np.abs(xx - cx) <= 1) & (yy >= cy - 9) & (yy <= cy - 2)
    put(barrel, ("hull_light", "hull_mid", "hull_dark"))
    # Cooling fins on either side of the emitter.
    for fy in (cy - 6, cy - 4):
        out[fy, cx - 2] = rgba("hull_mid")
        out[fy, cx + 2] = rgba("hull_mid")
    # The lens: dark when empty, filling to white.
    tones = ["ion_dark", "ion", "ion_hi", "ion_white"]
    lens = tones[min(3, int(charge * 4))] if not firing else "ion_white"
    out[cy - 9:cy - 7, cx] = rgba(lens)
    out[cy - 8, cx - 1:cx + 2] = rgba(lens if charge > 0.5 or firing else "ion_dark")
    out[cy, cx] = rgba("canopy_hi" if firing else "canopy")
    return Image.fromarray(out)


def laser_sentry(angle: float = 0.0, charge: float = 0.0, firing: bool = False, frame: int = 0) -> Image.Image:
    base = I.sentry_base(1, frame)
    tur = S._finish(laser_turret_interior(charge, firing), OUTLINE, angle)
    size = max(base.width, tur.width) + 2, max(base.height, tur.height) + 2
    out = pix.pad(base, size)
    out.alpha_composite(pix.pad(tur, size))
    return out


# ---------------------------------------------------------------- the tree pages

PRICES = (400, 1200, 2800, 4000)
ION_TO_RAGE = {"ion_white": "rage_white", "ion_hi": "rage_hi", "ion": "rage", "ion_dark": "rage_dark"}


@dataclass
class Node:
    kind: str                 # icon kind
    name: str                 # short name in the box (7 letters or so)
    bonus: str                # the bonus node's label, "" for none
    price: int
    title: str = ""           # for the detail panel
    text: str = ""            # for the detail panel
    signature: bool = False
    unit: bool = False        # a thing you buy again and again (drills, sentries)
    count: str | None = None  # units: how many you carry or own
    bonus_text: str = ""      # the bonus node's detail text
    soon: bool = False        # comes in a later sprint: shows SOON instead of its price
    blocked: str = ""         # why it can't be bought now (FULL, OWNED...), for the buy button


@dataclass
class Branch:
    name: str
    group: str
    nodes: list[Node]
    owned: int = 0            # nodes bought, in order; units ignore this
    units: bool = False
    locked_from: int = 99     # units: the first one you haven't unlocked yet
    states: list | None = None    # the game's own state for each node, when it knows better

    @property
    def has_bonus(self) -> bool:
        return any(n.bonus for n in self.nodes)


def ship_page(owned: dict[str, int]) -> list[Branch]:
    L1, L2, L3, SIG = PRICES
    return [
        Branch("BOOST", "", [
            Node("boost", "BOOST 1", "", L1, "BOOST 1", "HOLD SHIFT FOR 20% MORE THRUST AND TOP SPEED."),
            Node("boost", "BOOST 2", "", L2, "BOOST 2", "HOLD SHIFT FOR 40% MORE THRUST AND TOP SPEED."),
            Node("boost", "BOOST 3", "", L3, "BOOST 3", "HOLD SHIFT FOR 80% MORE THRUST AND TOP SPEED."),
        ], owned.get("boost", 0)),
        Branch("SNIPER", "WEAPONS", [
            Node("sniper", "SNIPER 1", "+5% DMG", L1, "SNIPER 1", "BUYS THE SNIPER: A SLOW, HARD SHOT THAT PIERCES.",
                 bonus_text="ALL YOUR SHIP'S GUNS DO 5% MORE DAMAGE. SENTRIES DON'T."),
            Node("sniper", "SNIPER 2", "+10% DMG", L2, "SNIPER 2", "MORE DAMAGE, AND IT PIERCES ONE MORE SHIP.",
                 bonus_text="ALL YOUR SHIP'S GUNS DO ANOTHER 10% MORE DAMAGE."),
            Node("sniper", "SNIPER 3", "+20% DMG", L3, "SNIPER 3", "MORE DAMAGE, AND IT PIERCES ONE MORE SHIP.",
                 bonus_text="ALL YOUR SHIP'S GUNS DO ANOTHER 20% MORE DAMAGE."),
            Node("missiles_inf", "MISSILES", "", SIG // 2, "UNLIMITED MISSILES", "SALVOS OF 6 THAT RELOAD ON THEIR OWN. NOTHING TO BUY.", signature=True),
            Node("laser", "LASER", "", SIG // 2, "LASER", "CHARGE 1.2 S, THEN A 4 S BEAM THAT ERASES SMALL SHIPS. SPIN WITH IT.", signature=True),
        ], owned.get("sniper", 0)),
        Branch("AUTO CANNON", "WEAPONS", [
            Node("auto", "CANNON 1", "+5% CR", L1, "AUTO CANNON 1", "THE AUTO CANNON FIRES 14 SHOTS A SECOND, FROM 11.",
                 bonus_text="EVERY KILL PAYS 5% MORE CREDITS."),
            Node("auto", "CANNON 2", "+10% CR", L2, "AUTO CANNON 2", "18 SHOTS A SECOND.",
                 bonus_text="EVERY KILL PAYS ANOTHER 10% MORE."),
            Node("auto", "CANNON 3", "+20% CR", L3, "AUTO CANNON 3", "24 SHOTS A SECOND.",
                 bonus_text="EVERY KILL PAYS ANOTHER 20% MORE."),
            Node("storm", "STORM", "", SIG, "MISSILE STORM", "EVERY RAMPAGE ALSO POURS OUT HOMING MISSILES NONSTOP FOR ITS 10 S.", signature=True),
        ], owned.get("auto", 0)),
        Branch("HULL", "HEALTH", [
            Node("hull", "HULL 1", "BLK 40%", L1, "HULL 1", "YOUR HULL HOLDS 130, FROM 100.",
                 bonus_text="HITS ON YOUR HULL DO 40% LESS DAMAGE, UP FROM 16%."),
            Node("hull", "HULL 2", "BLK 60%", L2, "HULL 2", "YOUR HULL HOLDS 170.",
                 bonus_text="HITS ON YOUR HULL DO 60% LESS DAMAGE."),
            Node("hull", "HULL 3", "BLK 80%", L3, "HULL 3", "YOUR HULL HOLDS 220.",
                 bonus_text="HITS ON YOUR HULL DO 80% LESS DAMAGE."),
            Node("invuln", "INVULN", "", SIG, "INVULNERABILITY", "PRESS V: 5 S UNTOUCHABLE. YOU CAN BUILD BUT NOT SHOOT. 60 S COOLDOWN.", signature=True),
        ], owned.get("hull", 0)),
        Branch("SHIELD", "HEALTH", [
            Node("shield", "SHIELD 1", "RCH -5%", L1, "SHIELD 1", "A SHIELD OF 40 OVER YOUR HULL.",
                 bonus_text="THE SHIELD STARTS REFILLING 5% SOONER AFTER A HIT."),
            Node("shield", "SHIELD 2", "RCH -10%", L2, "SHIELD 2", "THE SHIELD HOLDS 100.",
                 bonus_text="IT STARTS REFILLING ANOTHER 10% SOONER."),
            Node("shield", "SHIELD 3", "RCH -20%", L3, "SHIELD 3", "THE SHIELD HOLDS 180.",
                 bonus_text="IT STARTS REFILLING ANOTHER 20% SOONER."),
            Node("supernova", "NOVA", "", SIG, "SUPERNOVA", "WHEN YOUR SHIELD POPS IT BLASTS EVERYTHING CLOSE. REARMS WHEN FULL.", signature=True),
        ], owned.get("shield", 0)),
    ]


def base_page(owned: dict[str, int], drills: int = 6) -> list[Branch]:
    L1, L2, L3, SIG = PRICES
    sentries = owned.get("sentries", 0)
    return [
        Branch("SUPPLY", "", [
            Node("drill", "DRILL", "", 150 + 50 * drills, "DRILL", "SET IT ON AN ORE ROCK WITH F. EACH ONE COSTS 50 MORE THAN THE LAST.", unit=True, count=f"{drills} OWNED"),
            Node("mine", "MINE", "", 40, "EXPLOSIVE MINE", "HOLD G TO LAY THEM. CARRY UP TO 5.", unit=True, count="3/5"),
            Node("repair", "PATCH", "", 100, "HULL PATCH", "RESTORES HALF YOUR HULL ON THE SPOT.", unit=True),
        ], units=True),
        Branch("MINING", "MINING", [
            Node("lasso", "LASSO 1", "+5% ORE", L1, "LASSO 1", "TOW EVERY ROCK BUT THE BIGGEST WITH Q.",
                 bonus_text="YOUR DRILLS DIG 5% FASTER."),
            Node("lasso", "LASSO 2", "+10% ORE", L2, "LASSO 2", "TOW ANY ROCK, EVEN THE BIGGEST.",
                 bonus_text="YOUR DRILLS DIG ANOTHER 10% FASTER."),
            Node("ring", "RING", "+20% ORE", L3, "COLLECTOR RING", "PLACE IT WITH T. HOLDS 4 ROCKS, SELLS THEIR ORE AND MENDS ITSELF.",
                 bonus_text="YOUR DRILLS DIG ANOTHER 20% FASTER."),
            Node("pulse", "PULSE", "", SIG, "RING PULSE", "WHEN THE RING IS SWARMED OR LOW, IT BLASTS SMALL SHIPS OFF ITSELF.", signature=True),
        ], owned.get("mining", 0)),
        Branch("SENTRY", "DEFENSE", [
            Node("sentry_auto", "AUTO", "ALL LV 1", L1, "AUTO CANNON SENTRIES", "UNLOCKS AUTO CANNON SENTRIES.",
                 bonus_text="EVERY SENTRY YOU OWN GOES TO LEVEL 1: FASTER AND STRONGER."),
            Node("sentry_sniper", "SNIPER", "ALL LV 2", L2, "SNIPER SENTRIES", "UNLOCKS SNIPER SENTRIES.",
                 bonus_text="EVERY SENTRY YOU OWN GOES TO LEVEL 2."),
            Node("sentry_missile", "MISSILE", "ALL LV 3", L3, "MISSILE SENTRIES", "UNLOCKS MISSILE SENTRIES.",
                 bonus_text="EVERY SENTRY YOU OWN GOES TO LEVEL 3."),
            Node("sentry_laser", "LASER", "", SIG, "LASER SENTRY", "A 2 S CHARGE, THEN A BEAM LINED UP THROUGH AS MANY ENEMIES AS IT CAN.", signature=True),
        ], sentries),
        Branch("BUILD", "DEFENSE", [
            Node("sentry_auto", "AUTO", "", 400, "AUTO CANNON SENTRY", "PLACE IT WITH R. PRESS R INSIDE THE RING TO MOUNT IT.", unit=True, count="1 HELD"),
            Node("sentry_sniper", "SNIPER", "", 700, "SNIPER SENTRY", "PLACE IT WITH R. PRESS R INSIDE THE RING TO MOUNT IT.", unit=True),
            Node("sentry_missile", "MISSILE", "", 1100, "MISSILE SENTRY", "PLACE IT WITH R.", unit=True),
            Node("sentry_laser", "LASER", "", 1600, "LASER SENTRY", "PLACE IT WITH R.", unit=True),
        ], units=True, locked_from=sentries),
    ]


def _text(img: Image.Image, text: str, x: int, y: int, color: str = "hud_text") -> int:
    t = pixfont.render(text, color)
    img.alpha_composite(t, (x, y))
    return t.width


def node_state(branch: Branch, i: int, credits: int) -> str:
    """owned, next (you can buy it now), short (next but you can't afford it) or locked."""
    if branch.states is not None:
        return branch.states[i]
    node = branch.nodes[i]
    if branch.units:
        if i >= branch.locked_from:
            return "locked"
        return "next" if node.price <= credits else "short"
    if i < branch.owned:
        return "owned"
    if i == branch.owned:
        return "next" if node.price <= credits else "short"
    return "locked"


# The full-screen tree. The game pauses behind it. Everything sits on one grid:
SCREEN_W, SCREEN_H = 640, 360
VIEW_X, VIEW_Y, VIEW_W, VIEW_H = 16, 42, 608, 206   # the scrolling window
DETAIL_Y, DETAIL_H = 254, 74
NODE_W, NODE_H = 84, 26                              # main upgrade
BONUS_W, BONUS_H = 64, 15                            # its bonus, hung underneath
LINK = 10                                            # main -> bonus line
SLOT = 98                                            # node pitch
NODES_X = 110                                        # first node, in window coordinates
TRUNK_X = 12
CHIP_X, CHIP_W = 24, 72                              # branch label
ROW_GAP = 14
GROUP_H = 14


def _frame(d: ImageDraw.ImageDraw, box, color: str) -> None:
    d.rectangle(box, outline=rgba(color))


def node_box(node: Node, state: str, selected: bool = False, blink: bool = True,
             edge_override: str | None = None, flash: bool = False) -> Image.Image:
    """A main upgrade: icon, name and price (or OWNED). Signature unlocks get a double frame."""
    fill = {"owned": "console_mid", "next": "console_dark", "short": "console_dark", "locked": "console_black"}[state]
    img = hud.panel(NODE_W, NODE_H, fill, 250)
    d = ImageDraw.Draw(img)
    edge = {"owned": "ion", "next": "ion_hi" if blink else "ion", "short": "ion_dark", "locked": "console_mid"}[state]
    if edge_override:
        edge = edge_override
    _frame(d, [0, 0, NODE_W - 1, NODE_H - 1], edge)
    if node.signature:
        inner = {"owned": "ion", "next": "ion_dark", "short": "ion_dark", "locked": "console_mid"}[state]
        _frame(d, [2, 2, NODE_W - 3, NODE_H - 3], inner)
        corner = "ion_white" if state in ("owned", "next") else ("ion" if state == "short" else "console_edge")
        for cx, cy in ((0, 0), (NODE_W - 1, 0), (0, NODE_H - 1), (NODE_W - 1, NODE_H - 1)):
            d.point((cx, cy), fill=rgba(corner))
    if flash:
        d.rectangle([1, 1, NODE_W - 2, NODE_H - 2], fill=rgba("ion"))
    ic = S.tight(icon(node.kind, greyed=state == "locked"))
    if ic.height > 15:
        ic = ic.resize((max(1, ic.width * 15 // ic.height), 15), Image.NEAREST)
    img.alpha_composite(ic, (5 + (15 - ic.width) // 2, (NODE_H - ic.height) // 2))
    name_col = "hud_dim" if state == "locked" else "hud_text"
    _text(img, node.name, 25, 6, name_col)
    if node.unit:
        sub, col = (node.count or f"{node.price:,}"), ("hud_dim" if node.count else ("ore" if state == "next" else "console_edge"))
        if node.count:
            p = pixfont.render("SOON" if node.soon else f"{node.price:,}", "ore" if state == "next" else "console_edge")
            img.alpha_composite(p, (NODE_W - 5 - p.width, 6))
        elif node.soon:
            sub, col = "SOON", "console_edge"
        _text(img, sub, 25, 15, col)
    elif state == "owned":
        _text(img, "OWNED", 25, 15, "ion")
    elif node.soon:
        _text(img, "SOON", 25, 15, "console_edge")
    else:
        _text(img, f"{node.price:,}", 25, 15, {"next": "ore", "short": "console_edge", "locked": "console_mid"}[state])
    if selected:
        d.rectangle([0, 0, NODE_W - 1, NODE_H - 1], outline=rgba("ion_white"))
    return img


def bonus_box(node: Node, lit: bool, selected: bool = False, edge_override: str | None = None,
              flash: float = 0.0) -> Image.Image:
    """The bonus that comes with a main upgrade: dark until you buy it, then lit."""
    img = hud.panel(BONUS_W, BONUS_H, "console_mid" if lit else "console_black", 250)
    d = ImageDraw.Draw(img)
    edge = edge_override or ("ion" if lit else "console_mid")
    _frame(d, [0, 0, BONUS_W - 1, BONUS_H - 1], edge)
    col = "ion_hi" if lit else "console_edge"
    if flash > 0:
        d.rectangle([1, 1, BONUS_W - 2, BONUS_H - 2], fill=rgba("ion" if flash < 0.6 else "ion_hi"))
        col = "ion_white"
    w = pixfont.text_width(node.bonus)
    _text(img, node.bonus, (BONUS_W - w) // 2, 4, col)
    if selected:
        d.rectangle([0, 0, BONUS_W - 1, BONUS_H - 1], outline=rgba("ion_white"))
    return img


def branch_chip(br: Branch, h: int) -> Image.Image:
    img = hud.panel(CHIP_W, h, "console_dark", 250)
    d = ImageDraw.Draw(img)
    _frame(d, [0, 0, CHIP_W - 1, h - 1], "console_edge")
    _text(img, br.name, 5, 5, "hud_text")
    if br.units:
        _text(img, "BUY ANY", 5, 15, "hud_dim")
    else:
        top = len(br.nodes)
        pips = hud.level_pips(min(br.owned, top), top, size=3, gap=2)
        img.alpha_composite(pips, (5, 16))
    return img


@dataclass
class Layout:
    height: int
    main: dict            # (row, i) -> (x, y) of the main box
    bonus: dict           # (row, i) -> (x, y) of the bonus box
    rows: list            # (row, y, height)


def tree_layout(branches: list[Branch]) -> Layout:
    y = 8 + 22 + 8   # hub chip on top
    main, bonus, rows = {}, {}, []
    last = None
    for r, br in enumerate(branches):
        if br.group and br.group != last:
            y += GROUP_H
        last = br.group
        h = NODE_H + (LINK + BONUS_H if br.has_bonus else 0)
        for i, node in enumerate(br.nodes):
            x = NODES_X + i * SLOT
            main[(r, i)] = (x, y)
            if node.bonus:
                bonus[(r, i)] = (x + (NODE_W - BONUS_W) // 2, y + NODE_H + LINK)
        rows.append((r, y, h))
        y += h + ROW_GAP
    return Layout(y, main, bonus, rows)


def tree_content(page_name: str, branches: list[Branch], credits: int, selected=None, blink: bool = True,
                 pending: tuple[int, int] | None = None) -> tuple[Image.Image, Layout]:
    """The whole tree for one page, as tall as it needs to be (the window scrolls over it).
    `selected` is (row, i, "main" | "bonus"). `pending` is a main upgrade that was just bought: its
    edge, its line down and its bonus stay dark, for the glow animation to light."""
    lay = tree_layout(branches)
    img = Image.new("RGBA", (VIEW_W, lay.height), pix.CLEAR)
    d = ImageDraw.Draw(img)
    # Hub and trunk.
    hub = hud.panel(max(CHIP_W + 12, pixfont.text_width(page_name) + 12), 22, "console_mid", 250)
    hd = ImageDraw.Draw(hub)
    _frame(hd, [0, 0, hub.width - 1, 21], "ion")
    _text(hub, page_name, 6, 4, "hud_text")
    _text(hub, "HUB", 6, 12, "ion")
    img.alpha_composite(hub, (4, 8))
    last_mid = lay.rows[-1][1] + NODE_H // 2
    d.line([(TRUNK_X, 30), (TRUNK_X, last_mid)], fill=rgba("ion_dark"))
    last = None
    for r, y, h in lay.rows:
        br = branches[r]
        if br.group and br.group != last:
            gy = y - GROUP_H + 3
            gw = _text(img, br.group, CHIP_X, gy, "console_edge")
            d.line([(CHIP_X + gw + 6, gy + 3), (VIEW_W - 16, gy + 3)], fill=rgba("console_mid"))
        last = br.group
        mid = y + NODE_H // 2
        d.line([(TRUNK_X, mid), (CHIP_X - 1, mid)], fill=rgba("ion_dark"))
        img.alpha_composite(branch_chip(br, NODE_H), (CHIP_X, y))
        for i, node in enumerate(br.nodes):
            x, ny = lay.main[(r, i)]
            st = node_state(br, i, credits)
            is_pending = pending == (r, i)
            # Line in from the left.
            x0 = CHIP_X + CHIP_W if i == 0 else x - (SLOT - NODE_W)
            if br.units:
                col = "console_mid"
            else:
                col = "ion" if st == "owned" else ("ion_dark" if st in ("next", "short") else "console_mid")
            d.line([(x0, mid), (x - 1, mid)], fill=rgba(col))
            sel_main = selected == (r, i, "main")
            img.alpha_composite(node_box(node, st, sel_main, blink, "console_edge" if is_pending else None), (x, ny))
            if node.bonus:
                bx, by = lay.bonus[(r, i)]
                lit = st == "owned" and not is_pending
                cx = x + NODE_W // 2
                d.line([(cx, ny + NODE_H), (cx, by - 1)], fill=rgba("ion" if lit else "console_mid"))
                img.alpha_composite(bonus_box(node, lit, selected == (r, i, "bonus")), (bx, by))
    return img, lay


def comet(d: ImageDraw.ImageDraw, path: list[tuple[int, int]], head: float, tail: int = 14,
          inner: list[tuple[int, int]] | None = None) -> None:
    """A bright spark running along `path` (a list of pixels), with a fading tail. Pixels it has
    passed stay lit in plain cyan. `inner` is a second path drawn alongside, for a 2 px trail."""
    n = len(path)
    h = int(min(head, n - 1))
    tones = ("ion_white", "ion_white", "ion_white", "ion_hi", "ion_hi", "ion_hi", "ion")
    for pth in (path, inner) if inner else (path,):
        m = min(len(pth), n)
        for j in range(0, min(h, m - 1) + 1):
            d.point(pth[j], fill=rgba("ion"))
        for k in range(min(tail, h + 1)):
            if h - k < m:
                tone = tones[min(k * len(tones) // tail, len(tones) - 1)]
                d.point(pth[h - k], fill=rgba(tone))
    if head < n:
        hx, hy = path[h]
        d.rectangle([hx - 1, hy - 1, hx + 1, hy + 1], fill=rgba("ion_hi"))
        d.point((hx, hy), fill=rgba("ion_white"))


def box_halves(x: int, y: int, w: int, h: int) -> tuple[list, list]:
    """The two ways round a box's edge from the middle of its top to the middle of its bottom."""
    cx = x + w // 2
    right = [(xx, y) for xx in range(cx, x + w)] + [(x + w - 1, yy) for yy in range(y + 1, y + h)] + \
            [(xx, y + h - 1) for xx in range(x + w - 2, cx - 1, -1)]
    left = [(xx, y) for xx in range(cx, x - 1, -1)] + [(x, yy) for yy in range(y + 1, y + h)] + \
           [(xx, y + h - 1) for xx in range(x + 1, cx + 1)]
    return left, right


def glow_run(img: Image.Image, lay: Layout, key: tuple[int, int], t: float, node: Node) -> float:
    """Draws the purchase glow on the tree content at time t (0..1): two sparks run round the bought
    box's edge from its top, meet at the bottom, run down the line together and light the bonus,
    which flashes. Returns the bonus flash amount (0..1) for the caller to redraw the bonus box."""
    d = ImageDraw.Draw(img)
    x, y = lay.main[key]
    left, right = box_halves(x, y, NODE_W, NODE_H)
    ileft, iright = box_halves(x + 1, y + 1, NODE_W - 2, NODE_H - 2)
    edge_len = len(left)
    bx, by = lay.bonus[key]
    cx = x + NODE_W // 2
    down = [(cx, yy) for yy in range(y + NODE_H, by)]
    bleft, bright = box_halves(bx, by, BONUS_W, BONUS_H)
    ibleft, ibright = box_halves(bx + 1, by + 1, BONUS_W - 2, BONUS_H - 2)
    # Timeline: 0-0.5 round the box, 0.5-0.62 down the line, 0.62-0.85 round the bonus, then flash.
    p = min(1.0, t / 0.5) * edge_len
    comet(d, left, p, inner=ileft)
    comet(d, right, p, inner=iright)
    if t > 0.5:
        q = min(1.0, (t - 0.5) / 0.12) * len(down)
        comet(d, down, q, tail=6)
    if t > 0.62:
        q = min(1.0, (t - 0.62) / 0.23)
        comet(d, bleft, q * len(bleft), tail=10, inner=ibleft)
        comet(d, bright, q * len(bright), tail=10, inner=ibright)
    return max(0.0, min(1.0, (t - 0.85) / 0.15)) if t > 0.85 else 0.0


def scrollbar(view_h: int, content_h: int, scroll: int) -> Image.Image:
    img = Image.new("RGBA", (5, view_h), pix.CLEAR)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 4, view_h - 1], fill=rgba("console_black"), outline=rgba("console_mid"))
    if content_h <= view_h:
        return img
    th = max(14, view_h * view_h // content_h)
    ty = int((view_h - th) * scroll / max(1, content_h - view_h))
    d.rectangle([1, ty + 1, 3, ty + th - 2], fill=rgba("ion_dark"), outline=rgba("ion"))
    return img


def detail_panel(node: Node, state: str, credits: int, which: str = "main", parent: str = "") -> Image.Image:
    """Bottom of the screen: what the picked node does. For a main upgrade it also names its bonus,
    and for a bonus it names the upgrade it comes with, so the two always read as one."""
    w, h = VIEW_W, DETAIL_H
    img = hud.panel(w, h, "console_black", 245)
    d = ImageDraw.Draw(img)
    _frame(d, [0, 0, w - 1, h - 1], "console_mid")
    from .station import wrap
    # Big icon.
    tile = hud.panel(40, 40, "console_dark", 255)
    td = ImageDraw.Draw(tile)
    _frame(td, [0, 0, 39, 39], "ion" if state == "owned" else "console_edge")
    ic = S.tight(icon(node.kind, greyed=state == "locked"))
    if ic.height > 15:
        ic = ic.resize((max(1, ic.width * 15 // ic.height), 15), Image.NEAREST)
    ic = pix.scale(ic, 2)
    tile.alpha_composite(ic, ((40 - ic.width) // 2, (40 - ic.height) // 2))
    img.alpha_composite(tile, (8, 8))
    tx = 58
    if which == "bonus":
        _text(img, f"{node.title} BONUS", tx, 8, "hud_text")
        lines = wrap(node.bonus_text, 360)
        for i, line in enumerate(lines[:2]):
            _text(img, line, tx, 20 + i * 9, "hud_dim")
        tag = f"COMES WITH {node.title}" if state != "owned" else f"ACTIVE. CAME WITH {node.title}"
        _text(img, tag, tx, 46, "ion" if state == "owned" else "console_edge")
    else:
        _text(img, node.title or node.name, tx, 8, "hud_text")
        lines = wrap(node.text, 360)
        for i, line in enumerate(lines[:2]):
            _text(img, line, tx, 20 + i * 9, "hud_dim")
        if node.bonus:
            bw = _text(img, "PLUS", tx, 46, "console_edge")
            chip = bonus_box(node, state == "owned")
            img.alpha_composite(chip, (tx + bw + 5, 42))
            _text(img, node.bonus_text.split(".")[0], tx + bw + 5 + BONUS_W + 6, 46, "hud_dim")
        elif node.signature:
            _text(img, "SIGNATURE UNLOCK", tx, 46, "ion" if state != "locked" else "console_edge")
    # Buy button.
    bw, bh = 120, 22
    if which == "bonus":
        btn = None
    elif node.blocked or (node.soon and state != "owned"):
        btn = hud.panel(bw, bh, "console_dark")
        why = pixfont.render(node.blocked or "COMING LATER", "console_edge")
        btn.alpha_composite(why, (bw - why.width - 6, 8))
    else:
        ok = state == "next"
        btn = hud.panel(bw, bh, "console_mid" if ok else "console_dark")
        bd = ImageDraw.Draw(btn)
        if ok:
            _frame(bd, [0, 0, bw - 1, bh - 1], "ion")
            btn.alpha_composite(pixfont.render("BUY", "hud_text"), (7, 8))
            k = pixfont.render("ENTER", "hud_dim")
            p = pixfont.render(f"{node.price:,}", "ore")
            btn.alpha_composite(k, (bw - k.width - 6, 8))
            btn.alpha_composite(p, (bw - k.width - 12 - p.width, 8))
        elif state == "owned":
            btn.alpha_composite(pixfont.render("OWNED", "ion"), (7, 8))
        elif state == "short":
            need = pixfont.render(f"NEED {node.price - credits:,} MORE", "console_edge")
            btn.alpha_composite(need, (bw - need.width - 6, 8))
        else:
            btn.alpha_composite(pixfont.render("BUY THE ONE BEFORE", "console_edge"), (6, 8))
    if btn is not None:
        img.alpha_composite(btn, (w - bw - 10, (h - bh) // 2))
    return img


TREE_PAGES = (("ship", "SHIP"), ("base", "MINING/DEFENSE"))


def tab_boxes() -> list[tuple[int, int, int, int]]:
    """Where the page tabs sit on the screen: (x, y, w, h) from the top left."""
    out, x = [], 80
    for i, (_, lbl) in enumerate(TREE_PAGES):
        tw = pixfont.text_width(f"{i + 1} {lbl}") + 16
        out.append((x, 10, tw, 17))
        x += tw + 4
    return out


BUY_BOX = (VIEW_X + VIEW_W - 120 - 10, DETAIL_Y + (DETAIL_H - 22) // 2, 120, 22)
TREE_HINTS = [("1-2", "PAGE"), ("WHEEL", "SCROLL"), ("ARROWS", "PICK"), ("ENTER", "BUY"), ("E", "RESUME")]


def hints_bar(hints=TREE_HINTS) -> Image.Image:
    parts = []
    for k, v in hints:
        parts.append((pixfont.render(k, "hud_text"), pixfont.render(v, "hud_dim")))
    w = sum(a.width + b.width + 14 for a, b in parts)
    img = Image.new("RGBA", (w, 7), pix.CLEAR)
    x = 0
    for a, b in parts:
        img.alpha_composite(a, (x, 0))
        img.alpha_composite(b, (x + a.width + 4, 0))
        x += a.width + b.width + 14
    return img


def tree_screen(page: str, branches: list[Branch], credits: int, selected, scroll: int = 0, blink: bool = True,
                content: tuple[Image.Image, Layout] | None = None, frozen: Image.Image | None = None,
                see_through: bool = False, page_name: str | None = None, hints=None) -> Image.Image:
    """The whole 640x360 screen. The game is paused and dimmed behind it. `content` lets an animation
    pass in a tree it has drawn on. With `see_through` the screen's background is left part clear,
    for the game to draw it over the paused fight."""
    img = Image.new("RGBA", (SCREEN_W, SCREEN_H), rgba("console_black")[:3] + ((180,) if see_through else (255,)))
    if frozen is not None:
        dim = frozen.convert("RGBA").copy()
        a = np.array(dim).astype(np.float32)
        a[:, :, :3] *= 0.28
        img = Image.fromarray(a.astype(np.uint8))
    frame = hud.panel(SCREEN_W - 12, SCREEN_H - 12, "console_dark", 212)
    img.alpha_composite(frame, (6, 6))
    d = ImageDraw.Draw(img)
    _frame(d, [6, 6, SCREEN_W - 7, SCREEN_H - 7], "console_edge")
    # Top bar: title, page tabs, paused tag, credits.
    _text(img, "UPGRADES", 16, 14, "hud_text")
    x = 80
    page_name = page_name or dict(TREE_PAGES)[page]
    for i, (key, lbl) in enumerate(TREE_PAGES):
        on = key == page
        label = f"{i + 1} {lbl}"
        tw = pixfont.text_width(label) + 16
        tab = hud.panel(tw, 17, "console_mid" if on else "console_black")
        td = ImageDraw.Draw(tab)
        if on:
            td.line([(1, 0), (tw - 2, 0)], fill=rgba("ion_hi"))
            td.line([(1, 1), (tw - 2, 1)], fill=rgba("ion"))
        _text(tab, label, 8, 6, "hud_text" if on else "hud_dim")
        img.alpha_composite(tab, (x, 10))
        x += tw + 4
    cr = pixfont.render(f"{credits:,}", "ore")
    img.alpha_composite(cr, (SCREEN_W - 16 - cr.width, 14))
    _text(img, "CR", SCREEN_W - 16 - cr.width - 16, 14, "hud_dim")
    paused = hud.panel(56, 13, "console_black", 255)
    pd = ImageDraw.Draw(paused)
    _frame(pd, [0, 0, 55, 12], "console_edge")
    _text(paused, "PAUSED", 10, 3, "hud_dim")
    img.alpha_composite(paused, (SCREEN_W - 16 - cr.width - 16 - 66, 11))
    d.line([(14, 32), (SCREEN_W - 15, 32)], fill=rgba("console_edge"))
    # The scrolling window.
    if content is None:
        content = tree_content(page_name, branches, credits, selected, blink)
    tree, lay = content
    scroll = max(0, min(scroll, max(0, lay.height - VIEW_H)))
    view = Image.new("RGBA", (VIEW_W, VIEW_H), rgba("console_black")[:3] + (200,))
    view.alpha_composite(tree.crop((0, scroll, VIEW_W, scroll + VIEW_H)))
    vd = ImageDraw.Draw(view)
    _frame(vd, [0, 0, VIEW_W - 1, VIEW_H - 1], "console_mid")
    # Fade lines where the tree runs on past the window.
    if scroll > 0:
        for j, a in enumerate((200, 120, 50)):
            vd.line([(1, 1 + j), (VIEW_W - 9, 1 + j)], fill=rgba("console_black")[:3] + (a,))
    if scroll < lay.height - VIEW_H:
        for j, a in enumerate((200, 120, 50)):
            vd.line([(1, VIEW_H - 2 - j), (VIEW_W - 9, VIEW_H - 2 - j)], fill=rgba("console_black")[:3] + (a,))
    view.alpha_composite(scrollbar(VIEW_H - 4, lay.height, scroll), (VIEW_W - 7, 2))
    img.alpha_composite(view, (VIEW_X, VIEW_Y))
    # Detail of the picked node.
    if selected is not None:
        r, i, which = selected
        br = branches[r]
        node = br.nodes[i]
        st = node_state(br, i, credits)
        img.alpha_composite(detail_panel(node, st, credits, which), (VIEW_X, DETAIL_Y))
    hb = hints_bar(hints or TREE_HINTS)
    img.alpha_composite(hb, ((SCREEN_W - hb.width) // 2, SCREEN_H - 22))
    return img


# ---------------------------------------------------------------- chain counter

CHAIN_START, CHAIN_STEP, CHAIN_MAX = 5, 5, 50


def chain_mult(kills: int) -> float:
    if kills < CHAIN_START:
        return 1.0
    return min(2.0, 1.0 + 0.1 * (kills // CHAIN_STEP))


def chain_counter(kills: int, window: float = 1.0, frame: int = 0, rage: float | None = None) -> Image.Image:
    """Top-centre, under the wave banner: the chain's kill count, its multiplier, and a thin bar that
    drains while you go without a kill (it breaks when the bar runs out). Before the 5th kill it only
    shows the count, dim. At the cap the rampage starts: `rage` is the share of its 10 s left, and the
    whole counter turns orange-red with the bar counting the rampage down."""
    w, h = 112, 16
    img = hud.panel(w, h, "console_black", 225)
    d = ImageDraw.Draw(img)
    live = kills >= CHAIN_START
    if rage is not None:
        d.rectangle([1, 1, w - 2, h - 2], fill=rgba("rage_dark")[:3] + (150,))
        d.rectangle([0, 0, w - 1, h - 1], outline=rgba("rage_hi" if frame % 4 < 2 else "rage"))
        img.alpha_composite(S.tight(icon("rampage")), (3, 2))
        _text(img, "RAMPAGE", 18, 3, "rage_white")
        secs = max(0, int(math.ceil(10 * rage)))
        m = pixfont.render(f"X2 {secs}S", "rage_hi")
        img.alpha_composite(m, (w - m.width - 5, 3))
        bw = w - 22
        d.line([(18, h - 3), (18 + bw - 1, h - 3)], fill=rgba("rage_dark"))
        fill = int(round(bw * max(0.0, min(1.0, rage))))
        if fill:
            d.line([(18, h - 3), (18 + fill - 1, h - 3)], fill=rgba("rage_hi"))
        return img
    maxed = kills >= CHAIN_MAX
    edge = "rage" if maxed and frame % 2 == 0 else ("ion" if live else "console_edge")
    d.rectangle([0, 0, w - 1, h - 1], outline=rgba(edge))
    img.alpha_composite(S.tight(icon("chain", greyed=not live)), (3, 2))
    cw = _text(img, "CHAIN", 18, 3, "hud_dim")
    _text(img, str(kills), 18 + cw + 4, 3, "hud_text" if live else "hud_dim")
    mult = "MAX X2.0" if maxed else f"X{chain_mult(kills):.1f}"
    m = pixfont.render(mult, "ore" if live else "console_edge")
    img.alpha_composite(m, (w - m.width - 5, 3))
    # The window bar.
    bw = w - 22
    fill = int(round(bw * max(0.0, min(1.0, window))))
    d.line([(18, h - 3), (18 + bw - 1, h - 3)], fill=rgba("console_mid"))
    if fill:
        col = "ion" if window > 0.3 else "danger_pink"
        d.line([(18, h - 3), (18 + fill - 1, h - 3)], fill=rgba(col if live else "console_edge"))
    return img


def rage_edges(w: int, h: int, strength: float = 1.0, frame: int = 0) -> Image.Image:
    """The screen's edges glow orange-red for the rampage, pulsing a little. Dithered bands, so it
    stays pixel art rather than a smooth vignette."""
    img = Image.new("RGBA", (w, h), pix.CLEAR)
    a = np.zeros((h, w, 4), dtype=np.uint8)
    yy, xx = np.mgrid[0:h, 0:w]
    dist = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy))
    pulse = 0.85 + 0.15 * math.sin(frame * 0.9)
    checker = (xx + yy) % 2 == 0
    bands = [(0, 2, "rage_hi", 210, False), (2, 6, "rage", 160, False), (6, 12, "rage", 120, True),
             (12, 20, "rage_dark", 120, True)]
    for d0, d1, col, alpha, dither in bands:
        m = (dist >= d0) & (dist < d1)
        if dither:
            m &= checker
        c = rgba(col)
        a[m, 0], a[m, 1], a[m, 2] = c[0], c[1], c[2]
        a[m, 3] = int(alpha * strength * pulse)
    return Image.fromarray(a)


def rage_shot(img: Image.Image) -> Image.Image:
    """Your shots while the rampage lasts: the same shapes in orange-red."""
    return pix.recolor(img, ION_TO_RAGE)


def banner(text: str, color: str = "ore", scale: int = 2) -> Image.Image:
    t = pixfont.render(text, color, spacing=1)
    return pix.scale(t, scale)


def payout_pop(amount: int) -> Image.Image:
    return pixfont.render(f"+{amount:,} CR", "ore")


# ---------------------------------------------------------------- power-move effects

def invuln_shell(radius: int = 14, frame: int = 0, fade: float = 1.0) -> Image.Image:
    """Five seconds of invulnerability: a bright white shell with gold glints crawling round it.
    Your colors (white and cyan), with gold only as glints, never red."""
    size = radius * 2 + 5
    img = Image.new("RGBA", (size, size), pix.CLEAR)
    d = ImageDraw.Draw(img)
    c = size // 2
    steps = max(24, int(2 * math.pi * radius * 1.5))
    seen = []
    for i in range(steps):
        a = 2 * math.pi * i / steps
        p = (int(round(c + radius * math.cos(a))), int(round(c + radius * math.sin(a))))
        if p not in seen:
            seen.append(p)
    n = len(seen)
    for i, p in enumerate(seen):
        k = (i + frame * 2) % n
        if fade < 1.0 and (i * 7) % 10 >= fade * 10:
            continue
        if k % 12 == 0:
            d.point(p, fill=rgba("ore_hi"))
        elif k % 3 == 0:
            d.point(p, fill=rgba("ion_hi"))
        else:
            d.point(p, fill=rgba("ion_white"))
    # An inner shimmer ring, dashed.
    for i, p in enumerate(seen[::2]):
        if (i + frame) % 4 == 0:
            q = (c + int(round((p[0] - c) * 0.8)), c + int(round((p[1] - c) * 0.8)))
            d.point(q, fill=rgba("ion"))
    return img


def nova(radius: int, age: float, seed: int = 4) -> Image.Image:
    """The supernova: a thick bright ring racing out from your ship with rays behind it, fading from
    white to dark cyan as `age` goes 0 to 1."""
    size = radius * 2 + 7
    img = Image.new("RGBA", (size, size), pix.CLEAR)
    d = ImageDraw.Draw(img)
    c = size // 2
    tones = ["ion_white", "ion_hi", "ion", "ion_dark"]
    t0 = min(3, int(age * 4))
    for dr, tone in ((0, t0), (-1, min(3, t0 + 1)), (-3, min(3, t0 + 2)), (1, min(3, t0 + 1))):
        if radius + dr > 1:
            pix.pixel_circle(d, c, c, radius + dr, rgba(tones[tone]))
    if age < 0.5:
        core = max(1, int((1 - age * 2) * radius * 0.45))
        d.ellipse([c - core, c - core, c + core, c + core], fill=rgba("ion_hi" if age < 0.2 else "ion"))
        d.ellipse([c - core // 2, c - core // 2, c + core // 2, c + core // 2], fill=rgba("ion_white"))
    rng = pix.seeded(seed)
    for _ in range(18):
        a = rng.uniform(0, math.tau)
        r0 = radius * rng.uniform(0.45, 0.8)
        x0, y0 = c + r0 * math.cos(a), c + r0 * math.sin(a)
        x1, y1 = c + (radius - 2) * math.cos(a), c + (radius - 2) * math.sin(a)
        d.line([(x0, y0), (x1, y1)], fill=rgba(tones[min(3, t0 + 1)]))
    return img


def ring_pulse(radius: int, age: float) -> Image.Image:
    """The ring pulse: a double shockwave rolling outward from the ring's band."""
    size = radius * 2 + 7
    img = Image.new("RGBA", (size, size), pix.CLEAR)
    d = ImageDraw.Draw(img)
    c = size // 2
    tones = ["ion_white", "ion_hi", "ion", "ion_dark"]
    t0 = min(3, int(age * 4))
    pix.pixel_circle(d, c, c, radius, rgba(tones[t0]))
    pix.pixel_circle(d, c, c, radius - 1, rgba(tones[min(3, t0 + 1)]))
    if radius > 14:
        pix.pixel_circle(d, c, c, radius - 8, rgba(tones[min(3, t0 + 1)]), dash=3, gap=3)
        pix.pixel_circle(d, c, c, radius - 14, rgba(tones[min(3, t0 + 2)]), dash=2, gap=4)
    return img


def flee_mark(frame: int = 0) -> Image.Image:
    """Over a fleeing enemy: a small dim '!' so you can see it has given up (it won't shoot)."""
    return pixfont.render("!", "alien_green_hi" if frame % 2 == 0 else "alien_green")


def aim_line(scene: pix.Scene, p0, p1, frame: int = 0) -> None:
    """The laser sentry lining up: a faint dashed cyan line along the beam it's about to fire."""
    d = ImageDraw.Draw(scene.base)
    pix.dashed_line(d, p0, p1, rgba("ion_dark" if frame % 2 else "ion"), dash=3, gap=4)


def cooldown_slot(share: float, key: str = "V", ready: bool = False, frame: int = 0) -> Image.Image:
    """The console slot for a power move with a key: its icon, the key, and a clock that refills."""
    s = 22
    img = hud.panel(s, s, "console_black")
    d = ImageDraw.Draw(img)
    ic = S.tight(icon("invuln", greyed=not ready))
    img.alpha_composite(ic, ((s - ic.width) // 2, (s - ic.height) // 2))
    edge = "ion_hi" if ready and frame % 2 == 0 else ("ion" if ready else "console_edge")
    d.rectangle([0, 0, s - 1, s - 1], outline=rgba(edge))
    if not ready:
        # A dark wedge that shrinks as the cooldown runs out.
        per = 2 * (s - 1) * 2
        left = int(per * (1 - share))
        pts = [(x, 0) for x in range(s // 2, s)] + [(s - 1, y) for y in range(s)] + \
              [(x, s - 1) for x in range(s - 1, -1, -1)] + [(0, y) for y in range(s - 1, -1, -1)] + [(x, 0) for x in range(s // 2)]
        for p in pts[:left]:
            d.point(p, fill=rgba("console_mid"))
    k = pixfont.render(key, "hud_text")
    img.alpha_composite(k, (s - k.width - 1, s - 8))
    return img
