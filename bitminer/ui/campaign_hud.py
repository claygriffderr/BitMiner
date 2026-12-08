"""The HUD for Secure the Base:

- Lower right: the ship console (`campaign_console.py`): only the weapons you own, shield (NONE
  until you buy one), hull and armor, the drills you carry and your downs. Hidden while the
  station screen is open.
- Top: kills and enemies out on the left; the wave, then either how much of it is left and the share
  the next one waits for ("64% LEFT  NEXT AT 10%") or the time to the next launch, and whether the
  enemy knows where you are (HIDDEN or SPOTTED) in the middle; ore carried and credits on the right.
  From three waves before a massive wave, "MASSIVE WAVE IN 3" (then 2, then 1) blinks under the alerts.
- Alerts under the top bar: a wave on its way, being spotted or lost, drills set, hit, lost, floating
  free or picked up, sentries placed, mounted, hit or lost, asteroids crumbling, ore sold, the lasso
  and the collector ring, and things bought or upgraded.
- Screen edges: arrows toward close enemies, a constant dim arrow toward home base and your collector
  ring, a cyan one toward each drill floating free, and for each of your drills an arrow with a tiny
  copy of its gold bar and its health (pink while under attack).
- Bottom centre: a prompt when you can press E for the station, F to set a drill, R to place or mount
  a sentry you carry, Q to tow or let go of an asteroid, or T to place the ring.
- In the world: a gold "+3" rises from each enemy you destroy, the credits it paid, and "+40 CR" from
  the ring's collector node each time a drill in it sells.
- Top centre, under the alerts (sprint 14): the kill chain counter while a chain is going (its kills,
  its multiplier and a bar that drains between kills). At the chain cap it turns orange-red and
  counts the rampage down, "RAMPAGE" flashes up with the payout, and the screen's edges burn
  orange-red until the rampage ends.
"""

from __future__ import annotations

import math

import arcade

from art import hud
from art import tree as T

from ..combat.haul import Haul
from ..combat.specs import DRILLS
from ..graphics.textures import GameTextures, tex
from .campaign_console import CampaignConsole
from .combat_hud import ALERT_SHOW, ARROW_STEPS, VIEW_H, VIEW_W, CombatHud, clock_text
from .text import text_width

# N (call the next wave), M (skip to the massive wave) and Tab (tuning) still work; there's no room left on the line for them.
HELP = [("WASD", " FLY  "), ("CLICK", " FIRE  "), ("1-4", " WEAPON  "), ("SHIFT", " BOOST  "), ("F", " DRILL  "),
        ("G", " MINES  "), ("R", " SENTRY  "), ("E", " STATION  "), ("P", " PAUSE  "), ("ESC", " MENU")]
ALERT_COLOR = {"drill_set": "ore_hi", "unload": "ore_hi", "crumble": "ore", "lost": "alien_green_hi",
               "bought": "ion_hi", "notice": "hud_text", "sentry_set": "ion_hi", "ring_set": "ion_hi",
               "ring_caught": "ion_hi", "drill_back": "ion_hi", "lasso": "hud_text",
               "ring_none": "hud_text", "rampage": "rage_hi", "rampage_end": "hud_text",
               "drill_moved": "ion_hi"}   # the rest are warnings, in pink
MARK_ALPHA = 0.5          # your drills and base: constant, dim
HIT_SHOW = 1.5            # seconds a drill's arrow stays pink after a hit
EDGE = (10, VIEW_W - 10, 22, VIEW_H - 28)      # left, right, bottom, top: where edge arrows sit
MARKER_STEPS = 10         # a drill marker's gauges are drawn in this many steps
POP_TIME = 1.1            # seconds a kill's "+3" stays up
POP_RISE = 14             # game pixels it floats up in that time
POP_MAX = 12              # at most this many at once (the oldest make way)
BOUGHT = {"drill": "DRILL", "repair": "HULL PATCHED", "mine": "MINE", "ring": "COLLECTOR RING",
          "sentry_auto": "AUTO SENTRY", "sentry_sniper": "SNIPER SENTRY", "sentry_missile": "MISSILE SENTRY"}
