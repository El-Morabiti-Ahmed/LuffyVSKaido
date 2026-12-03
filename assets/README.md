# Asset replacement guide

These generated placeholders are only starter assets. Replace them with art and audio you have the right to use; keep the suggested filenames so the game can find them.

## Sprites (`assets/sprites/`)

- `luffy.png` — transparent character sprite, about 112×112 px. Faces right by default; the game flips it when needed.
- `kaido.png` — transparent opponent sprite, about 112×112 px. Faces right by default.
- `python_gun.png` — optional projectile artwork; Python Gun is drawn as a stretching arm.
- `snakeman.png` — transparent Snakeman form sprite. The game also accepts `snake_man.png`; if neither exists, it uses Luffy with a bright aura.
- `gear5.png` — transparent Gear 5 form sprite, about 112×112 px. A generated placeholder is included; replace it with your own artwork.
- `.ppm` files — generated color-block placeholders. Pygame can open these, but the game intentionally uses its own vector character until you supply the PNG filenames above.

## Sounds (`assets/sounds/`)

Replace the included generated WAVs with short effects under the same names: `punch.wav`, `hit.wav`, `burst.wav`, `win.wav`, `lose.wav`. Mono or stereo PCM WAV works best.

If an image or sound is missing or cannot be read, the game falls back to built-in drawing or simply skips that effect.
