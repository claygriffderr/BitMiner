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
    elif kind == "sentry_laser":
        img = S.tight(laser_sentry(0.0, charge=0.6))
    elif kind in ICONS:
        img = pix.from_grid(ICONS[kind], _LEGEND)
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

PANEL_W, PANEL_H = 404, 252
LABEL_W = 50
NODE_W, NODE_H = 66, 22
NODE_GAP = 4
ROW_H = 36
PRICES = (400, 1200, 2800, 4000)


@dataclass
class Node:
    kind: str                 # icon kind
    name: str                 # short name in the box (7 letters or so)
    bonus: str                # the short bonus line in the box
    price: int
    title: str = ""           # for the detail strip
    text: str = ""            # for the detail strip
    signature: bool = False
    unit: bool = False        # a thing you buy again and again (drills, sentries)
    count: str | None = None  # units: how many you carry or own


@dataclass
class Branch:
    name: str
    group: str
    nodes: list[Node]
    owned: int = 0            # nodes bought, in order; units ignore this
    units: bool = False
    locked_from: int = 99     # units: the first one you haven't unlocked yet


def ship_page(owned: dict[str, int]) -> list[Branch]:
    L1, L2, L3, SIG = PRICES
    return [
        Branch("BOOST", "", [
            Node("boost", "LV 1", "+20% SPD", L1, "BOOST 1", "HOLD SHIFT FOR 20% MORE THRUST AND TOP SPEED."),
            Node("boost", "LV 2", "+40% SPD", L2, "BOOST 2", "HOLD SHIFT FOR 40% MORE THRUST AND TOP SPEED."),
            Node("boost", "LV 3", "+80% SPD", L3, "BOOST 3", "HOLD SHIFT FOR 80% MORE THRUST AND TOP SPEED."),
        ], owned.get("boost", 0)),
        Branch("SNIPER", "WEAPONS", [
            Node("sniper", "LV 1", "+5% DMG", L1, "SNIPER", "BUYS THE SNIPER. ALL YOUR GUNS DO 5% MORE DAMAGE."),
            Node("sniper", "LV 2", "+10% DMG", L2, "SNIPER 2", "MORE DAMAGE AND PIERCE. ALL YOUR GUNS +10% MORE."),
            Node("sniper", "LV 3", "+20% DMG", L3, "SNIPER 3", "MORE DAMAGE AND PIERCE. ALL YOUR GUNS +20% MORE."),
            Node("missiles_inf", "MISSILE", "NO AMMO", SIG // 2, "UNLIMITED MISSILES", "SALVOS OF 6 THAT RELOAD ON THEIR OWN. NOTHING TO BUY.", signature=True),
            Node("laser", "LASER", "3 CHARGE", SIG // 2, "LASER", "CHARGE 1.2 S, THEN A 4 S BEAM THAT ERASES SMALL SHIPS. SPIN WITH IT.", signature=True),
        ], owned.get("sniper", 0)),
        Branch("TURRET", "WEAPONS", [
            Node("auto", "LV 1", "+5% CR", L1, "TURRET 1", "14 SHOTS A SECOND, FROM 11. KILLS PAY 5% MORE."),
            Node("auto", "LV 2", "+10% CR", L2, "TURRET 2", "18 SHOTS A SECOND. KILLS PAY 10% MORE ON TOP."),
            Node("auto", "LV 3", "+20% CR", L3, "TURRET 3", "24 SHOTS A SECOND. KILLS PAY 20% MORE ON TOP."),
            Node("rampage", "RAMPAGE", "FLEES", SIG, "RAMPAGE", "MAX OUT A CHAIN AND EVERY ENEMY FLEES FOR 10 S. THEY STOP SHOOTING.", signature=True),
        ], owned.get("turret", 0)),
        Branch("HULL", "HEALTH", [
            Node("hull", "LV 1", "BLK 40%", L1, "HULL 1", "HULL 130, FROM 100. HITS ON YOUR HULL DO 40% LESS."),
            Node("hull", "LV 2", "BLK 60%", L2, "HULL 2", "HULL 170. HITS ON YOUR HULL DO 60% LESS."),
            Node("hull", "LV 3", "BLK 80%", L3, "HULL 3", "HULL 220. HITS ON YOUR HULL DO 80% LESS."),
            Node("invuln", "INVULN", "PRESS V", SIG, "INVULNERABILITY", "PRESS V: 5 S UNTOUCHABLE. YOU CAN BUILD BUT NOT SHOOT. 60 S COOLDOWN.", signature=True),
        ], owned.get("hull", 0)),
        Branch("SHIELD", "HEALTH", [
            Node("shield", "LV 1", "RCH -5%", L1, "SHIELD 1", "A SHIELD OF 40. IT REFILLS 5% SOONER AFTER A HIT."),
            Node("shield", "LV 2", "RCH -10%", L2, "SHIELD 2", "SHIELD 100. IT REFILLS 10% SOONER ON TOP."),
            Node("shield", "LV 3", "RCH -20%", L3, "SHIELD 3", "SHIELD 180. IT REFILLS 20% SOONER ON TOP."),
            Node("supernova", "NOVA", "ON POP", SIG, "SUPERNOVA", "WHEN YOUR SHIELD POPS IT BLASTS EVERYTHING CLOSE. REARMS WHEN FULL.", signature=True),
        ], owned.get("shield", 0)),
    ]


def base_page(owned: dict[str, int], drills: int = 6) -> list[Branch]:
    L1, L2, L3, SIG = PRICES
    sentries = owned.get("sentries", 0)
    return [
        Branch("SUPPLY", "ANY TIME", [
            Node("drill", "DRILL", "NO LIMIT", 150 + 50 * drills, "DRILL", "SET IT ON AN ORE ROCK WITH F. EACH ONE COSTS 50 MORE THAN THE LAST.", unit=True, count=f"{drills} OWNED"),
            Node("mine", "MINE", "CARRY 5", 40, "EXPLOSIVE MINE", "HOLD G TO LAY THEM. CARRY UP TO 5.", unit=True, count="3/5"),
            Node("repair", "REPAIR", "HEAL 50%", 100, "HULL REPAIR", "RESTORES HALF YOUR HULL ON THE SPOT.", unit=True),
        ], units=True),
        Branch("MINING", "BASE", [
            Node("lasso", "LASSO 1", "+5% ORE", L1, "LASSO 1", "TOW EVERY ROCK BUT THE BIGGEST WITH Q. DRILLS DIG 5% FASTER."),
            Node("lasso", "LASSO 2", "+10% ORE", L2, "LASSO 2", "TOW ANY ROCK. DRILLS DIG 10% FASTER ON TOP."),
            Node("ring", "RING", "+20% ORE", L3, "COLLECTOR RING", "HOLDS 4 ROCKS AND SELLS THEIR ORE. MENDS ITSELF. DRILLS 20% FASTER."),
            Node("pulse", "PULSE", "AUTO", SIG, "RING PULSE", "WHEN THE RING IS SWARMED OR LOW, IT BLASTS SMALL SHIPS OFF ITSELF.", signature=True),
        ], owned.get("mining", 0)),
        Branch("SENTRY", "", [
            Node("sentry_auto", "AUTO", "ALL +1", L1, "AUTO CANNON SENTRIES", "UNLOCKS THEM. EVERY SENTRY GETS FASTER AND STRONGER."),
            Node("sentry_sniper", "SNIPER", "ALL +2", L2, "SNIPER SENTRIES", "UNLOCKS THEM. EVERY SENTRY GETS FASTER AND STRONGER."),
            Node("sentry_missile", "MISSILE", "ALL +3", L3, "MISSILE SENTRIES", "UNLOCKS THEM. EVERY SENTRY GETS FASTER AND STRONGER."),
            Node("sentry_laser", "LASER", "AIMS", SIG, "LASER SENTRY", "A 2 S CHARGE, THEN A BEAM LINED UP THROUGH AS MANY ENEMIES AS IT CAN.", signature=True),
        ], sentries),
        Branch("BUILD", "", [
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


def node_box(node: Node, state: str, selected: bool = False, blink: bool = True) -> Image.Image:
    fill = {"owned": "console_mid", "next": "console_dark", "short": "console_dark", "locked": "console_black"}[state]
    img = hud.panel(NODE_W, NODE_H, fill, 245)
    d = ImageDraw.Draw(img)
    edge = {"owned": "ion", "next": "ion_hi" if blink else "ion", "short": "ion_dark", "locked": "console_mid"}[state]
    d.rectangle([0, 0, NODE_W - 1, NODE_H - 1], outline=rgba(edge))
    if node.signature:
        # Signature nodes get a second frame and bright corners.
        inner = "ion_dark" if state == "locked" else "ion"
        d.rectangle([2, 2, NODE_W - 3, NODE_H - 3], outline=rgba(inner if state != "locked" else "console_mid"))
        corner = "ion_white" if state in ("owned", "next") else ("ion" if state == "short" else "console_edge")
        for cx, cy in ((0, 0), (NODE_W - 1, 0), (0, NODE_H - 1), (NODE_W - 1, NODE_H - 1)):
            d.point((cx, cy), fill=rgba(corner))
    if selected:
        d.rectangle([-1, -1, NODE_W, NODE_H], outline=rgba("ion_white"))
        d.rectangle([0, 0, NODE_W - 1, NODE_H - 1], outline=rgba("ion_white"))
    ic = S.tight(icon(node.kind, greyed=state == "locked"))
    if ic.height > 15:
        ic = ic.resize((ic.width * 15 // ic.height, 15), Image.NEAREST)
    img.alpha_composite(ic, (2 + (15 - ic.width) // 2, (NODE_H - ic.height) // 2))
    name_col = {"owned": "hud_text", "next": "hud_text", "short": "hud_text", "locked": "hud_dim"}[state]
    _text(img, node.name, 19, 4, name_col)
    sub = node.count if (node.unit and node.count) else node.bonus
    if sub:
        sub_col = "ion_hi" if state == "owned" else ("ion" if state in ("next", "short") else "console_edge")
        if node.unit:
            sub_col = "hud_dim"
        _text(img, sub, 19, 13, sub_col)
    return img


def _price_tag(node: Node, state: str) -> Image.Image:
    if state == "owned":
        return pixfont.render("OWNED", "ion")
    col = {"next": "ore", "short": "console_edge", "locked": "console_mid"}[state]
    return pixfont.render(f"{node.price:,}", col)


def detail_strip(node: Node, state: str, credits: int, w: int) -> Image.Image:
    img = hud.panel(w, 40, "console_black", 240)
    _text(img, node.title or node.name, 6, 5, "hud_text")
    from .station import wrap
    lines = wrap(node.text, w - 120)
    for i, line in enumerate(lines[:3]):
        _text(img, line, 6, 15 + i * 8, "hud_dim")
    # Buy button on the right.
    bw, bh = 104, 20
    ok = state == "next"
    btn = hud.panel(bw, bh, "console_mid" if ok else "console_dark")
    bd = ImageDraw.Draw(btn)
    if ok:
        bd.rectangle([0, 0, bw - 1, bh - 1], outline=rgba("ion"))
        p = pixfont.render(f"{node.price:,}", "ore")
        btn.alpha_composite(pixfont.render("BUY", "hud_text"), (6, 7))
        k = pixfont.render("ENTER", "hud_dim")
        btn.alpha_composite(k, (bw - k.width - 5, 7))
        btn.alpha_composite(p, (bw - k.width - 10 - p.width, 7))
    elif state == "owned":
        btn.alpha_composite(pixfont.render("OWNED", "ion"), (6, 7))
    elif state == "short":
        need = pixfont.render(f"NEED {node.price - credits:,} MORE", "console_edge")
        btn.alpha_composite(need, (bw - need.width - 5, 7))
    else:
        btn.alpha_composite(pixfont.render("BUY THE ONE BEFORE", "console_edge"), (5, 7))
    img.alpha_composite(btn, (w - bw - 6, 10))
    return img


TREE_PAGES = (("ship", "SHIP"), ("base", "MINING/DEFENSE"))


def tree_panel(page: str, branches: list[Branch], credits: int, selected: tuple[int, int],
               blink: bool = True) -> Image.Image:
    """The station screen as a tree: one row per branch, upgrades left to right, the signature unlock
    at the end. It keeps today's footprint on the right of the screen, so the fight stays in view."""
    img = hud.panel(PANEL_W, PANEL_H, "console_dark", 238)
    d = ImageDraw.Draw(img)
    _text(img, "SPACE STATION", 8, 6, "hud_text")
    cr = pixfont.render(f"{credits:,}", "ore")
    img.alpha_composite(cr, (PANEL_W - 8 - cr.width, 6))
    _text(img, "CR", PANEL_W - 8 - cr.width - 16, 6, "hud_dim")
    x = 6
    for i, (key, lbl) in enumerate(TREE_PAGES):
        on = key == page
        label = f"{i + 1} {lbl}"
        tw = pixfont.text_width(label) + 16
        tab = hud.panel(tw, 15, "console_mid" if on else "console_black")
        td = ImageDraw.Draw(tab)
        if on:
            td.line([(1, 0), (tw - 2, 0)], fill=rgba("ion_hi"))
            td.line([(1, 1), (tw - 2, 1)], fill=rgba("ion"))
        _text(tab, label, 8, 5, "hud_text" if on else "hud_dim")
        img.alpha_composite(tab, (x, 20))
        x += tw + 4
    d.line([(6, 35), (PANEL_W - 7, 35)], fill=rgba("console_edge"))
    y0 = 40
    row_h = min(ROW_H, (PANEL_H - y0 - 46) // len(branches))
    sel_node, sel_state = None, "locked"
    last_group = None
    for r, br in enumerate(branches):
        y = y0 + r * row_h
        if br.group != last_group:
            _text(img, br.group, 6, y + 1, "console_edge")
            last_group = br.group
        _text(img, br.name, 6, y + 10, "hud_text")
        if not br.units:
            pips = hud.level_pips(min(br.owned, 3), 3, size=3, gap=2)
            img.alpha_composite(pips, (6, y + 19))
        for i, node in enumerate(br.nodes):
            nx = LABEL_W + i * (NODE_W + NODE_GAP)
            st = node_state(br, i, credits)
            if i > 0 and not br.units:
                lit = i <= br.owned
                cy = y + NODE_H // 2
                d.line([(nx - NODE_GAP, cy), (nx - 1, cy)], fill=rgba("ion" if lit else "console_edge"))
                if lit:
                    d.point((nx - NODE_GAP // 2, cy), fill=rgba("ion_white"))
            sel = (r, i) == selected
            img.alpha_composite(node_box(node, st, sel, blink), (nx, y))
            tag = _price_tag(node, st)
            img.alpha_composite(tag, (nx + (NODE_W - tag.width) // 2, y + NODE_H + 2))
            if sel:
                sel_node, sel_state = node, st
    if sel_node is not None:
        img.alpha_composite(detail_strip(sel_node, sel_state, credits, PANEL_W - 12), (6, PANEL_H - 46))
    return img


TREE_HINTS = [("1-2", "PAGE"), ("ARROWS", "PICK"), ("ENTER", "BUY"), ("E", "LEAVE")]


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


# ---------------------------------------------------------------- chain counter

CHAIN_START, CHAIN_STEP, CHAIN_MAX = 5, 5, 50


def chain_mult(kills: int) -> float:
    if kills < CHAIN_START:
        return 1.0
    return min(2.0, 1.0 + 0.1 * (kills // CHAIN_STEP))


def chain_counter(kills: int, window: float = 1.0, frame: int = 0) -> Image.Image:
    """Top-centre, under the wave banner: the chain's kill count, its multiplier, and a thin bar that
    drains while you go without a kill (it breaks when the bar runs out). Before the 5th kill it only
    shows the count, dim. At the cap it reads MAX and blinks."""
    w, h = 112, 16
    img = hud.panel(w, h, "console_black", 225)
    d = ImageDraw.Draw(img)
    live = kills >= CHAIN_START
    maxed = kills >= CHAIN_MAX
    edge = "ore" if maxed and frame % 2 == 0 else ("ion" if live else "console_edge")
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
