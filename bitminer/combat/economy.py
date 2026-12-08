"""Kill pay, kill chains and the rampage (sprint 14). No graphics.

Every enemy you destroy pays its threat points x `per_threat` x (1 + wave / `wave_div`) credits, so
kills pay more as the waves grow, times the KILL PAY slider and the auto cannon branch's bonus.
Your own kills (your guns, missiles, laser, mines, rams and thrown rocks, but not your sentries')
build a chain: from the `start`th kill each one pays a rising multiplier, up to `cap` at the CHAIN
CAP slider's kill count, and the chain breaks after `window` seconds without a kill. Reaching the
cap pays a big payout to everyone and starts a rampage: for `seconds` your speed, damage and
shield recharge are multiplied, then the chain starts over. The auto cannon's Missile Storm
(a later sprint) adds to it.

Every number comes from the `economy` block of `data/shop.json`.
"""

from __future__ import annotations

from .specs import SHOP, THREAT

ECON = SHOP["economy"]
SENTRY_SOURCES = ("sentry_auto", "sentry_sniper", "sentry_missile")


class Economy:
    def __init__(self, game) -> None:
        self.game = game
        self.chain = 0                # kills in the chain now
        self.chain_left = 0.0         # seconds before the chain breaks without another kill
        self.best_chain = 0
        self.rampage = 0.0            # seconds of rampage left (0: none)
        self.rampages = 0
        self.earned = {"kills": 0, "mining": 0, "payouts": 0}    # for the income readout

    # ------------------------------------------------------------ numbers

    @property
    def tuning(self):
        return self.game.tuning

    @property
    def cap_kills(self) -> int:
        return max(int(ECON["chain"]["step"]), int(round(self.tuning.chain_cap)))

    def multiplier(self, kills: int | None = None) -> float:
        """What a kill pays times, with a chain of `kills` (this one included)."""
        c = ECON["chain"]
        k = self.chain if kills is None else kills
        if self.rampage > 0:
            return float(c["cap"])
        if k < int(c["start"]):
            return 1.0
        step = int(c["step"])
        steps = (k // step) * step
        return min(float(c["cap"]), 1.0 + (float(c["cap"]) - 1.0) * steps / self.cap_kills)

    def base_pay(self, kind: str) -> float:
        p = ECON["kill_pay"]
        wave = self.game.fleet.launched
        if kind == "mothership":
            return float(p.get("mothership", 0))
        threat = float(THREAT.get(kind, 1.0))
        return threat * float(p["per_threat"]) * (1.0 + wave / float(p["wave_div"]))

    def pay(self, kind: str, chained: bool) -> int:
        bonus = 1.0 + self.game.tree.bonus("kill_credits")
        mult = self.multiplier() if chained else 1.0
        return int(round(self.base_pay(kind) * self.tuning.kill_pay * bonus * mult))

    # ------------------------------------------------------------ each step

    def on_kill(self, kind: str, source: str) -> tuple[int, bool]:
        """A kill: count it toward the chain if it's yours, and return (credits, chained)."""
        mine = source not in SENTRY_SOURCES and source != ""
        if mine:
            self.chain += 1
            self.chain_left = float(ECON["chain"]["window"])
            self.best_chain = max(self.best_chain, self.chain)
        return self.pay(kind, mine), mine

    def step(self, dt: float, events: list) -> None:
        g = self.game
        st = g.stage
        for ev in [ev for ev in events if ev[0] == "kill"]:
            credits, chained = self.on_kill(ev[1], ev[2])
            if credits:
                g.credits += credits
                self.earned["kills"] += credits
                events.append(("bounty", ev[1], credits, ev[4], ev[5], self.chain if chained else 0))
            if chained and self.rampage <= 0 and self.chain >= self.cap_kills:
                self.start_rampage(events)
        if self.rampage > 0:
            self.rampage = max(0.0, self.rampage - dt)
            if self.rampage <= 0:
                self.chain = 0
                self.chain_left = 0.0
                events.append(("rampage_end",))
        elif self.chain:
            self.chain_left -= dt
            if self.chain_left <= 0 or st.ship_down:
                events.append(("chain_break", self.chain))
                self.chain = 0
                self.chain_left = 0.0
        self._apply()

    def start_rampage(self, events: list) -> None:
        r = ECON["rampage"]
        g = self.game
        payout = int(round(float(r["payout"]) * self.tuning.kill_pay))
        g.credits += payout
        self.earned["payouts"] += payout
        self.rampage = float(r["seconds"])
        self.rampages += 1
        st = g.stage
        events.append(("rampage", payout, st.ship.x, st.ship.y))

    def _apply(self) -> None:
        """Put the rampage into effect (or take it off)."""
        r = ECON["rampage"]
        on = self.rampage > 0
        g = self.game
        g.stage.rage = float(r["damage"]) if on else 1.0
        g.gear.rage = float(r["speed"]) if on else 1.0
        g.stage.heal_rate = float(r["healing"]) if on else 1.0

    def window_share(self) -> float:
        """How much of the chain's window is left (0 to 1), or of the rampage while one is on."""
        if self.rampage > 0:
            return self.rampage / float(ECON["rampage"]["seconds"])
        return max(0.0, self.chain_left / float(ECON["chain"]["window"]))

    def stop(self) -> None:
        """You went down: the chain and any rampage end."""
        self.rampage = 0.0
        self.chain = 0
        self.chain_left = 0.0
        self._apply()
