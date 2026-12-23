# Handover: Night Rounds 2.0, continuing on the laptop

Read this first. It was written at the end of the cloud session that built the 2.0 test build.

> **Update, 24 Dec 2026:** v2.0 is live: the older game with new graphics, Agnes and sound (`index.html` + `hd/` + `assets/hd/`). The one-ward build in `next/` is shelved, so most of this note is history. Next: a more realistic calm Agnes for the landing page (`tools/blender/agnes_human.py`, MakeHuman/MPFB), then swap her into `hd/reveal.js`.

## First steps in the new chat
The owner wants the whole project in the existing folder named **games** on this laptop, and Blender work done here because it is faster.
1. Find the `games` folder and look at what is already in it. Don't overwrite or delete anything there.
2. Get the project into it: `git clone https://github.com/sparshroywork/night-rounds.git` from inside `games`, which makes `games/night-rounds`.
3. Check that Blender, Node.js and Git are installed. Help install whatever is missing.
4. Run the one-time setup under "Working on the laptop" below, then open the game locally.
5. Before changing the game, tell the owner in plain words how you would simplify it, and wait for their go-ahead.

## Where things stand
- **Live game (v1.14):** `index.html`. https://sparshroywork.github.io/night-rounds/ Leave it alone unless asked.
- **2.0 test build:** `next/`. https://sparshroywork.github.io/night-rounds/next/ One new level (ward, corridor, office, store), made and lit in Blender.
- Pushing to `main` puts both online within a minute or so.

## Feedback on the test build (fix this next)
> the game is functioning weird and the whole mechanics is also confusing, i do not know what i need to do and all. people will get very confused with this one. it takes out the fun. the graphics are good but there are a lot of glitches of things passing through each other.

1. **Confusing, and not fun.** Too many rules at once: charts, position, lamp, breath, three sleep levels, three papers, locked rooms, music box. Agree a much simpler version with the owner before building it. Ideas to offer: one clear goal on screen at a time, a guided first minute that teaches one thing by doing it, fewer rules in a bed check, obvious markers.
2. **Things pass through each other.** Not yet reproduced. Known weak spots: Agnes has no body collision with the player or furniture beyond her path grid (0.27 m clearance, her skirt and arms are wider); opening doors don't push anyone; door leaves have no collision once open; her hands and head can enter the bed, curtain or lamp during a bed check; the camera can sit inside blankets. Automated tests only check her centre point, so they passed. Look at it on screen.
3. **"Functioning weird".** Ask what they saw and on which device.
4. The graphics are liked. Keep the look.

## How the owner likes to work
- Not a developer. Plain words, short messages, regular progress notes.
- When a request ends with "Did you understand my requirement?", say back what you understood and wait for "go ahead".
- Log every change in the Notion "Daily Log", with a row in Builds for each new version (test builds: "On branch"; the live one: "Live (current)").
- Push straight to `main`, no pull requests.
- No "add to home screen" prompt on iPhone. Never ask for an API key in chat.
- Original work only, and only assets that are free to use (CC0 so far). Credit them in README.md.

## Working on the laptop
Needs Blender 4.2 or newer (built with 5.3), Node.js, and Git. If `blender` isn't recognised as a command, use its full path (Windows: `C:\Program Files\Blender Foundation\Blender <version>\blender.exe`; Mac: `/Applications/Blender.app/Contents/MacOS/Blender`).

| Do this | Command, from the project folder |
|---|---|
| Set up once: check the graphics card, download the models | `blender -b -P tools/blender/setup.py` |
| Make `tools/blender/work/level.blend` to open in Blender | `blender -b -P tools/blender/make.py -- scene` |
| Re-light walls, furniture, or rebuild the nurse | same, with `walls`, `props`, `nurse` or `all` |
| Play it locally | `npx http-server -c-1` then open http://localhost:8080/next/ |
| Automated players | `node tools/tests/players.mjs careful 5` (also `slow`, `wrong`, `nobreath`, `sprint`, `ignore`) |
| Rule checks | `node tools/tests/edge.mjs`, `fuzz.mjs`, `reach.mjs` |

`tools/blender/level.py` is the level: room sizes, furniture positions, lights. It is a script, so changes made by hand in `level.blend` are lost the next time it runs; move them into the script. `props` rewrites `next/assets/level.json`, which holds the collision boxes. `next/assets/nurse_d.webp` is a finished texture that no script here rebuilds.

`next/game.js` sections: sound, picture, walls and paths, the night (rules), Sister Agnes, one tick, frame (camera), controls. Add `?q=0`, `1` or `2` to the address for fast, medium or best picture. `window.NR2` exposes the game state for testing.

## Not checked yet
Real phones, real speed, and how the sound actually sounds. The laptop has a real graphics card and speakers, so check these early.
