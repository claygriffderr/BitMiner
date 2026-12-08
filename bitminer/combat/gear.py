"""Your ship's upgrades in Secure the Base, from the upgrade tree (`tree.py`, sprint 14): boost,
sniper power, auto cannon fire rate, hull, shield and the lasso, plus the bonuses that come with
them. This module puts what the tree adds up to into effect on the stage, and runs the boost meter.
Every number comes from `data/tree.json` (the boost meter's from `data/shop.json`). No graphics.
"""

from __future__ import annotations

from dataclasses import replace

from ..settings import Tuning
from .specs import DEFENSE, SHOP, TREE
from .tree import Tree, nodes

# What older code (the console, the play log) calls each upgrade, and the tree branch behind it.
NAMES = {"boost": "boost", "sniper": "sniper", "auto": "auto", "armor": "hull", "hull": "hull",
         "shield": "shield", "mining": "mining", "sentry": "sentry"}


class Gear:
    def __init__(self, stage, tree: Tree | None = None) -> None:
        self.stage = stage
        self.tree = tree or Tree()
        self.boost = 1.0              # the boost meter, 0 to 1
        self.boosting = False         # boosting this step
        self.since_boost = 99.0       # seconds since you last boosted
        self.rage = 1.0               # the rampage's speed factor (economy.py sets it)
        self.apply()

    def level(self, key: str) -> int:
        if key == "lasso":
            return int(self.tree.last("mining", "lasso", 0))
        return self.tree.level(NAMES.get(key, key))

    @property
    def levels(self) -> dict[str, int]:
        return {k: self.tree.level(k) for k in self.tree.owned}

    def max_level(self, key: str) -> int:
        return len(nodes(NAMES.get(key, key)))

    def raise_level(self, key: str) -> None:
        """Take the next node of a branch for free (tests and the self-test)."""
        self.tree.buy(NAMES.get(key, key))
        self.after_buy(NAMES.get(key, key))

    def after_buy(self, branch: str) -> None:
        self.apply()
        if branch == "shield":
            self.stage.shield = self.stage.shield_max      # a new shield comes fully charged
        if branch == "boost":
            self.boost = 1.0

    def apply(self) -> None:
        """Put what the tree adds up to into effect on the stage."""
        st = self.stage
        t = self.tree
        lv = t.level("shield")
        if lv:
            st.shield_max = float(t.last("shield", "strength"))
            st.shield_delay = float(t.last("shield", "delay")) * max(0.0, 1.0 - t.bonus("recharge"))
            st.shield_regen = float(t.last("shield", "regen"))
            st.shield_level = min(3, lv)
            st.shield = min(st.shield, st.shield_max)
        else:
            st.shield_max = 0.0
            st.shield = 0.0
        hull_max = float(t.last("hull", "hull", DEFENSE["hull"]))
        if hull_max != st.hull_max:
            st.hull = min(hull_max, st.hull + max(0.0, hull_max - st.hull_max))   # new plating comes whole
            st.hull_max = hull_max
        st.armor_block = t.bonus("block", float(TREE["start_block"]))
        st.damage_mult["auto"] = 1.0
        st.damage_mult["sniper"] = float(t.last("sniper", "damage", 1.0))
        pierce = t.last("sniper", "pierce")
        if pierce is not None:
            st.sniper_pierce = int(pierce)
        rate = t.last("auto", "fire_rate")
        if rate is None:
            st.fire_rate.pop("auto", None)
        else:
            st.fire_rate["auto"] = float(rate)
        st.player_power = 1.0 + t.bonus("ship_damage")

    @property
    def boost_gain(self) -> float:
        return float(self.tree.last("boost", "gain", 0.0))

    # ------------------------------------------------------------ each step

    def step_boost(self, dt: float, want: bool) -> bool:
        """Drain the meter while you hold boost, refill it after a pause. Returns whether the
        ship is boosting this step."""
        s = SHOP["boost"]
        on = want and self.tree.level("boost") > 0 and self.boost > 0
        if on:
            self.boost = max(0.0, self.boost - dt / float(s["seconds"]))
            self.since_boost = 0.0
        else:
            self.since_boost += dt
            if self.since_boost >= float(s["delay"]):
                self.boost = min(1.0, self.boost + dt / float(s["refill"]))
        self.boosting = on
        return on

    def flight(self, tuning: Tuning) -> Tuning:
        """The flight settings for this step: more thrust and top speed while boosting, and twice
        both in a rampage."""
        k = (1.0 + self.boost_gain if self.boosting else 1.0) * self.rage
        if k == 1.0:
            return tuning
        return replace(tuning, thrust_main=tuning.thrust_main * k, thrust_side=tuning.thrust_side * k,
                       thrust_retro=tuning.thrust_retro * k, top_speed=tuning.top_speed * k)
