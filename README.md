# SNAKEMAN — Gear Fourth Showdown

A complete, single-player Python arcade brawler: Luffy faces Kaido in a sunset arena. Build your Gear Fourth meter, transform into Snakeman, and use Python Gun to finish the fight.

## Run

1. Install Python 3.10 or newer.
2. In this folder, run `python -m pip install -r requirements.txt`.
3. Run `python main.py`.

## Controls

| Key | Action |
| --- | --- |
| WASD or arrow keys | Move |
| J | Punch |
| K | Python Gun (stretching arm attack) |
| Space | Flashstep dodge in the held direction (or current facing) |
| G | Activate Snakeman when the meter is full |
| Esc | Pause / resume; return to menu after a result |
| Enter | Start / rematch |

Land hits to fill the Gear Fourth meter. Gear 1 attacks are orange and deal 1% of Kaido's maximum health. Gear 4 attacks are red and deal 3%; Snakeman lasts 12 seconds and drains the meter without refilling it. The first time Luffy is knocked out, he awakens Gear 5 at full health for 4 seconds. Gear 5 attacks are black and deal 10%.

Luffy has 200 HP. Kaido has 240 HP, moves faster than Luffy, and has a 20% chance to block each attack. Three landed hits stun Luffy and charge Thunder Bagua. Its longer warning gives you time to dodge, and it deals 15% of Luffy's maximum HP. Kaido cannot be interrupted during its windup. His normal hits deal 10% in Gear 1 and 5% in Gear 4 or Gear 5. Three quick hits from either fighter stun their target. Attack during Kaido's windup to clash with Conqueror's Haki.

The Haki bar powers Python Gun. Each ranged attack spends 25 Haki, so four shots empty the bar. Haki refills over time; if it reaches zero, Luffy cannot punch or use Python Gun until the bar refills completely. Flashsteps spend 35 stamina each; stamina refills over time. Defeat Kaido before the 90-second timer expires.

## Replaceable assets

All starter art and sound is in `assets/`. The placeholders are deliberately simple and can be replaced with your own creations. PNG character sprites are loaded from `assets/sprites/luffy.png` and `assets/sprites/kaido.png`; transparent backgrounds work best. If those files are absent, the game draws simple characters itself. Optional projectile/transform art names are `python_gun.png` and `snake_man.png`. Sound effects are WAV files in `assets/sounds/`: `punch.wav`, `hit.wav`, `burst.wav`, `win.wav`, and `lose.wav`.

The included `.ppm` images are basic, editable placeholder sprites; replace them with PNGs using the names above. See `assets/README.md` for the full asset map.
