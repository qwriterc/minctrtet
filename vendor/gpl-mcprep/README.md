# MCprep (GPL-3) — vendored for headless use

Upstream: https://github.com/Moo-Ack-Productions/MCprep — release **3.6.3**.
Licence: GPL-3 (the addon ships `LICENSE.txt`; keep it next to the addon code).

## What is stored here

- `fetch.sh` — downloads the 3.6.3 addon, drops the game-derived asset pack, applies the
  telemetry patch, and leaves the addon under `src/MCprep_addon/`.
- `0001-disable-telemetry.patch` — the only code change we need.

`MCprep_resources/` is deleted on purpose: it carries assets derived from the game.
The addon loads and registers without it.

## Enabling it headless (verified on Blender 4.2.9)

    bpy.ops.preferences.addon_enable(module='MCprep_addon')

Use the operator, **not** `addon_utils.enable()`. The latter fails during registration
because the addon reads its preferences before Blender has created the entry:

    File ".../MCprep_addon/mcprep_ui.py", line 2140, in register
    AttributeError: 'NoneType' object has no attribute 'mob_path'

With the operator: `addon_utils.check('MCprep_addon')` returns `(True, True)` and 80
operators are registered.

## Verified behaviour

- Enable, with and without `MCprep_resources`: works.
- Telemetry: `tracking.py` contacts `https://mcprep-1aa04.firebaseio.com/` on register.
  The patch sets `VALID_IMPORT = False`, which skips it; the addon still enables cleanly.
- `mcprep.add_mc_sky()` without the asset pack:

      RuntimeError: Error: Source MCprep world blend file does not exist:
      .../MCprep_resources/clouds_moon_sun_eevee.blend

  So the sky tool is tied to game-derived renders and is out of scope for us.
- `mcprep.combine_materials()` returns `{'FINISHED'}` in one configuration and raises
  `RuntimeError: ... class MCPREP_OT_combine_materials ... incompatible return value ...
  Function.result expected a set, not a NoneType` in others. It was built around material
  sets that come with the game's textures, so it cannot be relied on in a no-assets setup.

## Consequence for the factory

MCprep is loaded, enabled and callable headless, which is what the pipeline needs for a
Blender-side material helper. Its novel tools assume game data, so they stay unused; our
own material recipes and lighting do the actual work. Anything we later fix inside the
addon must be added here as a patch so the modified copy stays published.
