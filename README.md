# Fuji III · 红富士

A procedural apple for Blender, with full and lightweight glTF exports. The fruit, stem, leaf and dried sepals are generated from profiles, noise fields and seeded texture maps.

[中文版](README.zh-CN.md) · [Full GLB](models/fuji.glb) · [Lite GLB](models/fuji-lite.glb) · [Turntable](preview/turntable.gif)

![Fuji III in soft studio light](preview/fuji.jpg)

## Pick a model

| Asset | Triangles | Skin color map | File size |
| --- | ---: | ---: | ---: |
| [Full](models/fuji.glb) | 251,682 | 4096 × 2304 | 10.81 MB |
| [Lite](models/fuji-lite.glb) | 21,950 | 2048 × 1152 | 1.59 MB |

The two GLBs include their textures and use meters. The fruit is about 8 cm across. Both are static objects ready for a scene. Lite samples the same surface functions at a lower density. Its leaf edge and stem are simpler at close range.

## Rebuild

Tested with Python 3.12 and Blender 4.3.2. Install the packages in your normal Python environment. Blender supplies its own Python for scene construction. Run these commands in the repository root.

```sh
python -m pip install -r requirements.txt
python build.py
python tests/verify.py
```

To render the studio still as well, run `python build.py --render`. For a quick look, add `--width 800 --samples 24`. If Blender is outside your PATH, pass `--blender "/path/to/blender"`.

- `build/Fuji-III.blend` is the editable project with packed textures, three area lights and a camera. Play frames 1–240 at 30 fps for one turn. Frame 241 closes the loop.
- `models/` holds both GLBs. The build replaces these generated files. Keep edits elsewhere.
- `preview/fuji.png` is created with `--render`. The gallery JPEG and GIF are separate presentation exports. The GIF uses a real-time shader, so highlights differ from Cycles.
- The 5120 × 2880 skin maps are generated in memory. Allow several GB of available RAM.

## How the fruit is made

[peel.py](src/peel.py) revolves a sampled fruit profile into UV space and paints interrupted pigment streaks, corky patches and lenticels. [plant.py](src/plant.py) generates leaf veins and bark fibers. [model.py](src/model.py) shapes the crown, lobes and stem, adds pressure marks and curls the leaf. [norm.py](src/norm.py) converts height fields to tangent-space normals. [export.py](src/export.py) packages the maps, including spatially varying skin roughness.

The seeds are fixed. Blender can emit equivalent triangles in a different order across builds. The exported meshes are intended for rendering, with overlapping botanical parts.

![Eight-second rotation of the apple](preview/turntable.gif)
