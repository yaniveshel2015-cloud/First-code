# מקלחת הורים – הדמיה / Parents' shower visualisation

3D model, realistic renders and a browser walk-through of the parents' shower room,
built from the site photos, the carpenter's two sketches and the chosen finishes.

| Item | Choice |
| --- | --- |
| Wall tile | Blend Almond 60×120, satin |
| Floor tile | Ragno Cliff Beige 60×120, R10 |
| Cabinet fronts | colour 042, stripe pattern 109 |
| Cabinet body, frame, niche | wood veneer 34 |
| Handles | "riding" edge pulls, rose gold 302 |
| Windows | frames recoloured to dark grey; a second, narrow window next to the toilet |
| Taps and shower set | rose gold |
| Ceiling lights | short white surface-mounted cylinders |

## Layout

```
scripts/gen_textures.py   textures (marble palette is sampled from the showroom photo)
scripts/build_scene.py    Blender scene: geometry, materials, lights, cameras, GLB export, light bake
scripts/clean_lightmap.py removes the sampling noise that is left in the baked lightmap
scripts/pack_web_model.py repacks model.glb as model.json + texture images for the web page
textures/                 generated textures
viewer/                   the web page: index.html + viewer.js (three.js), model, lightmap, renders
                          (the page loads assets/model.json; model.glb is the export it is packed from)
```

## Rebuild

```bash
pip install bpy opencv-python-headless numpy
python scripts/gen_textures.py <photo-of-wall-tile.jpg> textures
python scripts/build_scene.py --no-render --bake --bake-samples 80   # viewer/assets: model.glb, lightmap.jpg, env.jpg
python scripts/clean_lightmap.py viewer/assets/model.glb viewer/assets/lightmap.jpg
python scripts/pack_web_model.py viewer/assets/model.glb viewer/assets
python scripts/build_scene.py --no-glb --samples 80                  # viewer/renders/*.jpg (Cycles, CPU)
```

The bake and the renders take a few minutes each on a 4-core CPU.

Open the walk-through with any static server: `cd viewer && python -m http.server`.

## Dimensions

From the sketches: vanity 100 × 65 × 47 cm (drawers 30 + 35), cabinet above the cistern
90 × 130 × 20 cm (30 cm open niche + 90 cm doors), cistern wall 120 cm high.
Estimated from the photos: room ≈ 250 × 180 cm, height 250 cm, window ≈ 95 × 112 cm,
corner shower 90 × 90 cm. Assumed: the narrow window (40 × 112 cm) sits in the door wall,
directly next to the cabinet, i.e. on the left when facing the toilet. All of these are constants at the top of `scripts/build_scene.py`.
