# District One — first-person web walkthrough

## Run
```
npm install
npm run dev        # http://localhost:5173  (also reachable from a phone on the same Wi-Fi)
npm run build      # static site in dist/ — upload anywhere (Netlify, Vercel, S3, any static host)
```
Controls: WASD + mouse (click to capture the mouse), Shift walks faster, E interacts. On phones: left thumb joystick, right thumb drag to look, an on-screen Order button. Press F to show the frame-rate readout.

## How it is made
Units are metres. Blender axes: x right (facing the counter), y towards the counter, z up. The interior floor is z=0; three.js uses (x, z, -y).
Measurements come from camera-solving 83 of the photos and video frames (pycolmap). The 20 cm patterned tile sets the scale.
Room: x -2.04..1.92, y -3.10..8.04, ceiling 2.89. Counter front y=5.20. Terrace z -0.40, pavement -0.72, road -0.80.

Pipeline (all in `blender/`; run in this order after changes):
1. `python make_textures.py`, `python make_decals.py`: textures from the photos (tile, slate, plaster, marble, jute, logo, menu, display case, facade)
2. `blender -b --factory-startup --python build.py` → district.blend + layout.json (collisions)
3. `blender -b district.blend --python bake.py -- 400`: Cycles/OptiX light bake (lightmaps for the shell, per-vertex light for props). About 15 min on an RTX 3050
4. `blender -b district_baked.blend --python dump_lm.py`, then `python encode_lightmaps.py`, then `blender -b district_baked.blend --python export_scene.py`
5. gltf-transform: dedup → prune --keep-attributes → resize 1024 → webp → meshopt  → public/scene/district.glb
6. People: `blender -b --factory-startup --python humans.py [ids]` (MPFB/MakeHuman CC0 assets, generic people defined in people.json), then compress the same way
7. `python make_audio.py`: ambience loops cut from the three videos

Runtime (`src/main.js`): baked lightmaps plus box-projected reflection probes captured at load time. People are lit by matching point lights and the probe. Post: bloom, AgX tone mapping, grade, vignette, grain, SMAA. Frames are capped at 30 FPS and resolution adapts to hold it.

## Licences / caveats
- People are generic MakeHuman (CC0) characters dressed like the crowd in the photos. They are not likenesses of real staff or guests.
- Barista voice: ElevenLabs free plan (non-commercial, attribution required). Re-record or upgrade before public launch.
- Ambience is real audio from the videos. It contains guests' chatter and any background music, so check you're allowed to publish it.
- The upper facade and neighbouring shops are a camera-projected photo (the parked car's plate is blurred).
- Fonts are loaded from Google Fonts.

## Motion capture (added)
- `blender/mocap/*.bvh`: 16 clips from the CMU Graphics Lab Motion Capture Database (sfd158/cmu-mocap mirror). Free for any use. Credit line shown on the intro screen: "The data used in this project was obtained from mocap.cs.cmu.edu."
- `blender/mocap_retarget.py`: retargets CMU skeletons onto the MPFB game_engine rig. Clip choice per character is the `clips` list in `people.json`.
- `blender/build_people.sh [ids]`: builds and compresses characters.
- Runtime: AnimationMixer clips with cross-fades (walk/idle, idle/talk), stride rate matched to ground speed, face-aimed eye contact, viseme lip sync from word timings, door-handle IK for the first-person hand, and camera bob taken from the captured walk.

## Current experience (empty shop)
- No people. Outside is a clear, starry night, with footsteps only. Inside, generative music-box music (src/audio.js) plays from the Marshall speaker on the small marble table past the counter (runtime model in main.js over the baked placeholder box, `SPK`). It is spatial: faint across the room and fuller up close, over the shop's own sounds.
- Walk behind the counter to the glowing espresso machine to trigger the coffee moment: a 3D iced-Americano pour (src/coffee_shot.js). Then the logo fades in and the three-line stencil icon appears; it opens the side menu.
- **Your own film:** put an .mp4 at `public/video/coffee.mp4` and it plays instead of the 3D shot, holding on its last frame.
- **Menu content:** edit `public/offerings.json`. Each section can have items (name, price, description), body text and links.
- People code remains in main.js (PEOPLE list is empty) if you ever want guests back.
