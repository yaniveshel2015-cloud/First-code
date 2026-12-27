"""Repack viewer/assets/model.glb into files that any static host serves as ordinary page resources.

    python pack_web_model.py ../viewer/assets/model.glb ../viewer/assets

Writes model.json (the glTF document; the geometry buffer is the base64 string "bin") and one
tex_<name>.jpg per texture. viewer.js puts the two back together in memory. A .glb is often
served as a download instead, which the page then cannot load for every visitor.
"""
import base64
import json
import os
import struct
import sys


def main(src, out_dir):
    raw = open(src, 'rb').read()
    n = struct.unpack('<I', raw[12:16])[0]
    doc = json.loads(raw[20:20 + n])
    off = 20 + n
    bn = struct.unpack('<I', raw[off:off + 4])[0]
    data = raw[off + 8:off + 8 + bn]

    def view_bytes(v):
        start = v.get('byteOffset', 0)
        return data[start:start + v['byteLength']]

    # textures become files of their own
    image_views = set()
    for im in doc.get('images', []):
        v = im.pop('bufferView')
        image_views.add(v)
        name = 'tex_' + im['name'] + '.jpg'
        open(os.path.join(out_dir, name), 'wb').write(view_bytes(doc['bufferViews'][v]))
        im['uri'] = name

    # the rest of the buffer (geometry), repacked without the image bytes
    out, remap, views = bytearray(), {}, []
    for i, v in enumerate(doc['bufferViews']):
        if i in image_views:
            continue
        out += b'\0' * (-len(out) % 4)
        nv = dict(v, byteOffset=len(out))
        out += view_bytes(v)
        remap[i] = len(views)
        views.append(nv)
    doc['bufferViews'] = views
    for a in doc['accessors']:
        if 'bufferView' in a:
            a['bufferView'] = remap[a['bufferView']]
    doc['buffers'] = [{'byteLength': len(out)}]
    doc['bin'] = base64.b64encode(bytes(out)).decode('ascii')

    path = os.path.join(out_dir, 'model.json')
    json.dump(doc, open(path, 'w'), separators=(',', ':'))
    print(f'{path}: {os.path.getsize(path) // 1024} KiB, geometry {len(out) // 1024} KiB, {len(image_views)} textures')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
