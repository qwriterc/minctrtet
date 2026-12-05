# Blockbench (GPL-3) — vendored for headless conversion

Upstream: https://github.com/JannisX11/blockbench — pinned at tag **v5.2.4**.
Licence: GPL-3 (the upstream `LICENSE.MD` is stored here verbatim, next to the patches).

This folder holds our patches only. The upstream source is fetched at the pinned
tag by `fetch.sh`; nothing here is linked into our own code.

## Why it is here

Our factory writes and reads `.bbmodel` and needs glTF/OBJ output. Blockbench
already implements both directions correctly, so we drive it instead of
re-implementing the format. Our code talks to it over HTTP + a headless browser,
so the two programs stay separate.

## Build

    ./fetch.sh                       # clones upstream at v5.2.4 into src/
    cd src && npm ci
    node ./build.js --target=web     # writes src/dist/bundle.js
    python3 -m http.server 8765      # serve src/ for the headless runner

Chromium is launched by `factory/blockbench/convert.py` (headless, `--use-gl=swiftshader`).

## Patches

`patches/0001-headless-parse-and-bootstrap.patch`

1. `js/formats/bbmodel.js` — `Codecs.project.parse()` now accepts the raw document
   text (JSON string) and an options object such as `{path}` in addition to the
   pre-parsed model and path string. Without this, any headless caller that hands
   over the file contents hits `TypeError: Cannot read properties of undefined
   (reading 'model_format')`.
2. `index.html` — creates one free-format project at startup. Blockbench's codecs
   require an active project; without it `parse()` throws
   `TypeError: Cannot create property 'format' on number '0'`.

Both changes are required for unattended use and were verified by converting a
`.bbmodel` to glTF and importing the result in Blender.

## Verified behaviour (Blender 4.2.9, Blockbench 5.2.4)

- `newProject(Formats.free)`, `Codecs.project.compile()` -> valid `.bbmodel`
- `Codecs.project.parse(...)` -> element count as expected
- `Codecs.gltf.compile()` -> glTF JSON string, `generator: Blockbench 5.2.4 glTF exporter`
- `Codecs.obj.compile()` -> OBJ string
- The exported glTF imports in Blender: one cube -> `block_a`, 24 vertices, 12 polygons

Not verified: animation export, texture handling with real images, and rendering
(no render is run on this machine by design).
