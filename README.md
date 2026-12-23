# Night Rounds

A first-person stealth horror game that runs in the browser. You're the night porter at St. Brigid's, a hospital closed since 1987. Restore the power and escape through the ambulance bay while Sister Agnes, a sleepwalking matron, does her rounds.

**Play:** https://sparshroywork.github.io/night-rounds/

To host it elsewhere, upload the files to any static web host (itch.io, Netlify). It needs a web server, not `file://`, because it loads the matron model.

## Controls
WASD move · Mouse look · Shift sprint · E use and hide · T torch · F smelling salts · Tab task list · M mute · Esc pause & map.
On phones: left stick to move, drag the right side to look.

## Files
- `index.html`: the whole game (Three.js r128 from cdnjs, GLTFLoader from jsDelivr)
- `matron.json`, `matron-skin.jpg`, `matron-norm.jpg`: the matron model (glTF)

## Version 2.0 test build (`next/`)
A separate one-ward prototype at https://sparshroywork.github.io/night-rounds/next/. It doesn't change the main game. A bell rings, Sister Agnes counts her patients, and you get into an empty bed and match its chart.
- `next/index.html`, `next/game.js`: page and game. Add `?q=0`, `1` or `2` for fast, medium or best picture.
- `next/assets/`: level, nurse and light maps, made in Blender from the CC0 sources below.
- `tools/blender/`: the Python scripts that built and lit the level and animated the nurse. Kept for reference; their paths point at the original build folder.
- `next/lib/`: the parts of three.js r188 the game uses, bundled.

## Credits
- 2.0 test build: textures and models from [Poly Haven](https://polyhaven.com) (CC0). The nurse is CDmir's "Old lady" with new textures, cap and animation.
- Matron model: ["Old lady" by CDmir](https://opengameart.org/content/old-lady), CC0, recoloured as a nurse's uniform.
- [three.js](https://threejs.org), MIT licence.
- Wall, floor, ceiling and locker textures and the models (bed, desk, generator, lights, cabinets, wheelchairs, shelves, nightstands, trolleys, chairs, crutches, bins, boxes, extinguishers, suitcases, clocks, the iron gate on the matron's office, the painted drawer cabinet, the ambulance bay roller shutter and more): [Poly Haven](https://polyhaven.com) (CC0), resized for the web.
- Music: "Lost in a bad place" by congusbongus and "Creepy Ambient Loop" by epb9000; nurse footsteps by gboxmikefozzy. All CC0, from [OpenGameArt](https://opengameart.org).
- Drawer opening and closing sounds from "Various Sound Effects" by laleksic, CC0, from [OpenGameArt](https://opengameart.org/content/various-sound-effects).
- Sister Agnes's cackle: ["Witch cackle" by antumdeluge](https://opengameart.org/content/witch-cackle) and ["Evil cackle laugh" 1 and 2](https://opengameart.org/content/evil-cackle-laugh-1), ["Ghostly cackle laugh 1"](https://opengameart.org/content/ghostly-cackle-laugh-1) and ["Maniacal laughter pack 1"](https://opengameart.org/content/maniacal-laughter-pack-1) by nocturnalvanguard, CC0, pitched and given reverb.
- Sister Agnes's voice: all 46 lines generated with Google's [Gemini TTS](https://ai.google.dev/gemini-api/docs/speech-generation) (voice "Vindemiatrix", directed as a warm, eerie old woman), then trimmed and given a slight pitch drop, a tremble and an echo.
- Title logo: made with the fonts [Anton](https://fonts.google.com/specimen/Anton) (SIL Open Font License) and [Permanent Marker](https://fonts.google.com/specimen/Permanent+Marker) (Apache 2.0).
- Credit handwriting: [Caveat](https://fonts.google.com/specimen/Caveat) (SIL Open Font License), loaded from Google Fonts.