CHAIN_TOP = 44            # the chain counter sits this far under the top of the screen
EDGE_FRAMES = 8           # pulse frames of the rampage's burning edges
BANNER_TIME = 1.6         # seconds "RAMPAGE" stays up
SENTRY_NAME = {"auto": "AUTO", "sniper": "SNIPER", "missile": "MISSILE"}
NO_ROOM = {"ROCK": "NO ROOM FOR A SENTRY: TOO CLOSE TO AN ASTEROID",
           "CROWDED": "NO ROOM FOR A SENTRY: TOO CLOSE TO SOMETHING ELSE",
           "MAX": "THAT'S AS MANY SENTRIES AS YOU CAN HAVE OUT"}
RING_ROOM = {"ROCK": "NO ROOM FOR THE RING: ASTEROIDS IN THE WAY",
             "BASE": "NO ROOM FOR THE RING: TOO CLOSE TO HOME BASE",
             "CROWDED": "NO ROOM FOR THE RING: SOMETHING IN THE WAY",
             "ENEMY": "NO ROOM FOR THE RING: ENEMIES IN THE WAY"}
HIT_ALERTS = {"drill": "DRILL UNDER ATTACK", "sentry": "SENTRY UNDER ATTACK", "ring": "RING UNDER ATTACK"}
LOST_ALERTS = {"drill": "DRILL DESTROYED", "sentry": "SENTRY DESTROYED", "ring": "COLLECTOR RING DESTROYED"}


