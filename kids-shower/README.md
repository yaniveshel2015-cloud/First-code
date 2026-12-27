# מקלחת ילדים – הדמיה / Kids' shower visualisation

3D model, realistic renders and a browser walk-through of the kids' shower room,
built from the site photos (with the hand-written labels on them), the carpenter's sketch
and the same finishes as the parents' shower room in `../parents-shower`.

| Item | Choice |
| --- | --- |
| Wall tile | Blend Almond 60×120, satin |
| Floor tile | Ragno Cliff Beige 60×120, R10 |
| Cabinet fronts | colour 042, stripe pattern 109 |
| Cabinet body, niches, external cladding | wood veneer 34 |
| Handles | "riding" edge pulls, rose gold 302 |
| Window | frame recoloured to dark grey |
| Taps and shower set | rose gold |
| Ceiling lights | short white surface-mounted cylinders |

## Layout

```
scripts/build_kids_scene.py   Blender scene of this room: geometry, cameras, GLB export, light bake
viewer/                       the web page: index.html + viewer.js (three.js), model, lightmap, renders
```

Helpers, materials, textures and the bake / pack scripts are shared with `../parents-shower`
(`scripts/build_scene.py` is imported as a module, `textures/` is read from there).

## Rebuild

```bash
pip install bpy opencv-python-headless numpy
python scripts/build_kids_scene.py --no-render --bake --bake-samples 80   # viewer/assets: model.glb, lightmap.jpg, env.jpg
python ../parents-shower/scripts/clean_lightmap.py viewer/assets/model.glb viewer/assets/lightmap.jpg
python ../parents-shower/scripts/pack_web_model.py viewer/assets/model.glb viewer/assets
python scripts/build_kids_scene.py --no-glb --samples 80                  # viewer/renders/*.jpg (Cycles, CPU)
```

Open the walk-through with any static server: `cd viewer && python -m http.server`.

## Dimensions

From the sketch: hung vanity 130 cm wide = tall part 40 × 130 × 45 (open niche 35, drawer 30, door 65)
+ sink part 90 × 65 × 47 (drawers 30 + 35), tap centre at 85 cm, floating oval mirror 80 cm;
tall cabinet 70 × 210 × 20 hung 30 cm above the floor (door 90, open niche 30, door 90);
extra Corian slab 92 × 56 that closes the low laundry-shaft box.

Estimated from the photos: room ≈ 245 × 265 cm, height 250 cm, sliding window ≈ 120 × 105 cm,
laundry-shaft box ≈ 92 × 54 × 74 cm, shower 90 × 88 cm.

From the owners' markup on the plan render: the shower stands against the door wall, right next to the
entrance door. South of it there is an L-shaped ("ר") wall: one leg along the shower (≈ 105 cm long,
18 cm thick, with the shower niche in it) and a return to the window wall ≈ 37 cm in from the door wall.
A towel hangs in the corner that wall forms. The sizes of that wall are read off the drawing.

Assumed layout (from the labels "entrance door", "cabinet", "sink", "glass shower"): the entrance is in the
wall opposite the tall cabinet, next to the vanity wall; the vanity is on the wall to the right of the
entrance with its tall part in the corner. No toilet is marked anywhere, so there is none in the model.
All of these are constants at the top of `scripts/build_kids_scene.py`.
