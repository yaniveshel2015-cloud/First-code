"""Remove the remaining sampling noise from the baked lightmap, island by island.

    python clean_lightmap.py ../viewer/assets/model.glb ../viewer/assets/lightmap.jpg

Run it once after `build_scene.py --bake`. The lightmap UV islands are read from the exported
model, so the filter never mixes light between two surfaces that only happen to be neighbours
in the atlas. Islands that are already clean are left untouched.
"""
import sys

import bpy
import cv2
import numpy as np


def island_labels(glb, size):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=glb)
    mask = np.zeros((size, size), np.uint8)
    for o in bpy.data.objects:
        if o.type != 'MESH' or len(o.data.uv_layers) < 2:
            continue
        me = o.data
        uv = np.empty(len(me.loops) * 2, np.float32)
        me.uv_layers[1].data.foreach_get('uv', uv)
        uv = uv.reshape(-1, 2)
        uv[:, 1] = 1 - uv[:, 1]
        for p in me.polygons:
            pts = np.round(uv[list(p.loop_indices)] * size * 16).astype(np.int32)
            cv2.fillPoly(mask, [pts], 255, lineType=cv2.LINE_8, shift=4)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=4)
    return lab, stats


def spread(img, mask, steps):
    """Grow the valid pixels of img into the invalid ones around them."""
    img, mask = img.astype(np.float32) * mask[..., None], mask.astype(np.float32)
    for _ in range(steps):
        num, den = cv2.blur(img, (3, 3)), cv2.blur(mask, (3, 3))
        grow = (mask < 0.5) & (den > 1e-3)
        if not grow.any():
            break
        img[grow] = (num / np.maximum(den, 1e-3)[..., None])[grow]
        mask[grow] = 1.0
    return img, mask


def clean(img, lab, stats, pad=18):
    out = img.astype(np.float32).copy()
    done = 0
    for i, (x, y, w, h, area) in enumerate(stats):
        if i == 0 or area < 12:
            continue
        x0, y0 = max(0, x - pad), max(0, y - pad)
        x1, y1 = min(lab.shape[1], x + w + pad), min(lab.shape[0], y + h + pad)
        m = lab[y0:y1, x0:x1] == i
        src, _ = spread(img[y0:y1, x0:x1], m, pad)
        src8 = np.clip(src, 0, 255).astype(np.uint8)
        med = cv2.medianBlur(src8, 5)
        # local noise level: what a wide blur removes (real edges count too, but those survive the filter)
        rough = np.abs(src - cv2.GaussianBlur(src, (0, 0), 5)).max(2)
        noise = 1.25 * cv2.GaussianBlur(rough, (0, 0), 6)
        t = np.clip((noise - 1.5) / 2.5, 0, 1)
        if t[m].max() <= 0:
            continue
        # speckle first (median); what is left is averaged at a third of the resolution, where an
        # edge-preserving blur can flatten it without washing out the contact shadows
        hh, ww = med.shape[:2]
        small = cv2.resize(med, (max(1, ww // 3), max(1, hh // 3)), interpolation=cv2.INTER_AREA)
        small = cv2.medianBlur(small, 3)
        for _ in range(2):
            small = cv2.bilateralFilter(small, 9, 30, 3.0)
        strong = cv2.resize(small, (ww, hh), interpolation=cv2.INTER_CUBIC).astype(np.float32)
        t = t[..., None]
        out[y0:y1, x0:x1][m] = (src * (1 - t) + strong * t)[m]
        done += 1
    filled, _ = spread(out, lab > 0, pad)
    return np.clip(filled, 0, 255).astype(np.uint8), done


if __name__ == '__main__':
    glb, path = sys.argv[-2], sys.argv[-1]
    img = cv2.imread(path)
    lab, stats = island_labels(glb, img.shape[0])
    res, done = clean(img, lab, stats)
    cv2.imwrite(path, res, [cv2.IMWRITE_JPEG_QUALITY, 92])
    print(f'{len(stats) - 1} islands, {done} denoised -> {path}')
