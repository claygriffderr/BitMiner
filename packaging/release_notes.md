Sprint 14: **the upgrade tree**, the first sprint of the bullet hell plan. The station shop is now a full-screen upgrade tree that pauses the game, kills pay by how dangerous the enemy is, and quick kills build a chain that ends in an orange-red rampage.

**Download:** `BitMiner-UpgradeTree-windows.zip` below. Unzip it anywhere (Desktop or Downloads is fine), open the `BitMiner` folder and double-click `BitMiner.exe`.

If Windows shows *"Windows protected your PC"*, click **More info**, then **Run anyway**. The game isn't signed with a publisher certificate yet, so Windows doesn't recognise it.

**What changed in this build:**
- **The upgrade tree.** Fly to the station and press **E**: the tree fills the screen and **the game waits** until you close it (E or Esc). Page **1 Ship** has the Boost, Sniper, Auto Cannon, Hull and Shield branches; page **2 Mining/Defense** has supply (drills, mines, hull patches, a new ring), the Mining branch and the Sentry branch, then the sentries you can build. The arrows or WASD pick a box, the **mouse wheel** scrolls, **Enter** or a click on BUY buys, and the panel at the bottom explains whatever is picked.
- **Branches are bought in order** (400, 1,200, 2,800 for the main nodes). Each main node brings its **bonus**, its own box hung underneath: when you buy, a light runs round the node's edge and down the line to light it.
  - **Boost** 1-3: faster boosts (+20/40/80%). Shift boosts once you own the first.
  - **Sniper** 1-3: the sniper, then harder, further-piercing shots. Bonus: **+5/10/20% damage for all your ship's guns** (not sentries). Then **Missiles** (unlimited: salvos reload on their own) and the **Laser**, 2,000 each.
  - **Auto Cannon** 1-3: 14, 18, then 24 shots a second. Bonus: **+5/10/20% credits a kill**. Its power move, the **Missile Storm**, shows SOON (next sprint).
  - **Hull** 1-3: 130, 170, 220 hull (you start at 100). Bonus: hits do **40/60/80% less damage** (16% to start).
  - **Shield** 1-3: 40, 100, 180 shield. Bonus: it starts refilling **5/10/20% sooner** after a hit.
  - **Mining**: the small lasso, the large lasso, then the collector ring. Bonus: drills dig **5/10/20% faster**.
  - **Sentry**: each node unlocks a sentry kind (auto, sniper, missile) and raises **every sentry you own** a level (faster, stronger, tougher), including ones already out.
  - Hull, Shield, Mining and Sentry power moves show SOON (sprints 15 and 16).
- **Drills** cost 150 plus 50 for every drill you own, with no limit. **Mines** 40 (up to 5), **hull patch** 100, **sentries** 400 / 700 / 1,100.
- **Kill pay.** Every enemy pays its threat points x 6 (infantry 6, guard 24, tank 180), and 1/15 more for every wave so far.
- **Kill chains.** Your own kills less than 2.5 seconds apart build a chain, shown at the top of the screen with a bar that drains between kills. From the 5th kill it pays more, up to **double** at the chain cap (50 kills). Sentry kills pay but don't chain.
- **Rampage.** Reach the cap and you get **1,000 credits** and **10 seconds** of double speed, double damage and double-speed shield recharge. The chain bar and the screen edges burn orange-red. Then the chain starts over.
- **The collector ring** has 4,500 health and **mends itself** (5 a second once it has gone 10 seconds without a hit). When a held asteroid runs dry, its drills **move to another held asteroid** that still has ore. If the ring is destroyed, the station builds a new one (1,500).
- **Three new sliders** in the tuning panel (Tab): **TREE PRICES** (every node's price), **KILL PAY** (what kills and the rampage pay) and **CHAIN CAP** (kills to reach the top multiplier and a rampage). The panel's footer shows what **kills** and **mining** have earned you this game.

**Keys in Secure the Base:** WASD fly, mouse aims, click fires, 1 to 4 pick the weapon, **Q** lasso (grab / let go), **T** collector ring (hold, then let go to place), **Shift** boost, **F** drill, **G** mines (hold), **R** sentry, **E** station, **=** test credits, N next wave, M skip to the massive wave, P pause, Backspace new game, Esc menu.

**In the tree:** 1 and 2 pick the page, the arrows or WASD pick a box (down from a node goes to its bonus, then the next branch), the mouse wheel scrolls, Enter or the BUY button buys, E or Esc closes it.

**Everywhere:** Tab shows or hides the tuning panel, C toggles the CRT filter, F11 is full screen. Your tuning saves to `flight_tuning.json` next to `BitMiner.exe`. Each game is written to a `playdata` folder next to it, for the adaptive AI in a later sprint.

Every node, price and bonus is in `bitminer/data/tree.json`; the units, kill pay, chains and the rampage are in `bitminer/data/shop.json`.

This build is made automatically from the latest code.
