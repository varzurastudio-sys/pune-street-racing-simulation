"""Post-process ue5/SourceAssets: pulls textures out to Textures/, writes materials.json (read by setup_project.py), drops them from the GLBs,
packs vertex colours to 8 bit and rounds positions to 1 mm.   usage: python3 tools/pack_ue_assets.py ue5/SourceAssets shared/car/altroz_mask.png"""
import sys, os, io, json, struct, shutil, hashlib, numpy as np
from PIL import Image
D, MASK = sys.argv[1:3]; T = D + '/Textures'; os.makedirs(T, exist_ok=True); mats = {}; seen = {}
CT = {5126: 'f4', 5125: 'u4', 5123: 'u2', 5121: 'u1'}; NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
for f in ('City_1', 'City_2', 'RaceBarriers', 'SK_Altroz', 'Traffic', 'Tree', 'Wheel'):
    p = f'{D}/{f}.glb'; b = open(p, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20 + n]); B = b[28 + n:]; bv = J['bufferViews']
    if any('extras' in m and m['extras'].get('packed') for m in J.get('materials', [])): print(f, 'already packed'); continue
    view = lambda i: B[bv[i].get('byteOffset', 0):bv[i].get('byteOffset', 0) + bv[i]['byteLength']]
    def tex(ref):
        if not ref: return None
        d = view(J['images'][J['textures'][ref['index']]['source']]['bufferView']); h = hashlib.md5(d).hexdigest()[:8]
        if h not in seen:
            im = Image.open(io.BytesIO(d)); a = im.mode == 'RGBA' and im.getextrema()[3][0] < 250; seen[h] = f'T_{f}_{len(seen):02d}' + ('.png' if a or im.width < 200 else '.jpg')
            im.convert('RGBA' if a else 'RGB').save(f'{T}/{seen[h]}', **({} if seen[h].endswith('png') else {'quality': 90, 'subsampling': 0}))
        return seen[h]
    colour = {pr['material'] for m in J['meshes'] for pr in m['primitives'] if 'COLOR_0' in pr['attributes']}
    for i, m in enumerate(J['materials']):
        g = m.get('pbrMetallicRoughness', {}); mats[m['name']] = dict(base=tex(g.get('baseColorTexture')), normal=tex(m.get('normalTexture')), emissive=tex(m.get('emissiveTexture')), mr=tex(g.get('metallicRoughnessTexture')), color=g.get('baseColorFactor', [1, 1, 1, 1])[:3], rough=g.get('roughnessFactor', 1), metal=g.get('metallicFactor', 1), mode=m.get('alphaMode', 'OPAQUE'), cut=m.get('alphaCutoff', .5), two=m.get('doubleSided', False), vcol=i in colour)
    out = bytearray(); views = []
    def put(a, target=None):
        while len(out) % 4: out.append(0)
        views.append({'buffer': 0, 'byteOffset': len(out), 'byteLength': len(a), **({'target': target} if target else {})}); out.extend(a); return len(views) - 1
    col = {pr['attributes']['COLOR_0'] for m in J['meshes'] for pr in m['primitives'] if 'COLOR_0' in pr['attributes']}; pos = {pr['attributes']['POSITION'] for m in J['meshes'] for pr in m['primitives']}
    nor = {pr['attributes']['NORMAL'] for m in J['meshes'] for pr in m['primitives']}; idx = {pr['indices'] for m in J['meshes'] for pr in m['primitives'] if 'indices' in pr}
    for i, a in enumerate(J['accessors']):
        v, dt, c = bv[a['bufferView']], np.dtype(CT[a['componentType']]), NC[a['type']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0); st = v.get('byteStride', dt.itemsize * c)
        x = np.lib.stride_tricks.as_strided(np.frombuffer(B, 'u1', offset=o), (a['count'], dt.itemsize * c), (st, 1)).copy().view(dt)
        if i in col and dt == 'f4': y = np.full((len(x), 4), 255, 'u1'); y[:, :3] = np.clip(np.round(x[:, :3] * 255), 0, 255); x = y; a.update(componentType=5121, normalized=True, type='VEC4'); a.pop('min', 0); a.pop('max', 0)
        elif i in pos: x = (np.round(x * 1024) / 1024).astype('f4'); a['min'], a['max'] = x.min(0).tolist(), x.max(0).tolist()
        elif i in nor: x = (np.round(x * 256) / 256).astype('f4'); x /= np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-9)
        a['bufferView'] = put(x.tobytes(), 34963 if i in idx else 34962 if (i in col or i in pos or i in nor) else None); a.pop('byteOffset', 0)
    J['bufferViews'] = views; J['materials'] = [{'name': m['name'], 'doubleSided': m.get('doubleSided', False), 'pbrMetallicRoughness': {'baseColorFactor': m.get('pbrMetallicRoughness', {}).get('baseColorFactor', [1, 1, 1, 1])}, 'extras': {'packed': 1}} for m in J['materials']]
    for k in ('images', 'textures', 'samplers'): J.pop(k, 0)
    while len(out) % 4: out.append(0)
    J['buffers'] = [{'byteLength': len(out)}]; j = json.dumps(J, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4)
    open(p, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(j) + len(out)) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(out), b'BIN\0') + out); print(f, len(b) >> 20, '->', (28 + len(j) + len(out)) / 1e6, 'MB')
if mats: shutil.copy(MASK, T + '/T_CarMask.png'); json.dump(mats, open(D + '/materials.json', 'w'), indent=1); print(len(mats), 'materials', len(seen), 'textures')
