"""The station: the upgrade tree's nodes and what they do, units, kill pay, chains and the rampage,
limited missiles and the laser's charge-up."""

import pytest

from bitminer.combat.arsenal import Arsenal
from bitminer.combat.campaign import Campaign
from bitminer.combat.economy import ECON
from bitminer.combat.sandbox import Sandbox
from bitminer.combat.shop import SENTRY_ITEMS, SUPPLY, Shop
from bitminer.combat.specs import SHOP, THREAT, TREE, WEAPONS
from bitminer.combat.stage import Stage
from bitminer.combat.tree import BRANCHES, nodes
from bitminer.flight import Controls, angle_to
from bitminer.settings import Tuning

DT = 1 / 60


class Quiet:
    def burst(self, *a, **k):
        pass

    def emit(self, *a, **k):
        pass


def campaign() -> Campaign:
    return Campaign(Quiet(), Quiet(), Tuning(), scale=3)


def node_price(branch: str, i: int) -> int:
    return int(nodes(branch)[i]["price"])


def buy_all(game, branch: str, n: int) -> None:
    game.credits += sum(node_price(branch, i) for i in range(game.tree.level(branch), n))
    for _ in range(n - game.tree.level(branch)):
        assert game.shop.buy(branch)


# ------------------------------------------------------------ the tree


def test_you_cant_buy_a_node_you_cant_afford():
    game = campaign()
    game.credits = node_price("sniper", 0) - 1
    assert not game.shop.buy("sniper")
    assert game.credits == node_price("sniper", 0) - 1 and "sniper" not in game.arsenal.owned
    assert game.tree.level("sniper") == 0


def test_the_first_sniper_node_puts_the_gun_in_your_hands():
    game = campaign()
    game.credits = node_price("sniper", 0)
    assert game.shop.buy("sniper")
    assert game.arsenal.owned == ["auto", "sniper"] and game.credits == 0
    assert game.tree.state("sniper", 0).state == "owned" and game.tree.state("sniper", 1).state == "next"
    assert game.tree.state("sniper", 2).state == "locked"


def test_sniper_nodes_raise_its_damage_and_every_ship_gun_with_the_bonus():
    game = campaign()
    st = game.stage
    buy_all(game, "sniper", 3)
    assert st.damage_mult["sniper"] == pytest.approx(nodes("sniper")[2]["damage"])
    assert st.sniper_pierce == nodes("sniper")[2]["pierce"]
    assert st.player_power == pytest.approx(1.35)          # +5%, +10%, +20% stack


def test_the_missiles_signature_gives_unlimited_missiles_and_the_laser_its_gun():
    game = campaign()
    buy_all(game, "sniper", 5)
    assert {"missile", "laser"} <= set(game.arsenal.owned)
    assert game.stage.missiles_total is None and game.stage.missile_ready
    assert game.tree.next_price("sniper") is None and not game.shop.buy("sniper")


def test_coming_soon_signatures_cant_be_bought():
    game = campaign()
    buy_all(game, "auto", 3)
    game.credits = 100_000
    assert game.tree.state("auto", 3).state == "soon"
    assert not game.shop.buy("auto") and game.credits == 100_000


def test_auto_cannon_nodes_raise_its_fire_rate_and_kill_pay():
    game = campaign()
    rate = game.arsenal.rate("auto")
    buy_all(game, "auto", 2)
    assert game.arsenal.rate("auto") == pytest.approx(nodes("auto")[1]["fire_rate"])
    assert game.arsenal.rate("auto") > rate
    assert game.tree.bonus("kill_credits") == pytest.approx(0.15)


def test_hull_nodes_grow_the_hull_whole_and_block_more_of_each_hit():
    game = campaign()
    st = game.stage
    assert st.armor_block == pytest.approx(TREE["start_block"])
    st.hull = st.hull_max - 10
    buy_all(game, "hull", 1)
    assert st.hull_max == nodes("hull")[0]["hull"] and st.hull == st.hull_max - 10
    assert st.armor_block == pytest.approx(0.4)
    buy_all(game, "hull", 3)
    assert st.hull_max == 220 and st.armor_block == pytest.approx(0.8)


