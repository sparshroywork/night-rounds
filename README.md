# Night Rounds

A first-person stealth horror game that runs in the browser. You're the night porter at St. Brigid's, a hospital closed since 1987. Restore the power and escape through the ambulance bay while Sister Agnes, a sleepwalking matron, does her rounds.

**Play:** https://sparshroywork.github.io/night-rounds/

To host it elsewhere, upload the files to any static web host (itch.io, Netlify). It needs a web server, not `file://`, because it loads the matron model.

## Controls
WASD move · Mouse look · Shift sprint · E use · H hide · T torch · F camera flash · Esc pause & map.
On phones: left stick to move, drag the right side to look.

## Files
- `index.html`: the whole game (Three.js r128 from cdnjs, GLTFLoader from jsDelivr)
- `matron.json`, `matron-skin.jpg`, `matron-norm.jpg`: the matron model (glTF)

## Credits
- Matron model: ["Old lady" by CDmir](https://opengameart.org/content/old-lady), CC0, recoloured as a nurse's uniform.
- [three.js](https://threejs.org), MIT licence.
