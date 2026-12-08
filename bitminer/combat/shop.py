"""The space station in Secure the Base (sprint 14): the upgrade tree's nodes (`tree.py`), and the
units you can buy again and again. No graphics: the tree screen in `ui/tree_screen.py` shows these
offers, and tests buy things directly.

- Tree nodes: bought in order along each branch; `buy_node` pays, takes the node and puts it into
  effect (the sniper and laser guns, unlimited missiles, the collector ring, sentry kinds and levels).
- SUPPLY units: drills (each costs `step` more than the last, no limit), mines (up to `max`
  carried), hull repairs, and a new collector ring once you own the tree's ring and yours is gone.
- BUILD units: one sentry of a kind the sentry branch has unlocked. Every sentry fights at the
  branch's level.

Prices and limits come from `data/shop.json` and `data/tree.json`.
"""

from __future__ import annotations

from dataclasses import dataclass

from .specs import SENTRIES, SHOP
from .tree import BRANCHES

SUPPLY = ("drill", "mine", "repair", "ring")
SENTRY_ITEMS = ("sentry_auto", "sentry_sniper", "sentry_missile", "sentry_laser")
SOON_SENTRIES = ("laser",)          # the laser sentry comes with the sentry branch's signature (a later sprint)
WEAPON_OF = {"missiles": "missile", "laser": "laser"}


@dataclass
class Offer:
    key: str
    price: int | None          # what it costs now; None when there's nothing to buy
    blocked: str = ""          # why you can't buy it: OWNED, FULL, MAX, LOCKED, SOON (empty if you can, money aside)

    @property
    def soon(self) -> bool:
        return self.blocked == "SOON"


class Shop:
    def __init__(self, game) -> None:
        self.game = game

    @staticmethod
    def item(key: str) -> dict:
        return SHOP["items"].get(key, {})

    @staticmethod
    def sentry_price(key: str) -> int:
        return int(SHOP["sentries"][key.split("_", 1)[1]])

    # ------------------------------------------------------------ units

    def offer(self, key: str) -> Offer:
        g = self.game
        st = g.stage
        if key in SENTRY_ITEMS:
            gun = key.split("_", 1)[1]
            if gun in SOON_SENTRIES:
                return Offer(key, None, "SOON")
            if gun not in g.tree.unlocked("unlock"):
                return Offer(key, None, "LOCKED")
            if len(g.defenses.sentries) + g.defenses.sentries_carried >= int(SENTRIES["max_out"]):
                return Offer(key, None, "MAX")
            return Offer(key, self.sentry_price(key))
        item = self.item(key)
        if key == "drill":
            return Offer(key, int(item["price"]) + int(item.get("step", 0)) * self.drills_owned())
        if key == "mine":
            if g.defenses.mines_carried >= int(item["max"]):
                return Offer(key, None, "FULL")
            return Offer(key, int(item["price"]))
        if key == "repair":
            if st.hull >= st.hull_max - 1e-6:
                return Offer(key, None, "FULL")
            return Offer(key, int(item["price"]))
        if key == "ring":
            if not g.tree.unlocked("ring"):
                return Offer(key, None, "LOCKED")
            if g.haul.has_ring() or g.haul.rings_carried > 0:
                return Offer(key, None, "OWNED")
            return Offer(key, int(item["price"]))
        return Offer(key, None, "SOON")

    def can_buy(self, key: str) -> bool:
        o = self.offer(key)
        return o.price is not None and not o.blocked and o.price <= self.game.credits

    def drills_owned(self) -> int:
        """Carried, set, and floating free waiting to be picked up."""
        return self.game.drills_carried + len(self.game.drills) + len(self.game.stage.loose)

    def buy(self, key: str) -> bool:
        """Buy one unit of `key` if you can. Returns whether it went through."""
        g = self.game
        if key in BRANCHES:
            return self.buy_node(key)
        if not self.can_buy(key):
            g.note(("no_sale", key))
            return False
        o = self.offer(key)
        st = g.stage
        g.credits -= o.price
        if key == "drill":
            g.drills_carried += 1
        elif key == "mine":
            g.defenses.mines_carried += 1
        elif key in SENTRY_ITEMS:
            g.defenses.carried.append((key.split("_", 1)[1], g.defenses.level))
        elif key == "repair":
            st.hull = min(st.hull_max, st.hull + st.hull_max * float(self.item(key)["restores"]))
        elif key == "ring":
            g.haul.rings_carried += 1
        g.note(("bought", key, o.price))
        return True

    # ------------------------------------------------------------ the tree

    def node_price(self, branch: str) -> int | None:
        return self.game.tree.next_price(branch)

    def can_buy_node(self, branch: str) -> bool:
        p = self.node_price(branch)
        return p is not None and p <= self.game.credits

    def buy_node(self, branch: str) -> bool:
        """Buy the next node of a branch if you can afford it, and put it into effect."""
        g = self.game
        if not self.can_buy_node(branch):
            g.note(("no_sale", branch))
            return False
        price = self.node_price(branch)
        node = g.tree.buy(branch)
        g.credits -= price
        st = g.stage
        if branch == "sniper" and g.tree.level("sniper") == 1:
            g.arsenal.own("sniper")
        sig = node.get("signature")
        if sig == "missiles":
            g.arsenal.own("missile")
            st.missile_stock = None          # unlimited: salvos reload on their own
            st.reload_missiles()
        elif sig == "laser":
            g.arsenal.own("laser")
        if node.get("ring"):
            g.haul.rings_carried += 1
        if "bonus" in node and "sentry_level" in node["bonus"]:
            g.defenses.set_level(int(node["bonus"]["sentry_level"]))
        g.gear.after_buy(branch)
        g.note(("bought", branch, price, g.tree.level(branch)))
        return True
