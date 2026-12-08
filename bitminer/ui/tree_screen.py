"""The upgrade tree at the station (sprint 14), drawn by the approved art code (`art/tree.py`).

Press E at the station: the tree fills the screen and the game pauses behind it. 1 and 2 pick the
SHIP and BASE pages, the arrow keys (or WASD) pick a box, Enter buys the picked upgrade (on a bonus,
the upgrade it comes with), the mouse wheel scrolls the tree, and E or Esc closes it. The mouse
works too: click a tab, a box or the buy button. Buying an upgrade sends a glow round its box and
down the line to light its bonus.

What each branch holds and costs comes from the tree (`combat/tree.py`) and the shop's units
(`combat/shop.py`); this turns that into the art's branches. The picture is rebuilt only when
something on it changes, and every frame while the glow runs.
"""

from __future__ import annotations

import arcade

from art import tree as T

from ..combat.shop import SENTRY_ITEMS, SUPPLY
from ..combat.specs import SHOP, TREE
from ..combat.tree import BRANCHES, PAGES, page_branches
from ..graphics.textures import tex

BLINK_HZ = 3
GLOW_TIME = 1.1             # seconds the purchase glow takes
FLASH_TIME = 0.08           # the bought box flashes first
SCROLL_STEP = 24            # game pixels a wheel click scrolls

ICON = {"boost": "boost", "sniper": "sniper", "auto": "auto", "hull": "hull", "shield": "shield",
        "mining": "lasso", "sentry": "sentry_auto"}
SIG_ICON = {"missiles": "missiles_inf", "laser": "laser", "storm": "storm", "invuln": "invuln",
            "supernova": "supernova", "pulse": "pulse", "laser_sentry": "sentry_laser"}
UNIT = {"drill": ("drill", "DRILL", "DRILL", "SET IT ON AN ORE ROCK WITH F. EACH ONE COSTS {step} MORE THAN THE LAST."),
        "mine": ("mine", "MINE", "EXPLOSIVE MINE", "HOLD G TO LAY THEM BEHIND YOU. CARRY UP TO {max}."),
        "repair": ("repair", "PATCH", "HULL PATCH", "RESTORES {share} OF YOUR HULL ON THE SPOT."),
        "ring": ("ring", "NEW RING", "NEW COLLECTOR RING", "BUILDS A NEW COLLECTOR RING IF YOURS WAS DESTROYED. HOLD T TO PLACE IT."),
        "sentry_auto": ("sentry_auto", "AUTO", "AUTO CANNON SENTRY", "PLACE IT WITH R. PRESS R INSIDE THE RING TO MOUNT IT."),
        "sentry_sniper": ("sentry_sniper", "SNIPER", "SNIPER SENTRY", "PLACE IT WITH R. PRESS R INSIDE THE RING TO MOUNT IT."),
        "sentry_missile": ("sentry_missile", "MISSILE", "MISSILE SENTRY", "PLACE IT WITH R. PRESS R INSIDE THE RING TO MOUNT IT."),
        "sentry_laser": ("sentry_laser", "LASER", "LASER SENTRY", "COMES WITH THE SENTRY BRANCH'S LASER, IN A LATER SPRINT.")}
BLOCKED = {"FULL": "CARRYING THE MOST", "OWNED": "YOU HAVE ONE", "MAX": "YOU HAVE THE MOST",
           "LOCKED": "UNLOCK IT ABOVE", "SOON": "COMING LATER"}
HINTS = [("1-2", "PAGE"), ("WHEEL", "SCROLL"), ("ARROWS", "PICK"), ("ENTER", "BUY"), ("E", "RESUME")]


def _node_kind(branch: str, n: dict) -> str:
    sig = n.get("signature")
    if sig:
        return SIG_ICON.get(sig, "rampage")
    if branch == "mining" and n.get("ring"):
        return "ring"
    if branch == "sentry":
        return "sentry_" + n.get("unlock", "auto")
    return ICON.get(branch, branch)