class CampaignHud(CombatHud):
    def __init__(self, textures: GameTextures):
        self.marks = arcade.SpriteList()
        self._marker_tex: dict = {}
        super().__init__(textures)
        self.fps.set(y=VIEW_H - 32)            # under the ore and credits plate
        self.prompt = self.text.label("", VIEW_W // 2, 34, "ore_hi", "center", shadow="console_black")
        self._alert_kind = ""
        self._drill_hit_t = 99.0
        self.station_open = False
        self.pops: list = []          # [x, y, label, age] for each kill's credits, in world space

    # ------------------------------------------------------------ building

    def _build_console(self) -> None:
        self.console = CampaignConsole(self.textures, VIEW_W - 6, 6)

    def _build_help(self, help_line=None) -> None:
        super()._build_help(HELP)

    def _build_top(self) -> None:
        super()._build_top()
        self.wave.set("")
        self.state = self.text.label("", 0, VIEW_H - 6 - 11, "alien_green_hi")
        # The massive wave warning, under the alert line.
        self.massive = self.text.label("", VIEW_W // 2, VIEW_H - 64 - 11, "danger_pink_hi", "center",
                                       shadow="console_black")
        # The kill chain, the rampage banner and its burning screen edges.
        self.chain = arcade.Sprite(tex(T.chain_counter(0), "chain_0"))
        self.chain.center_x = VIEW_W // 2
        self.chain.center_y = VIEW_H - CHAIN_TOP - 8
        self.chain.visible = False
        self.sprites.append(self.chain)
        self._chain_key = None
        self.edges = arcade.SpriteList()
        self.edge = arcade.Sprite(tex(T.rage_edges(VIEW_W, VIEW_H, 1.0, 0), "rage_edges_0"))
        self.edge.center_x, self.edge.center_y = VIEW_W / 2, VIEW_H / 2
        self.edge.visible = False
        self.edges.append(self.edge)
        self._edge_tex = {}
        b = T.banner("RAMPAGE", "rage", 2)
        self.banner = arcade.Sprite(tex(b, "rampage_banner"))
        self.banner.center_x, self.banner.center_y = VIEW_W / 2, VIEW_H / 2 + 60
        self.banner.visible = False
        self.edges.append(self.banner)
        self._banner_t = 99.0
        # Ore and credits, top right.
        self._sprite(hud.panel(122, 15), "top_right", VIEW_W - 6 - 122, VIEW_H - 6 - 15)
        y = VIEW_H - 6 - 11
        left = VIEW_W - 6 - 122 + 5
        self.text.label("ORE", left, y, "hud_dim")
        self.ore = self.text.label("0", left + text_width("ORE") + 5, y, "ore")
        self.text.label("CR", left + 70, y, "hud_dim")
        self.credits = self.text.label("0", left + 70 + text_width("CR") + 5, y, "ore_hi")

    # ------------------------------------------------------------ each frame

    def update(self, dt: float, game) -> None:
        """Show the state of `game`, a Campaign."""
        self.station_open = game.station_open
        self.console.show(not game.station_open)
        self.console.update(game)
        self._update_top(dt, game)
        self._update_chain(dt, game)
        self._update_centre(game)
        self.prompt.set(self._prompt(game))

    def _update_chain(self, dt: float, game) -> None:
        eco = game.economy
        t = game.stage.time
        frame = int(t * 8)
        raging = eco.rampage > 0
        show = (eco.chain > 0 or raging) and not game.station_open
        self.chain.visible = show
        if show:
            share = round(eco.window_share(), 2)
            key = (eco.chain, share, raging, frame % 4 if raging or eco.chain >= eco.cap_kills else 0)
            if key != self._chain_key:
                self._chain_key = key
                img = T.chain_counter(eco.chain, share, frame, rage=share if raging else None)
                self.chain.texture = tex(img, f"chain_{'_'.join(str(v) for v in key)}")
        # The edges burn while it lasts and fade out over its last second.
        strength = 0.0 if not raging else min(1.0, eco.rampage)
        self.edge.visible = strength > 0 and not game.station_open
        if self.edge.visible:
            k = (frame % EDGE_FRAMES, round(strength * 4) / 4)
            texture = self._edge_tex.get(k)
            if texture is None:
                texture = self._edge_tex[k] = tex(T.rage_edges(VIEW_W, VIEW_H, k[1], k[0]), f"rage_edges_{k[0]}_{k[1]}")
            self.edge.texture = texture
        self._banner_t += dt
        self.banner.visible = self._banner_t < BANNER_TIME and (self._banner_t < 1.0 or int(self._banner_t * 8) % 2 == 0)

    @staticmethod
    def _prompt(game) -> str:
        if game.station_open:
            return ""
        st = game.stage
        haul = game.haul
        if haul.placing:
            return RING_ROOM.get(haul.room, "LET GO OF T TO PLACE THE RING HERE")
        d = game.defenses
        ship = st.ship
        sentry = ""
        if d.carried and not st.ship_down:
            gun, tier = d.carried[0]
            if haul.ring_inside() and haul.free_mount():
                sentry = f"R  MOUNT YOUR {SENTRY_NAME[gun]} SENTRY T{tier} ON THE RING"
            elif not d.sentry_room(ship.x, ship.y):
                sentry = f"R  PLACE YOUR {SENTRY_NAME[gun]} SENTRY T{tier} HERE"
        if game.near_station():
            return "E  OPEN THE STATION" + ("     R  PLACE A SENTRY" if sentry else "")
        if game.drillable() is not None and haul.rock < 0:
            if game.drills_carried > 0:
                return f"F  SET A DRILL HERE   {game.drills_carried} LEFT"
            return "NO DRILLS LEFT: BUY MORE AT THE STATION"
        if sentry:
            return sentry
        if haul.rock >= 0:
            return "Q  LET GO"
        target = haul.target()
        if target is not None:
            i, ok = target
            if ok:
                return "Q  TOW THIS ASTEROID"
            need = haul.level_for(int(st.field.size[i])) or haul.max_level()
            return f"TOO BIG FOR YOUR LASSO: NEEDS THE {haul.level_name(need)}"
        if haul.rings_carried > 0 and not st.ship_down:
            return "HOLD T  PLACE YOUR COLLECTOR RING"
        return ""

    def _update_top(self, dt: float, game) -> None:
        st = game.stage
        self.kills.set(str(game.kills))
        self.alive.set(str(game.enemies_out()))
        self.ore.set(f"{int(game.cargo)}/{int(DRILLS['cargo'])}")
        self.credits.set(str(game.credits))
        fleet = game.fleet
        wave_txt = f"WAVE {fleet.number}" if fleet.number else "GET READY"
        known = game.hunt.known
        state_txt = "SPOTTED" if known else "HIDDEN"
        if fleet.gate == "wave":
            # Waiting for the wave out now to thin out: how much is left, and the share the next waits for.
            next_txt = f"{int(math.ceil(fleet.strength * 100 - 1e-6))}% LEFT  NEXT AT {int(round(fleet.next_at() * 100))}%"
        elif fleet.gate == "cap":
            next_txt = "NEXT HELD"
        else:
            next_txt = f"NEXT {clock_text(fleet.next_in or 0.0)}"
        mid_w = text_width(wave_txt) + text_width(next_txt) + text_width(state_txt) + 32
        self._plate("mid", mid_w, "top_mid", VIEW_H - 6 - 15)
        left = (VIEW_W - mid_w) // 2
        self.wave.set(wave_txt, x=left + 6)
        self.next_wave.set(next_txt, color="hud_dim", x=left + 16 + text_width(wave_txt))
        self.state.set(state_txt, color="danger_pink_hi" if known else "alien_green_hi",
                       x=left + 26 + text_width(wave_txt) + text_width(next_txt))
        warn = fleet.warning
        if fleet.parts:
            self.massive.set(f"MASSIVE WAVE: {len(fleet.parts)} MORE GROUPS TO COME")
        elif warn is not None:
            self.massive.set(f"MASSIVE WAVE IN {warn}")
        else:
            self.massive.set("")
        self.massive.visible = int(st.time * 2) % 4 != 3

        self._drill_hit_t += dt
        for ev in st.events:
            kind = ev[0]
            text = None
            if kind == "wave":
                text = f"WAVE {ev[1]} ON ITS WAY: {ev[2]}"
                if len(ev) > 3:
                    text += f" ({ev[3]} SHIPS)"
            elif kind == "wave_part":
                text = f"MASSIVE WAVE: GROUP {ev[2]} OF {ev[3]} LAUNCHED"
            elif kind == "spotted":
                text = "SPOTTED: THEY ALL KNOW WHERE YOU ARE"
            elif kind == "lost":
                text = "THEY LOST YOU"
            elif kind == "drill_set":
                text = "DRILL SET"
            elif kind == "struct_hit" and ev[1] in HIT_ALERTS:
                what = ev[1] + "_hit"
                if self._drill_hit_t > ALERT_SHOW or self._alert_kind != what:
                    text = HIT_ALERTS[ev[1]]
                    kind = what
                self._drill_hit_t = 0.0
            elif kind == "struct_lost" and ev[1] in LOST_ALERTS:
                text = LOST_ALERTS[ev[1]]
            elif kind == "sentry_set":
                where = "MOUNTED ON THE RING" if len(ev) > 4 and ev[4] == "ring" else "PLACED"
                text = f"{SENTRY_NAME[ev[1]]} SENTRY LV{ev[2]} {where}"
            elif kind == "no_room":
                text = RING_ROOM.get(ev[2], "NO ROOM HERE") if ev[1] == "ring" else NO_ROOM.get(ev[2], "NO ROOM HERE")
            elif kind == "crumble":
                text = "ASTEROID WORKED OUT: ITS DRILLS FLOAT FREE"
            elif kind == "drill_back":
                text = "DRILL PICKED UP"
            elif kind == "lasso":
                text = {"none": "BUY THE LASSO ON THE TREE'S BASE PAGE", "nothing": "NOTHING IN REACH TO TOW"}.get(ev[1])
                if ev[1] == "heavy":
                    text = f"TOO BIG FOR YOUR LASSO: NEEDS THE {Haul.level_name(ev[2])}"
            elif kind == "ring_none":
                text = "YOUR RING IS ALREADY OUT" if ev[1] == "placed" else "THE COLLECTOR RING IS ON THE TREE'S BASE PAGE"
            elif kind == "ring_set":
                text = "COLLECTOR RING PLACED: TOW ASTEROIDS IN"
            elif kind == "ring_caught":
                text = "ASTEROID CAUGHT IN THE RING"
            elif kind == "ring_sale":
                self._pop(ev[2], ev[3], ev[1], " CR")
            elif kind == "unload":
                text = f"SOLD {int(round(ev[1]))} ORE  +{ev[2]} CR"
            elif kind == "bought":
                text = self._bought(ev)
            elif kind == "rampage":
                text = f"RAMPAGE: DOUBLE SPEED, DAMAGE AND SHIELD FOR 10 S  +{ev[1]:,} CR"
                kind = "rampage"
                self._banner_t = 0.0
                self._pop(ev[2], ev[3], ev[1], " CR")
            elif kind == "rampage_end":
                text = "RAMPAGE OVER"
            elif kind == "drill_moved":
                text = "THE RING MOVED A DRILL TO A FRESH ASTEROID"
            elif kind == "empty" and ev[1] == "missile":
                text = "MISSILES RELOADING"
            elif kind == "empty" and ev[1] == "laser":
                text = "LASER RECHARGING"
            elif kind == "bounty":
                self._pop(ev[3], ev[4], ev[2])
            if text is not None:
                self._show_alert(text, kind)
        self._alert_t += dt
        show = self._alert_t < ALERT_SHOW
        self.alert.visible = show and int(self._alert_t * 4) % 4 != 3
        if show:
            self._plate("alert_back", text_width(self.alert.text) + 12, "alert", VIEW_H - 25 - 15, "console_black")
        if self.alert_back is not None:
            self.alert_back.visible = show

    @staticmethod
    def _bought(ev) -> str:
        from ..combat.tree import BRANCHES
        key = ev[1]
        if key in BRANCHES and len(ev) > 3:
            node = BRANCHES[key]["nodes"][ev[3] - 1]
            title = node.get("title", node["name"])
            if node.get("ring"):
                return f"BOUGHT: {title}. HOLD T TO PLACE IT"
            if node.get("lasso") == 1:
                return f"BOUGHT: {title}. PRESS Q BY AN ASTEROID TO TOW IT"
            if node.get("unlock"):
                return f"UNLOCKED: {title}. BUILD THEM ON THE BASE PAGE"
            if node.get("signature") == "laser":
                return "BOUGHT: LASER. PRESS 4, HOLD FIRE TO CHARGE"
            if key == "sniper" and ev[3] == 1:
                return "BOUGHT: SNIPER. PRESS 2"
            return f"BOUGHT: {title}"
        name = BOUGHT.get(key, key.upper())
        if key == "repair":
            return name
        if key.startswith("sentry_"):
            return f"BOUGHT: {name}. PRESS R TO PLACE IT"
        if key == "mine":
            return "BOUGHT: MINE. HOLD G TO LAY IT"
        if key == "ring":
            return "BOUGHT: NEW COLLECTOR RING. HOLD T TO PLACE IT"
        return f"BOUGHT: {name}"

    def _pop(self, x: float, y: float, amount: int, unit: str = "") -> None:
        if len(self.pops) >= POP_MAX:
            old = self.pops.pop(0)
            old[2].set("")
        self.pops.append([x, y, self.text.label(f"+{amount}{unit}", 0, 0, "ore_hi", "center", shadow="console_black"),
                          0.0])

    def place_pops(self, dt: float, centre: tuple[float, float]) -> None:
        """Float each kill's credits up from where it died. `centre` is the view centre in the world."""
        cx, cy = centre
        keep = []
        for p in self.pops:
            x, y, label, age = p
            age += dt
            if age >= POP_TIME:
                label.set("")
                continue
            p[3] = age
            k = age / POP_TIME
            alpha = 255 if k < 0.6 else int(255 * (1 - k) / 0.4)
            label.set(x=int(x - cx + VIEW_W / 2), y=int(y - cy + VIEW_H / 2 + 8 + POP_RISE * k), alpha=alpha)
            keep.append(p)
        self.pops = keep

    def _show_alert(self, text: str, kind: str) -> None:
        self._alert_t = 0.0
        self._alert_kind = kind
        self.alert.set(text, color=ALERT_COLOR.get(kind, "danger_pink_hi"))

    def notice(self, text: str) -> None:
        """Put a message up where the alerts go."""
        self._show_alert(text, "notice")

    def _update_centre(self, game) -> None:
        st = game.stage
        if st.ship_down:
            self.centre.set("SHIP DOWN")
            self.centre_sub.set(f"BACK AT BASE IN {max(0.0, game.respawn_in):.1f}")
        else:
            self.centre.set("")
            self.centre_sub.set("")

    # ------------------------------------------------------------ your drills and base

    def place_marks(self, marks: list) -> None:
        """`marks` is [(dx, dy, kind, thing)] from the view centre for your base, ring, drills and
        loose drills that are off screen. The base and ring get a dim arrow at the edge, a loose
        drill a cyan one, and a drill's has its gauges."""
        while len(self.marks) < len(marks):
            self.marks.append(arcade.Sprite(self._arrow(0, "hull_hi")))
        left, right, bottom, top = EDGE
        cx, cy = (left + right) / 2, (bottom + top) / 2
        for i, s in enumerate(self.marks):
            if i >= len(marks):
                s.visible = False
                continue
            dx, dy, kind, t = marks[i]
            a = math.atan2(dy, dx)
            step = int(round(a / math.tau * ARROW_STEPS)) % ARROW_STEPS
            k = min((right - cx) / abs(dx) if dx else 1e9, (top - cy) / abs(dy) if dy else 1e9)
            ax, ay = int(cx + dx * k), int(cy + dy * k)
            hit = kind == "drill" and t.since_hit < HIT_SHOW
            if kind == "drill":
                s.texture = self._marker(step, t, hit)
                # The gauges sit to the right of the arrow; keep them on screen at the right edge.
                w = s.texture.width
                arrow_w = w - 20
                left_x = ax - arrow_w // 2 if ax < cx + 40 else ax - w + arrow_w // 2
                s.center_x, s.center_y = left_x + w / 2, ay + 0.5
            else:
                s.texture = self._arrow(step, "ion_hi" if kind == "loose" else "hull_hi")
                s.center_x, s.center_y = ax + 0.5, ay + 0.5
            s.alpha = int(255 * (0.95 if hit and int(t.since_hit * 6) % 2 == 0
                                 else (0.75 if kind in ("drill", "loose") else MARK_ALPHA)))
            s.visible = True

    def _marker(self, step: int, d, hit: bool) -> arcade.Texture:
        health = round(d.health / max(1.0, d.max_health) * MARKER_STEPS)
        fill = round(d.hold / max(1.0, d.hold_max) * MARKER_STEPS)
        key = (step, health, fill, hit)
        t = self._marker_tex.get(key)
        if t is None:
            angle = -360.0 * step / ARROW_STEPS
            img = hud.drill_marker(angle, health / MARKER_STEPS, fill / MARKER_STEPS, hit)
            t = self._marker_tex[key] = tex(img, "drill_marker_" + "_".join(str(v) for v in key))
        return t

    # ------------------------------------------------------------ drawing

    def draw(self) -> None:
        self.edges.draw(pixelated=True)
        self.marks.draw(pixelated=True)
        self.arrows.draw(pixelated=True)
        self.sprites.draw(pixelated=True)
        self.console.draw()
        self.text.draw()
