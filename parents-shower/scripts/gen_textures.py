"""Builds the material textures for the parents' shower visualisation.

  wall_marble.jpg  - "Blend Almond" 60x120 wall tile (procedural breccia marble; palette sampled from the showroom photo)
  floor_cliff.jpg  - "Cliff Beige" 60x120 R10 floor tile (procedural, colour matched to the photo)
  wood_34.jpg      - veneer no. 34 (honey oak, procedural, colour matched to the swatch)
  *_bump.png       - height maps (grout joints / wood pores)

Usage: python gen_textures.py <wall_tile_photo.jpg> <out_dir>
"""
import sys, numpy as np, cv2

rng = np.random.default_rng(7)
PX = 10            # texture pixels per cm
TILE_W, TILE_H = 120, 60   # cm (tiles laid horizontally)
COLS, ROWS = 2, 4          # atlas = 240 x 240 cm
GROUT_PX = 2

# ---------------------------------------------------------------- wall marble
def rectified_sample(photo):
    """Perspective-correct the showroom photo of the wall tile (camera f and
    vanishing points measured from the photo) and return the clean, lit part."""
    img = cv2.imread(photo)
    h, w = img.shape[:2]
    f = 1492.0
    K = np.array([[f, 0, w / 2], [0, f, h / 2], [0, 0, 1]]); Ki = np.linalg.inv(K)
    r1 = Ki @ np.array([2667, -1531, 1.0]); r1 /= np.linalg.norm(r1)
    r2 = Ki @ np.array([-2387, -496, 1.0]); r2 /= np.linalg.norm(r2)
    r2 = r2 - r1 * (r1 @ r2); r2 /= np.linalg.norm(r2)
    o = Ki @ np.array([1070, 1830, 1.0]); t = o / np.linalg.norm(o) * 100.0
    unit = 60.0 / 131.0                       # cm per plane unit (tile is 60 cm wide)
    s = PX * unit
    H = K @ np.stack([r1, r2, t], 1)
    M = H @ np.array([[1 / s, 0, 0], [0, 1 / s, 0], [0, 0, 1]])
    W, Hh = 48 * PX, 60 * PX                  # the lit 48 x 60 cm part of the tile
    out = cv2.warpPerspective(img, M, (W, Hh), flags=cv2.INTER_AREA | cv2.WARP_INVERSE_MAP)
    mask = np.ones((Hh, W), np.uint8)
    cm = lambda v: int(v * PX)
    mask[:cm(10.5), :cm(13)] = 0              # price stickers
    mask[cm(6):cm(27.5), cm(32.5):] = 0       # handwriting
    mask[:cm(1), :] = 0; mask[cm(58.6):, :] = 0; mask[:, :cm(1.2)] = 0; mask[:, cm(46.8):] = 0
    mask[cv2.warpPerspective(np.full((h, w), 255, np.uint8), M, (W, Hh), flags=cv2.WARP_INVERSE_MAP) < 250] = 0
    mask = cv2.erode(mask, np.ones((5, 5), np.uint8))
    out = out.astype(np.float32)
    # flatten the showroom lighting (glare near the frame) without killing the veining
    lum = cv2.cvtColor(out.astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32)
    m = mask.astype(np.float32)
    blur = cv2.GaussianBlur(lum * m, (0, 0), 14 * PX) / np.maximum(cv2.GaussianBlur(m, (0, 0), 14 * PX), 1e-3)
    gain = (np.mean(lum[mask > 0]) / np.maximum(blur, 1)) ** 0.75
    out *= gain[..., None]
    # white balance / exposure: showroom white frame reads 222 -> push towards 244, slightly warm
    out *= np.array([1.035, 1.09, 1.12], np.float32)   # B, G, R
    return np.clip(out, 0, 255), mask

def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)

def voronoi(U, V, cell_u, cell_v, seed):
    """Jittered-grid Voronoi. Returns F1, F2-F1 (border distance, in cells) and a per-cell random value."""
    gu, gv = U / cell_u, V / cell_v
    iu, iv = np.floor(gu).astype(np.int64), np.floor(gv).astype(np.int64)
    f1 = np.full(U.shape, 1e9, np.float32); f2 = np.full(U.shape, 1e9, np.float32); cid = np.zeros(U.shape, np.float32)
    def h(a, b, k):
        n = (a * 73856093) ^ (b * 19349663) ^ (seed * 83492791 + k * 2654435761)
        n = (n ^ (n >> 13)) * 1274126177
        return ((n ^ (n >> 16)) & 0xFFFF).astype(np.float32) / 65535.0
    for du in (-1, 0, 1):
        for dv in (-1, 0, 1):
            cu, cv_ = iu + du, iv + dv
            px_, py_ = cu + h(cu, cv_, 1), cv_ + h(cu, cv_, 2)
            d = np.sqrt((gu - px_) ** 2 + (gv - py_) ** 2).astype(np.float32)
            r = h(cu, cv_, 3)
            closer = d < f1
            f2 = np.where(closer, f1, np.minimum(f2, d))
            cid = np.where(closer, r, cid)
            f1 = np.where(closer, d, f1)
    return f1, f2 - f1, cid

