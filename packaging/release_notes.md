Sprint 13: **playtest fixes** from Clay's first late-game run. Waves no longer pile up, tank missiles can't hang around, the collector ring is cheaper, there are two lassos instead of three, and the window looks right on laptops with display scaling.

**Download:** `BitMiner-PlaytestFixes-windows.zip` below. Unzip it anywhere (Desktop or Downloads is fine), open the `BitMiner` folder and double-click `BitMiner.exe`.

If Windows shows *"Windows protected your PC"*, click **More info**, then **Run anyway**. The game isn't signed with a publisher certificate yet, so Windows doesn't recognise it.

**What changed in this build:**
- **The next wave waits until the last one is nearly beaten.** The first wave still leaves at 1:00. After that, the next wave leaves the mothership once the wave out now is down to **10% of its strength**, so the two overlap a little (the new one still has to fly over) but you're never fighting two whole waves at once. Strength counts each ship by how dangerous it is, so a tank counts for 30 infantry: the next wave won't come while a tank of the last one is still out. The top of the screen shows it as **"64% LEFT  NEXT AT 10%"**. Two safety rules: waves never leave less than 20 seconds apart, and if you leave a wave alone for 4 minutes without destroying any of it, the next one comes anyway. (Ships that lose you and fly home also count as gone.)
- **Massive waves cool off once they're beaten**: when a massive wave is down to 10%, the next wave waits another 60 seconds, and the top of the screen counts that down.
- **Tank missiles have a fuse.** When a tank fires its next salvo, its missiles from the salvo before blow up within half a second, hit or miss. A tank's missile never lives longer than one salvo gap plus the fuse (6.5 seconds), even if the tank is destroyed.
- **Collector ring: 2,000** (was 4,000).
- **Two lassos instead of three.** The **small lasso** (1,200) tows every asteroid except the biggest ones; the **large lasso** (900 more) tows any. Together they cost the same 2,100 as the old three.
- **Fixed the window on laptops with display scaling** (Windows set to 125% or 150%). The picture was shifted, cut off at the left and smeared at the top and right edges. The game now draws in your screen's real pixels, so the window may look a little smaller than before but sharp; **F11** makes it full screen.
- **Two new sliders** in the tuning panel (Tab): **NEXT WAVE AT** (how much of the last wave must be left before the next leaves: 0% waits for every ship, 50% sends it at half) and **MISSILE FUSE** (how many seconds after a tank's next salvo its old missiles blow up). **WAVE GAP** now stretches the shortest gap between waves, the massive wave cool-off and the 4-minute leave-it-alone rule.

**Still to come (the next sprint, economy):** kill rewards, prices and what upgrade levels do.

**Menu:** Secure the Base is picked to start with. Use the mouse or the arrow keys and Enter. Esc goes back to the menu from anywhere.

**From sprint 12, waves:** each wave has a threat budget that grows with the wave number (infantry 1 point, rapid assault 1.5, guard 4, tank 30); tanks (800 health, 4 homing missiles every 6 seconds, slow self-repair, always with 2 guards and an infantry squad) arrive from wave 12; wave 30 and every 10th after it is a massive wave of 200 ships that leaves in five groups, with "MASSIVE WAVE IN 3" (then 2, then 1) before it. **M** skips the wave count to wave 26 and **N** sends the next wave now (testing shortcuts).

**From sprint 11, pacing foundations:** a big rock on the lasso tows the same on any monitor (the large lasso moves the largest rock with no boost, about 7 seconds for the first 1,000 pixels), and guns and sentries fire at exactly the rate their data says (the auto cannon a true 11 shots a second).

**From sprint 10, the lasso and the collector ring:**
- **Lasso** (Tools page; since sprint 13 the small lasso for 1,200, then the large for 900). Fly near an asteroid and brackets show the one you'd grab: bright if your lasso can tow it, grey (with the lasso you need) if it's too big. Press **Q** to grab it: a steady cyan beam holds it at a fixed distance behind your ship, so it can never hit you. Big rocks are heavy and slow you down. Press **Q** again to let go: the rock keeps its speed. A rock moving fast trails pale speed lines, and while it has them it hurts any enemy it hits (more for heavier, faster rocks) and comes off the hit slower, so one throw usually takes out one or two. Kills with rocks pay credits like any other.
- **Collector ring** (Tools page, 2,000 since sprint 13, one at a time). Hold **T** to see where it would go, centred on your ship: cyan when there's room, pink when asteroids are in the way. Let go of **T** to place it. Tow up to 4 asteroids inside and let go: the ring catches each one and holds it still. When a drill on a held rock fills up, its ore sells by itself: a gold spark flies to the nearest collector node and the credits pop up. You never have to fly the ore home.
- **Sentries on the ring:** press **R** inside the ring and the next sentry you carry goes on its next free mount (top, right, bottom, left). Mounted sentries have no health of their own: hits on them hurt the ring, and they break when the ring breaks. With all 4 mounts full, R places sentries the usual way.
- **Enemies raid the ring** like drills and sentries, but they can't fly into it: they're held at its outside edge (the ring sparks where they press on it) and shoot its band from there. You can't place the ring where an enemy is in the way. It has a health bar over its top mount. Repair it from its row at the station (300 for half its health). If it's destroyed, its sentries go with it, the asteroids and drills stay where they were, and you can buy a new one.
- **Drills aren't used up any more.** When a worked-out asteroid crumbles, its drills pop off and float away slowly, blinking cyan. Fly near one (within about 90 pixels) and it flies in to your ship and goes back in your hold, even if it was stuck under an asteroid. A cyan arrow at the screen edge points to each one.
- **Two new sliders** in the tuning panel (Tab): **TOW WEIGHT** (how heavy a towed rock feels; lower tows big rocks more easily) and **THROW POWER** (how hard thrown rocks hit; 0 makes them harmless).

**Keys in Secure the Base:** WASD fly, mouse aims, click fires, 1 to 4 pick the weapon, **Q** lasso (grab / let go), **T** collector ring (hold, then let go to place), **Shift** boost, **F** drill, **G** mines (hold), **R** sentry, **E** station, **=** test credits, N next wave, M skip to the massive wave, P pause, Backspace new game, Esc menu. Q and T aren't on the help line (it's full); the prompt at the bottom of the screen shows them when they apply.

**At the station:** 1, 2 and 3 pick the Ship, Weapons and Tools pages, W and S pick a row, A and D pick a sentry's tier, Enter buys, E or Esc closes it. The mouse works too.

**Everywhere:** Tab shows or hides the tuning panel, C toggles the CRT filter, F11 is full screen. Your tuning saves to `flight_tuning.json` next to `BitMiner.exe`. Each game is written to a `playdata` folder next to it, for the adaptive AI in a later sprint.

Every price and upgrade level (the lasso's levels and the ring's price and repair) is in `bitminer/data/shop.json`. How the lasso and ring behave (beam length, grab reach, throw damage and the speed it needs, ring health, how fast it pulls rocks in) is in the `haul` block of `bitminer/data/combat.json`, and how loose drills drift and how near you need to be to pick one up (`float_pickup`) is in its `drills` block. `keep_out` in the `haul` block is what keeps enemies out of the ring.

This build is made automatically from the latest code.