def test_a_shield_node_comes_fully_charged_and_its_bonus_starts_the_recharge_sooner():
    game = campaign()
    st = game.stage
    assert st.shield_max == 0
    buy_all(game, "shield", 2)
    assert st.shield == st.shield_max == nodes("shield")[1]["strength"]
    assert st.shield_delay == pytest.approx(nodes("shield")[1]["delay"] * (1 - 0.15))


def test_the_boost_branch_lets_you_boost_harder():
    game = campaign()
    assert not game.gear.step_boost(DT, True)
    buy_all(game, "boost", 2)
    assert game.gear.step_boost(DT, True)
    t = game.tuning
    assert game.gear.flight(t).top_speed == pytest.approx(t.top_speed * 1.4)


def test_the_tree_prices_slider_scales_every_node():
    game = campaign()
    game.tuning.tree_prices = 0.5
    assert game.tree.next_price("hull") == node_price("hull", 0) // 2
    game.credits = node_price("hull", 0) // 2
    assert game.shop.buy("hull") and game.credits == 0


def test_purchases_show_up_in_the_next_steps_events():
    game = campaign()
    game.credits = 1000
    game.shop.buy("sniper")
    events = game.step(DT, Controls(), False, None)
    assert ("bought", "sniper", node_price("sniper", 0), 1) in events


# ------------------------------------------------------------ units


def test_drills_cost_more_for_every_one_you_own_and_never_run_out():
    game = campaign()
    item = SHOP["items"]["drill"]
    owned = game.shop.drills_owned()
    assert game.shop.offer("drill").price == item["price"] + item["step"] * owned
    game.credits = 100_000
    for _ in range(12):
        assert game.shop.buy("drill")
    assert game.shop.offer("drill").price == item["price"] + item["step"] * (owned + 12)


def test_no_free_drill_when_you_are_broke():
    game = campaign()
    game.drills_carried = 0
    game.credits = 20
    assert game.shop.offer("drill").price == SHOP["items"]["drill"]["price"]
    assert not game.shop.buy("drill") and game.drills_carried == 0 and game.credits == 20


def test_mines_up_to_the_most_you_can_carry():
    game = campaign()
    game.credits = 100_000
    while game.shop.can_buy("mine"):
        game.shop.buy("mine")
    assert game.defenses.mines_carried == SHOP["items"]["mine"]["max"]
    assert game.shop.offer("mine").blocked == "FULL"


def test_health_patches_half_your_hull_and_only_when_hurt():
    game = campaign()
    st = game.stage
    game.credits = 1000
    assert game.shop.offer("repair").blocked == "FULL"
    st.hull = st.hull_max * 0.2
    assert game.shop.buy("repair")
    assert st.hull == pytest.approx(st.hull_max * (0.2 + SHOP["items"]["repair"]["restores"]))
    st.hull = st.hull_max * 0.9
    game.shop.buy("repair")
    assert st.hull == pytest.approx(st.hull_max)


def test_sentries_wait_for_the_sentry_branch_and_the_laser_sentry_comes_later():
    game = campaign()
    game.credits = 100_000
    assert game.shop.offer("sentry_auto").blocked == "LOCKED" and not game.shop.buy("sentry_auto")
    assert game.shop.offer("sentry_laser").blocked == "SOON"
    game.shop.buy("sentry")
    assert game.shop.buy("sentry_auto") and game.defenses.carried[-1] == ("auto", 1)
    assert game.shop.offer("sentry_sniper").blocked == "LOCKED"
    game.shop.buy("sentry")
    assert game.shop.offer("sentry_sniper").blocked == ""
    assert game.defenses.level == 2 and game.defenses.carried[-1] == ("auto", 2)


def test_the_ring_unit_waits_for_the_tree_and_only_replaces_a_lost_ring():
    game = campaign()
    game.credits = 100_000
    assert game.shop.offer("ring").blocked == "LOCKED"
    buy_all(game, "mining", 3)
    assert game.haul.rings_carried == 1 and game.shop.offer("ring").blocked == "OWNED"
    game.haul.rings_carried = 0
    assert game.shop.buy("ring") and game.haul.rings_carried == 1


def test_every_unit_and_branch_has_an_offer():
    game = campaign()
    for key in SUPPLY + SENTRY_ITEMS:
        assert isinstance(game.shop.offer(key).blocked, str)
    for branch in BRANCHES:
        assert game.tree.next_price(branch) == node_price(branch, 0)
    assert Shop.item("drill")["price"] == SHOP["items"]["drill"]["price"]