def palette(t, cols):
    """Piecewise-linear lookup of t in [0,1] through a list of BGR colours."""
    cols = np.array(cols, np.float32); n = len(cols) - 1
    x = np.clip(t, 0, 1) * n; i = np.minimum(x.astype(int), n - 1); f = (x - i)[..., None]
    return cols[i] * (1 - f) + cols[i + 1] * f

def marble_tile(seed, palettes):
    """One 60x120 'Blend Almond' style tile: cream field, almond breccia, a crushed grey vein band."""
    h, w = TILE_H * PX, TILE_W * PX
    r = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32) / PX            # cm
    ang = np.deg2rad(r.uniform(14, 34)) * r.choice([-1, 1])
    u = xx * np.cos(ang) + yy * np.sin(ang); v = -xx * np.sin(ang) + yy * np.cos(ang)
    U = u + 9 * fbm(h, w, 420, 4) + 2.0 * fbm(h, w, 90, 3)
    V = v + 9 * fbm(h, w, 420, 4) + 2.0 * fbm(h, w, 90, 3)
    cream, almond, grey = palettes
    vmin, vmax = float(v.min()), float(v.max())
    q0 = r.uniform(vmin + 0.25 * (vmax - vmin), vmin + 0.75 * (vmax - vmin))
    q = V - q0
    side = smooth(-7, 7, q * r.choice([-1, 1]) + 5 * fbm(h, w, 300, 3))        # 0 = cream field, 1 = breccia

    # cream field: soft clouds, faint hairline veins
    c1 = 0.5 + 0.9 * fbm(h, w, 300, 5) + 0.25 * fbm(h, w, 40, 3)
    col_cream = palette(c1, cream)
    _, e, _ = voronoi(U, V, 34, 13, seed + 11)
    hair = (1 - smooth(0.0, 0.035, e)) * smooth(-0.1, 0.5, fbm(h, w, 200, 3))
    col_cream = col_cream * (1 - 0.55 * hair[..., None]) + np.array([150, 172, 190], np.float32) * 0.55 * hair[..., None]
    _, e, _ = voronoi(U, V, 55, 20, seed + 12)
    wv = (1 - smooth(0.0, 0.03, e)) * smooth(0.0, 0.6, fbm(h, w, 260, 3))
    col_cream = col_cream * (1 - 0.7 * wv[..., None]) + np.array([232, 238, 242], np.float32) * 0.7 * wv[..., None]

    # almond breccia: elongated fragments separated by white calcite veins
    _, e1, id1 = voronoi(U, V, 26, 9.5, seed + 21)
    tone = np.clip(id1 * 0.85 + 0.35 * fbm(h, w, 120, 4) + 0.08, 0, 1)
    col_br = palette(tone, almond)
    thick = 0.022 + 0.04 * np.clip(fbm(h, w, 160, 3) + 0.3, 0, 1)
    vein = 1 - smooth(thick * 0.35, thick, e1)
    _, e2, id2 = voronoi(U, V, 9, 4.2, seed + 22)
    fine = (1 - smooth(0.02, 0.075, e2)) * smooth(0.05, 0.7, fbm(h, w, 150, 3) + 0.25)
    col_br = col_br * (1 - 0.10 * (id2[..., None] - 0.5))
    white = np.array([226, 235, 240], np.float32)
    col_br = col_br * (1 - 0.42 * fine[..., None]) + white * 0.42 * fine[..., None]
    col_br = col_br * (1 - 0.82 * vein[..., None]) + white * 0.82 * vein[..., None]
    _, e3, _ = voronoi(U, V, 40, 7, seed + 23)
    dark = (1 - smooth(0.0, 0.028, e3)) * smooth(0.1, 0.7, fbm(h, w, 220, 3) + 0.2)
    col_br = col_br * (1 - 0.6 * dark[..., None]) + np.array([118, 140, 160], np.float32) * 0.6 * dark[..., None]

    col = col_cream * (1 - side[..., None]) + col_br * side[..., None]

    # crushed grey band along the contact
    bw = 2.2 + 3.2 * np.clip(fbm(h, w, 260, 3) + 0.45, 0, 1.6)
    band = (1 - smooth(bw * 0.55, bw, np.abs(q + 2.5 * fbm(h, w, 110, 4)))) * smooth(-0.55, 0.15, fbm(h, w, 520, 2) + 0.35)
    _, e4, id4 = voronoi(U + 1.2 * fbm(h, w, 14, 3), V + 1.2 * fbm(h, w, 14, 3), 2.1, 1.25, seed + 31)
    col_g = palette(np.clip(id4 * 0.9 + 0.2 * fbm(h, w, 30, 3), 0, 1), grey)
    gv_ = 1 - smooth(0.02, 0.13, e4)
    col_g = col_g * (1 - 0.38 * gv_[..., None]) + np.array([104, 110, 114], np.float32) * 0.38 * gv_[..., None]
    col_g += (fbm(h, w, 9, 4) * 26)[..., None]
    rust = smooth(0.90, 0.97, id4) * smooth(0.0, 0.3, fbm(h, w, 60, 3))
    col_g = col_g * (1 - 0.7 * rust[..., None]) + np.array([92, 136, 186], np.float32) * 0.7 * rust[..., None]
    band = band * 0.88
    col = col * (1 - band[..., None]) + col_g * band[..., None]

    col += (fbm(h, w, 4, 3) * 5.0 + r.standard_normal((h, w)).astype(np.float32) * 1.2)[..., None]
    col = cv2.GaussianBlur(col, (0, 0), 0.7)
    if r.random() < 0.5: col = col[::-1]
    return np.clip(col, 0, 255)