def tree_branch(game, key: str) -> T.Branch:
    b = BRANCHES[key]
    t = game.tree
    out, states = [], []
    for i, n in enumerate(b["nodes"]):
        st = t.state(key, i)
        bonus = n.get("bonus") or {}
        out.append(T.Node(_node_kind(key, n), n["name"], bonus.get("label", ""), st.price, n.get("title", n["name"]),
                          n.get("text", ""), signature=bool(n.get("signature")), bonus_text=bonus.get("text", ""),
                          soon=st.state == "soon"))
        if st.state == "next":
            states.append("next" if st.price <= game.credits else "short")
        elif st.state == "soon":
            states.append("locked")
        else:
            states.append(st.state)
    return T.Branch(b["name"], b.get("group", ""), out, t.level(key), states=states)


def unit_branch(game, name: str, group: str, keys) -> T.Branch:
    shop = game.shop
    out, states = [], []
    item = SHOP["items"]
    for key in keys:
        kind, label, title, text = UNIT[key]
        o = shop.offer(key)
        text = text.format(step=item["drill"].get("step", 0), max=item["mine"]["max"],
                           share=f"{int(round(100 * float(item['repair']['restores'])))}%")
        count = _count(game, key)
        price = o.price if o.price is not None else _list_price(key)
        node = T.Node(kind, label, "", price, title, text, unit=True, count=count, soon=o.blocked == "SOON",
                      blocked=BLOCKED.get(o.blocked, ""))
        out.append(node)
        if o.blocked in ("LOCKED", "SOON"):
            states.append("locked")
        elif o.blocked:
            states.append("short")
        else:
            states.append("next" if o.price <= game.credits else "short")
    return T.Branch(name, group, out, units=True, states=states)


def _list_price(key: str) -> int:
    if key in SENTRY_ITEMS:
        return int(SHOP["sentries"][key.split("_", 1)[1]])
    return int(SHOP["items"].get(key, {}).get("price", 0))


def _count(game, key: str) -> str | None:
    d = game.defenses
    if key == "drill":
        return f"{game.shop.drills_owned()} OWNED"
    if key == "mine":
        return f"{d.mines_carried}/{int(SHOP['items']['mine']['max'])}"
    if key == "repair":
        st = game.stage
        return f"HULL {int(round(100 * st.hull / st.hull_max))}%"
    if key in SENTRY_ITEMS:
        gun = key.split("_", 1)[1]
        held = sum(1 for g, _ in d.carried if g == gun)
        out = sum(1 for s in d.sentries if s.gun == gun)
        return f"{held} HELD {out} OUT" if held or out else None
    return None


def page_tree(game, page: str) -> list[tuple[T.Branch, str]]:
    """The branches of a page, each with its key (a tree branch, or "supply" / "build")."""
    out = []
    if page == "base":
        out.append((unit_branch(game, "SUPPLY", "", SUPPLY), "supply"))
    for key in page_branches(page):
        out.append((tree_branch(game, key), key))
        if key == "sentry":
            out.append((unit_branch(game, "BUILD", BRANCHES["sentry"].get("group", ""), SENTRY_ITEMS), "build"))
    return out