# ------------------------------------------------------------ kill pay, chains and the rampage


def kill(game, kind="infantry", source="auto") -> list:
    events = [("kill", kind, source, 1.0, 0.0, 0.0)]
    game.economy.step(DT, events)
    return events


def test_kill_pay_follows_threat_and_grows_with_the_waves():
    game = campaign()
    p = ECON["kill_pay"]
    assert game.economy.base_pay("tank") == pytest.approx(THREAT["tank"] * p["per_threat"])
    game.fleet.launched = 15
    assert game.economy.base_pay("tank") == pytest.approx(THREAT["tank"] * p["per_threat"] * 2)


@pytest.mark.parametrize("kind", ["infantry", "rapid", "guard", "tank"])
def test_each_kill_pays_credits_the_moment_it_goes_down(kind):
    game = campaign()
    st = game.stage
    pay = game.economy.pay(kind, False)
    st.ship.x += 1500                  # out in open space, clear of the station
    e = st.spawn(kind, st.ship.x + 120, st.ship.y, warp=False)
    e.health = 1.0
    game.arsenal.own("sniper")
    game.arsenal.select("sniper")
    events = []
    for _ in range(round(1.5 / DT)):
        aim = angle_to(e.x - st.ship.x, e.y - st.ship.y)
        events += game.step(DT, Controls(aim=aim), True, (e.x, e.y))
        if game.kills:
            break
    assert game.kills == 1 and game.credits == pay > 0
    assert any(ev[:3] == ("bounty", kind, pay) for ev in events)


def test_the_kill_pay_slider_and_auto_cannon_bonus_raise_what_kills_pay():
    game = campaign()
    base = game.economy.pay("guard", False)
    game.tuning.kill_pay = 2.0
    assert game.economy.pay("guard", False) == pytest.approx(base * 2, abs=1)
    game.tuning.kill_pay = 1.0
    buy_all(game, "auto", 3)
    assert game.economy.pay("guard", False) == pytest.approx(base * 1.35, abs=1)


def test_a_chain_pays_more_from_the_fifth_kill_and_breaks_after_its_window():
    game = campaign()
    eco = game.economy
    for _ in range(4):
        kill(game)
    assert eco.chain == 4 and eco.multiplier() == 1.0
    kill(game)
    assert eco.multiplier() > 1.0
    events = []
    for _ in range(round((ECON["chain"]["window"] + 0.1) / DT)):
        eco.step(DT, events)
    assert eco.chain == 0 and ("chain_break", 5) in events


def test_sentry_kills_pay_but_dont_chain():
    game = campaign()
    events = kill(game, source="sentry_auto")
    assert game.economy.chain == 0 and events[-1][0] == "bounty" and game.credits > 0


def test_the_chain_cap_pays_out_and_starts_a_rampage_that_doubles_you():
    game = campaign()
    game.tuning.chain_cap = 10
    eco = game.economy
    events = []
    for _ in range(10):
        events += kill(game)
    assert eco.rampage == pytest.approx(ECON["rampage"]["seconds"], abs=2 * DT) and eco.multiplier() == ECON["chain"]["cap"]
    assert any(ev[0] == "rampage" and ev[1] == ECON["rampage"]["payout"] for ev in events)
    assert game.stage.rage == 2.0 and game.gear.rage == 2.0 and game.stage.heal_rate == 2.0
    t = game.tuning
    assert game.gear.flight(t).top_speed == pytest.approx(t.top_speed * 2)
    events = []
    for _ in range(round((ECON["rampage"]["seconds"] + 0.1) / DT)):
        eco.step(DT, events)
    assert ("rampage_end",) in events and eco.chain == 0 and game.stage.rage == 1.0


def test_going_down_ends_the_rampage():
    game = campaign()
    game.tuning.chain_cap = 10
    for _ in range(10):
        kill(game)
    game.economy.stop()
    assert game.economy.rampage == 0 and game.stage.rage == 1.0 and game.gear.rage == 1.0