def marble_palettes(src, mask):
    """Tone ranges sampled from the photo: cream field, almond fragments, grey band."""
    px = src[mask > 0]
    lum = px @ np.array([0.114, 0.587, 0.299], np.float32)
    sat = px.max(1) - px.min(1)
    order = np.argsort(lum)
    pick = lambda lo, hi: px[order[int(lo * len(px)):int(hi * len(px))]].mean(0)
    cream = [pick(0.55, 0.65), pick(0.70, 0.80), pick(0.84, 0.92), pick(0.93, 0.98)]
    warm = px[sat > np.percentile(sat, 55)]; wl = warm @ np.array([0.114, 0.587, 0.299], np.float32); wo = np.argsort(wl)
    wp = lambda lo, hi: warm[wo[int(lo * len(warm)):int(hi * len(warm))]].mean(0)
    almond = [c + np.array([-5, 1, 7], np.float32) for c in (wp(0.12, 0.22), wp(0.3, 0.45), wp(0.55, 0.7), wp(0.8, 0.92))]
    cool = px[sat < np.percentile(sat, 18)]; cl = cool @ np.array([0.114, 0.587, 0.299], np.float32); co = np.argsort(cl)
    cp = lambda lo, hi: cool[co[int(lo * len(cool)):int(hi * len(cool))]].mean(0)
    grey = [cp(0.0, 0.08), cp(0.1, 0.25), cp(0.3, 0.5), cp(0.6, 0.8), cp(0.9, 1.0)]
    return cream, almond, grey

