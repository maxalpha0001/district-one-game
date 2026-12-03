#!/bin/bash
# build + compress every character (mocap animated)
cd "$(dirname "$0")"
"/c/Program Files/Blender Foundation/Blender 4.2/blender.exe" -b --factory-startup --python humans.py -- "$@" 2>&1 | grep -E "CLIP|EXPORTED|rror|Trace"
cd ..; G=node_modules/.bin/gltf-transform
for f in public/people/*.glb; do n=$(basename $f); if [ $f -nt blender/people_raw/$n ] || [ ! -f blender/people_raw/$n ]; then cp $f blender/people_raw/$n; $G resize blender/people_raw/$n /tmp/q1.glb --width 1024 --height 1024 >/dev/null && $G webp /tmp/q1.glb /tmp/q2.glb --quality 82 >/dev/null && $G meshopt /tmp/q2.glb $f >/dev/null && touch -r $f blender/people_raw/$n; fi; done
echo ALL PEOPLE DONE
