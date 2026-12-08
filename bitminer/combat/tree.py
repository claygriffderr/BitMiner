"""The upgrade tree (sprint 14): what you own of each branch, what the next node costs, buying it, and
what the branches add up to. No graphics: `ui/tree_screen.py` draws it, `gear.py` puts it into effect.

Every node, price and number comes from `data/tree.json`. A branch's nodes are bought in order. Main
nodes may carry a bonus that comes with them (its own box on the tree screen); the last nodes of a
branch are its signature unlocks. Signatures marked `soon` arrive in a later sprint and can't be bought.
"""

from __future__ import annotations

from dataclasses import dataclass

from .specs import TREE

BRANCHES: dict[str, dict] = {b["key"]: b for b in TREE["branches"]}
ORDER = tuple(BRANCHES)
PAGES = tuple(TREE["pages"])          # ship, base
STACKING = ("ship_damage", "kill_credits", "recharge", "dig")     # these bonuses add up along a branch
SETTING = ("block", "sentry_level")                                # these take the latest node's value


def nodes(branch: str) -> list[dict]:
    return BRANCHES[branch]["nodes"]


def page_branches(page: str) -> list[str]:
    return [k for k, b in BRANCHES.items() if b["page"] == page]


@dataclass
class NodeState:
    branch: str
    index: int
    state: str          # owned, next (buyable, money aside), locked (buy the one before), soon
    price: int


class Tree:
    def __init__(self, price_scale=lambda: 1.0) -> None:
        self.owned = {k: 0 for k in ORDER}
        self.price_scale = price_scale       # the TREE PRICES slider

    def level(self, branch: str) -> int:
        return self.owned[branch]

    def node(self, branch: str, i: int) -> dict:
        return nodes(branch)[i]

    def price(self, branch: str, i: int) -> int:
        return int(round(float(nodes(branch)[i]["price"]) * float(self.price_scale())))

    def state(self, branch: str, i: int) -> NodeState:
        n = nodes(branch)[i]
        lv = self.owned[branch]
        if i < lv:
            s = "owned"
        elif n.get("soon"):
            s = "soon"
        elif i == lv:
            s = "next"
        else:
            s = "locked"
        return NodeState(branch, i, s, self.price(branch, i))

    def next_price(self, branch: str) -> int | None:
        """What the next node of a branch costs, or None when there's nothing more to buy now."""
        lv = self.owned[branch]
        if lv >= len(nodes(branch)) or nodes(branch)[lv].get("soon"):
            return None
        return self.price(branch, lv)

    def buy(self, branch: str) -> dict | None:
        """Take the next node of a branch (the caller pays). Returns the node, or None."""
        if self.next_price(branch) is None:
            return None
        n = nodes(branch)[self.owned[branch]]
        self.owned[branch] += 1
        return n

    # ------------------------------------------------------------ what it adds up to

    def owned_nodes(self, branch: str) -> list[dict]:
        return nodes(branch)[: self.owned[branch]]

    def last(self, branch: str, key: str, default=None):
        """The value of `key` on the last owned node of a branch that has it."""
        for n in reversed(self.owned_nodes(branch)):
            if key in n:
                return n[key]
        return default

    def bonus(self, key: str, default: float = 0.0) -> float:
        """A bonus over the whole tree: summed for STACKING kinds, the latest for SETTING kinds."""
        total, latest = 0.0, None
        for branch in ORDER:
            for n in self.owned_nodes(branch):
                b = n.get("bonus") or {}
                if key in b:
                    total += float(b[key])
                    latest = float(b[key])
        if key in SETTING:
            return default if latest is None else latest
        return total

    def has(self, signature: str) -> bool:
        return any(n.get("signature") == signature for b in ORDER for n in self.owned_nodes(b))

    def unlocked(self, key: str) -> list:
        """Every value of `key` on owned nodes, e.g. the sentry kinds unlocked."""
        return [n[key] for b in ORDER for n in self.owned_nodes(b) if key in n]

    def spent(self) -> int:
        return sum(self.price(b, i) for b in ORDER for i in range(self.owned[b]))