def atlas(tiles, grout_bgr):
    th, tw = TILE_H * PX, TILE_W * PX
    img = np.zeros((ROWS * th, COLS * tw, 3), np.float32)
    bump = np.ones((ROWS * th, COLS * tw), np.float32)
    k = 0
    for r in range(ROWS):
        for c in range(COLS):
            img[r * th:(r + 1) * th, c * tw:(c + 1) * tw] = tiles[k]; k += 1
    for r in range(ROWS + 1):
        y = r * th
        img[max(y - GROUT_PX // 2, 0):y + GROUT_PX // 2 + GROUT_PX % 2] = grout_bgr
        bump[max(y - GROUT_PX // 2 - 1, 0):y + GROUT_PX // 2 + 1] = 0
    for c in range(COLS + 1):
        x = c * tw
        img[:, max(x - GROUT_PX // 2, 0):x + GROUT_PX // 2 + GROUT_PX % 2] = grout_bgr
        bump[:, max(x - GROUT_PX // 2 - 1, 0):x + GROUT_PX // 2 + 1] = 0
    return img, cv2.GaussianBlur(bump, (0, 0), 0.8)

# ---------------------------------------------------------------- noise helpers
def fbm(h, w, base, octaves=5, persistence=0.5, stretch=(1, 1)):
    out = np.zeros((h, w), np.float32); amp = 1.0; tot = 0
    for o in range(octaves):
        gh = max(int(h / (base * stretch[0]) * 2 ** o), 2); gw = max(int(w / (base * stretch[1]) * 2 ** o), 2)
        g = rng.standard_normal((gh, gw)).astype(np.float32)
        g = np.pad(g, 2, mode='wrap')                    # keeps the result tileable
        up = cv2.resize(g, (int(w * (gw + 4) / gw), int(h * (gh + 4) / gh)), interpolation=cv2.INTER_CUBIC)
        oy, ox = (up.shape[0] - h) // 2, (up.shape[1] - w) // 2
        out += amp * up[oy:oy + h, ox:ox + w]; tot += amp; amp *= persistence
    return out / tot

def floor_tile():
    h, w = TILE_H * PX, TILE_W * PX
    base = np.array([163, 178, 186], np.float32)            # BGR light warm greige
    cloud = fbm(h, w, 260, 4)
    mid = fbm(h, w, 60, 4)
    fine = fbm(h, w, 6, 3)
    speck = rng.standard_normal((h, w)).astype(np.float32)
    v = 7.0 * cloud + 4.5 * mid + 3.0 * fine + 1.6 * speck
    img = base + v[..., None] * np.array([1.0, 1.0, 0.96], np.float32)
    img += (fbm(h, w, 180, 3) * 3.0)[..., None] * np.array([-1.0, 0.1, 0.8], np.float32)   # warm/cool drift
    return np.clip(img, 0, 255), (0.5 + 0.25 * fine + 0.2 * speck)

def wood(h_cm=120, w_cm=60):
    h, w = h_cm * PX, w_cm * PX
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    warp = fbm(h, w, 500, 3, stretch=(2.0, 0.6)) * 55 + fbm(h, w, 120, 3, stretch=(3.0, 0.5)) * 3.5
    rings = xx + warp
    period = 34.0
    t = (rings / period) % 1.0
    ring = np.exp(-((t - 0.5) ** 2) / 0.035)               # darker late-wood bands
    grain = fbm(h, w, 5, 3, stretch=(14, 1))               # fine fibres along the grain
    pores = (fbm(h, w, 2.2, 2, stretch=(9, 1)) > 0.55).astype(np.float32)
    tone = fbm(h, w, 400, 3, stretch=(2.5, 1))
    light = np.array([72, 140, 197], np.float32)           # BGR honey oak
    dark = np.array([46, 104, 162], np.float32)
    k = np.clip(0.36 * ring + 0.22 * (grain + 0.5) + 0.14 * tone + 0.1, 0, 1)[..., None]
    img = light * (1 - k) + dark * k
    img -= pores[..., None] * np.array([9, 16, 20], np.float32)
    return np.clip(img, 0, 255), np.clip(0.6 - 0.25 * ring - 0.35 * pores + 0.1 * grain, 0, 1)

if __name__ == '__main__':
    photo, out = sys.argv[1], sys.argv[2]
    src, mask = rectified_sample(photo)
    cv2.imwrite(out + '/_marble_sample.jpg', src * mask[..., None])
    pal = marble_palettes(src, mask)
    tiles = [marble_tile(100 + i, pal) for i in range(COLS * ROWS)]
    img, bump = atlas(tiles, np.array([168, 186, 196], np.float32))
    cv2.imwrite(out + '/wall_marble.jpg', np.clip(img, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 92])
    cv2.imwrite(out + '/wall_marble_bump.png', (bump * 255).astype(np.uint8))

    ft = [floor_tile() for _ in range(COLS * ROWS)]
    img, bump = atlas([t[0] for t in ft], np.array([150, 162, 168], np.float32))
    micro = np.vstack([np.hstack([ft[r * COLS + c][1] for c in range(COLS)]) for r in range(ROWS)])
    cv2.imwrite(out + '/floor_cliff.jpg', np.clip(img, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 92])
    cv2.imwrite(out + '/floor_cliff_bump.png', (np.clip(bump * (0.8 + 0.2 * micro), 0, 1) * 255).astype(np.uint8))

    img, bump = wood()
    cv2.imwrite(out + '/wood_34.jpg', img.astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 93])
    cv2.imwrite(out + '/wood_34_bump.png', (bump * 255).astype(np.uint8))
    print('textures written to', out)