def test_the_station_pauses_the_game():
    game = campaign()
    st = game.stage
    st.ship.x, st.ship.y = game.base.x, game.base.y - 60
    st.ship.vx = 100.0
    assert game.open_station() and st.ship.vx == 0
    x, t = st.ship.x, game.time
    for _ in range(30):
        game.step(DT, Controls(forward=True), True, None)
    assert st.ship.x == x and game.time == t and not st.shots


# ------------------------------------------------------------ missiles you carry


def test_limited_missiles_run_out_and_reload_from_what_you_carry():
    st = Stage(Quiet(), Quiet())
    st.set_missiles(8)
    assert st.missiles_loaded == 6 and st.missile_stock == 2
    fired = 0
    for _ in range(round(12 / DT)):
        if st.missile_ready:
            st.fire_missile(None)
            fired += 1
        st.step(DT)
    assert fired == 8 and st.missiles_total == 0 and not st.missile_ready


def test_the_sandbox_never_runs_out_of_missiles():
    st = Stage(Quiet(), Quiet())
    assert st.missiles_total is None
    for _ in range(3):
        st.fire_missile(None)
        st.missile_wait = 0
    st.missile_idle = 99
    st.step(DT)
    assert st.missiles_loaded == int(WEAPONS["missile"]["salvo"])


def test_firing_with_no_missiles_says_so():
    game = campaign()
    game.arsenal.own("missile")
    game.arsenal.select("missile")
    events = game.step(DT, Controls(), True, None)
    events += game.step(DT, Controls(), True, None)
    assert ("empty", "missile") in events


# ------------------------------------------------------------ the laser's charge-up


def laser_game() -> Campaign:
    game = campaign()
    game.arsenal.own("laser")
    game.arsenal.select("laser")
    game.stage.ship.x += 1500          # out in open space, clear of the station
    return game


def test_the_laser_fires_after_a_two_second_charge():
    game = laser_game()
    charge = float(WEAPONS["laser"]["charge_time"])
    events = []
    for _ in range(round((charge - 0.2) / DT)):
        events += game.step(DT, Controls(), True, None)
    assert ("charge", "laser") in events and not any(ev == ("fire", "laser") for ev in events)
    assert game.arsenal.charging and game.stage.charging > 0.8
    for _ in range(round(0.4 / DT)):
        events += game.step(DT, Controls(), True, None)
    assert ("fire", "laser") in events and not game.arsenal.charging
    assert game.arsenal.charges == game.arsenal.laser_max - 1
    beam = game.arsenal.beam
    assert beam.burst > 0 and beam.warmup == 0


def test_letting_go_early_cancels_without_using_a_charge():
    game = laser_game()
    events = []
    for _ in range(round(1.0 / DT)):
        events += game.step(DT, Controls(), True, None)
    events += game.step(DT, Controls(), False, None)
    assert ("cancel", "laser") in events and not game.arsenal.charging
    assert game.arsenal.charges == game.arsenal.laser_max
    assert game.stage.charge_cancel > 0 and not game.stage.beams


def test_your_ship_holds_still_but_can_turn_while_charging():
    game = laser_game()
    ship = game.stage.ship
    ship.vx, ship.vy = 120.0, 0.0
    game.step(DT, Controls(), True, None)
    for _ in range(round(1.5 / DT)):
        game.step(DT, Controls(forward=True, aim=90.0), True, None)
    assert abs(ship.vx) < 5 and abs(ship.vy) < 5
    assert abs(ship.angle - 90.0) < 5


def test_the_gallery_laser_fires_straight_away():
    st = Stage(Quiet(), Quiet())
    ars = Arsenal(st, unlimited_laser=True)
    ars.select("laser")
    ars.step(DT, True)
    assert st.beams and not ars.charging


def test_the_sandbox_laser_charges_too():
    sb = Sandbox(Quiet(), Quiet(), Tuning())
    sb.arsenal.select("laser")
    sb.step(DT, Controls(), True, None)
    assert sb.arsenal.charging


def test_you_can_only_pick_weapons_you_own():
    game = campaign()
    game.arsenal.select("laser")
    assert game.arsenal.weapon == "auto"
    game.arsenal.cycle(1)
    assert game.arsenal.weapon == "auto"
    game.arsenal.own("sniper")
    game.arsenal.cycle(1)
    assert game.arsenal.weapon == "sniper"