class TreeScreen:
    def __init__(self, textures) -> None:
        self.textures = textures
        self.sprites = arcade.SpriteList()
        self.sprite: arcade.Sprite | None = None
        self.page = PAGES[0]
        self.selected = {p: (1 if p == "ship" else 1, 0, "main") for p in PAGES}
        self.scroll = {p: 0 for p in PAGES}
        self.visible = False
        self.glow: tuple | None = None        # (page, row, i, started) while the purchase glow runs
        self._key = None
        self._n = 0
        self._rows: list = []
        self._layout = None
        self.time = 0.0

    # ------------------------------------------------------------ what's picked

    def rows(self, game) -> list[tuple[T.Branch, str]]:
        return page_tree(game, self.page)

    @property
    def pick(self) -> tuple[int, int, str]:
        return self.selected[self.page]

    def picked(self) -> tuple[str, int, str] | None:
        """(branch key or unit key, node index, "main" or "bonus") for what's picked."""
        if not self._rows:
            return None
        r, i, which = self.pick
        r = max(0, min(r, len(self._rows) - 1))
        br, key = self._rows[r]
        i = max(0, min(i, len(br.nodes) - 1))
        if key in ("supply", "build"):
            return ((SUPPLY if key == "supply" else SENTRY_ITEMS)[i], i, "main")
        return key, i, which

    def pick_page(self, i: int) -> None:
        if 0 <= i < len(PAGES):
            self.page = PAGES[i]

    def move(self, dx: int, dy: int) -> None:
        """Arrow keys: along a branch, or down to a bonus and on to the next branch."""
        if not self._rows:
            return
        r, i, which = self.pick
        n = len(self._rows)
        if dx:
            br = self._rows[r][0]
            i = max(0, min(len(br.nodes) - 1, i + dx))
            if which == "bonus" and not br.nodes[i].bonus:
                which = "main"
        if dy > 0:
            br = self._rows[r][0]
            if which == "main" and i < len(br.nodes) and br.nodes[i].bonus:
                which = "bonus"
            elif r < n - 1:
                r, which = r + 1, "main"
        elif dy < 0:
            if which == "bonus":
                which = "main"
            elif r > 0:
                r -= 1
                br = self._rows[r][0]
                i = min(i, len(br.nodes) - 1)
                which = "bonus" if br.nodes[i].bonus else "main"
        br = self._rows[r][0]
        i = min(i, len(br.nodes) - 1)
        self.selected[self.page] = (r, i, which)
        self._follow()

    def _follow(self) -> None:
        """Scroll so the picked box is in view."""
        lay = self._layout
        if lay is None:
            return
        r, i, which = self.pick
        pos = (lay.bonus if which == "bonus" else lay.main).get((r, i))
        if pos is None:
            return
        y = pos[1]
        h = T.BONUS_H if which == "bonus" else T.NODE_H
        under = lay.bonus.get((r, i)) if which == "main" else None
        if under is not None:
            h = under[1] + T.BONUS_H - y           # keep a main box's bonus in view with it
        top = self.scroll[self.page]
        if y - 10 < top:
            top = y - 10
        elif y + h + 10 > top + T.VIEW_H:
            top = y + h + 10 - T.VIEW_H
        self.scroll[self.page] = self._clamp(top)

    def _clamp(self, s: int) -> int:
        lay = self._layout
        most = 0 if lay is None else max(0, lay.height - T.VIEW_H)
        return int(max(0, min(most, s)))

    def wheel(self, clicks: float) -> None:
        self.scroll[self.page] = self._clamp(self.scroll[self.page] - int(clicks * SCROLL_STEP))

    # ------------------------------------------------------------ buying

    def buy(self, game) -> bool:
        p = self.picked()
        if p is None:
            return False
        key, i, which = p
        if key in BRANCHES:
            if i != game.tree.level(key):
                return False               # only the next node of a branch can be bought
            ok = game.shop.buy_node(key)
            if ok and BRANCHES[key]["nodes"][i].get("bonus"):
                r = self.pick[0]
                self.glow = (self.page, r, i, self.time)
            return ok
        return game.shop.buy(key)

    # ------------------------------------------------------------ the mouse

    def click(self, game, x: float, y: float) -> str | None:
        """A click at game pixel (x, y). Returns "buy" on the buy button, "inside" elsewhere."""
        if not self.visible:
            return None
        px, py = x, T.SCREEN_H - y
        for k, (bx, by, bw, bh) in enumerate(T.tab_boxes()):
            if bx <= px < bx + bw and by <= py < by + bh:
                self.pick_page(k)
                return "inside"
        bx, by, bw, bh = T.BUY_BOX
        if bx <= px < bx + bw and by <= py < by + bh:
            return "buy"
        lay = self._layout
        if lay is not None and T.VIEW_X <= px < T.VIEW_X + T.VIEW_W and T.VIEW_Y <= py < T.VIEW_Y + T.VIEW_H:
            cx, cy = px - T.VIEW_X, py - T.VIEW_Y + self.scroll[self.page]
            for (r, i), (nx, ny) in lay.main.items():
                if nx <= cx < nx + T.NODE_W and ny <= cy < ny + T.NODE_H:
                    self.selected[self.page] = (r, i, "main")
                    return "inside"
            for (r, i), (nx, ny) in lay.bonus.items():
                if nx <= cx < nx + T.BONUS_W and ny <= cy < ny + T.BONUS_H:
                    self.selected[self.page] = (r, i, "bonus")
                    return "inside"
        return "inside"

    # ------------------------------------------------------------ each frame

    def update(self, game, time: float) -> None:
        self.time = time
        self.visible = game.station_open
        if not self.visible:
            self.glow = None
            return
        rows = self.rows(game)
        self._rows = rows
        branches = [b for b, _ in rows]
        self._layout = T.tree_layout(branches)
        r, i, which = self.pick
        r = max(0, min(r, len(rows) - 1))
        i = max(0, min(i, len(branches[r].nodes) - 1))
        if which == "bonus" and not branches[r].nodes[i].bonus:
            which = "main"
        self.selected[self.page] = (r, i, which)
        self.scroll[self.page] = self._clamp(self.scroll[self.page])
        warn = game.enemy_near()
        blink = int(time * BLINK_HZ) % 2 == 0
        glow = self.glow if self.glow and self.glow[0] == self.page else None
        t = None
        if glow is not None:
            t = (time - glow[3]) / GLOW_TIME
            if t >= 1.0 + FLASH_TIME / GLOW_TIME:
                self.glow = glow = t = None
        key = repr((self.page, self.selected[self.page], self.scroll[self.page], [(b.owned, b.states, [n.count for n in b.nodes], [n.price for n in b.nodes]) for b in branches],
                    game.credits, blink, t, warn))
        if key == self._key:
            return
        self._key = key
        page_name = TREE["pages"][self.page]
        sel = self.selected[self.page]
        if glow is not None:
            gr, gi = glow[1], glow[2]
            img, lay = T.tree_content(page_name, branches, game.credits, sel, blink, pending=(gr, gi))
            node = branches[gr].nodes[gi]
            if t < FLASH_TIME / GLOW_TIME:
                x0, y0 = lay.main[(gr, gi)]
                img.alpha_composite(T.node_box(node, "owned", flash=True), (x0, y0))
            else:
                tt = min(1.0, t - FLASH_TIME / GLOW_TIME)
                flash = T.glow_run(img, lay, (gr, gi), tt, node)
                if flash > 0:
                    bx, by = lay.bonus[(gr, gi)]
                    img.alpha_composite(T.bonus_box(node, True, flash=1 - flash if flash < 1 else 0.0), (bx, by))
            content = (img, lay)
        else:
            content = T.tree_content(page_name, branches, game.credits, sel, blink)
        img = T.tree_screen(self.page, branches, game.credits, sel, self.scroll[self.page], blink, content=content,
                            see_through=True, page_name=page_name, hints=HINTS)
        if warn:
            from art import pixfont
            msg = pixfont.render("ENEMIES NEAR THE STATION", "danger_pink_hi" if blink else "danger_red")
            img.alpha_composite(msg, ((T.SCREEN_W - msg.width) // 2, T.SCREEN_H - 34))
        self._n += 1
        texture = tex(img, f"tree_screen_{self._n}")
        if self.sprite is None:
            self.sprite = arcade.Sprite(texture)
            self.sprite.center_x = T.SCREEN_W / 2
            self.sprite.center_y = T.SCREEN_H / 2
            self.sprites.append(self.sprite)
        else:
            self.sprite.texture = texture

    def click_test(self, x: float, y: float) -> bool:
        return self.visible

    def draw(self) -> None:
        if self.visible and self.sprite is not None:
            self.sprites.draw(pixelated=True)
