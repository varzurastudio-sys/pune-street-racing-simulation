"""Run once in the editor:  Tools > Execute Python Script > Content/Python/setup_project.py
Imports SourceAssets/*.glb, enables Nanite, makes the weather parameter collection and builds /Game/Maps/VimanNagar."""
import os, unreal
SRC = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), 'SourceAssets')
tools, lib = unreal.AssetToolsHelpers.get_asset_tools(), unreal.EditorAssetLibrary

def bring(name, dest):
    t = unreal.AssetImportTask(); t.filename = os.path.join(SRC, name); t.destination_path = dest; t.automated = True; t.replace_existing = True; t.save = True
    tools.import_asset_tasks([t]); return list(t.imported_object_paths)

def assets(folder, cls):
    return [a for a in (lib.load_asset(p) for p in lib.list_assets(folder, recursive=True)) if isinstance(a, cls)]

def flat(folder, cls):                       # importers may nest meshes in sub-folders: move them to the paths the C++ expects
    for a in assets(folder, cls):
        want = f'{folder}/{a.get_name()}'
        if a.get_path_name().split('.')[0] != want: lib.rename_asset(a.get_path_name().split('.')[0], want)

for f, d in (('City_1.glb', '/Game/City'), ('City_2.glb', '/Game/City'), ('RaceBarriers.glb', '/Game/RaceBarriers'), ('Tree.glb', '/Game/Foliage'), ('Traffic.glb', '/Game/Traffic'), ('Wheel.glb', '/Game/Vehicles'), ('SK_Altroz.glb', '/Game/Vehicles')): bring(f, d)
for d in ('/Game/City', '/Game/RaceBarriers', '/Game/Foliage', '/Game/Traffic', '/Game/Vehicles'): flat(d, unreal.StaticMesh)
flat('/Game/Vehicles', unreal.SkeletalMesh)

sk = lib.load_asset('/Game/Vehicles/SK_Altroz')
if sk:
    e = sk.get_bounds().box_extent
    if e.x < e.y: unreal.log_error('SK_Altroz is not facing +X: re-import with a 90 degree yaw offset before driving.')
    if not sk.get_editor_property('physics_asset'): unreal.log_error('SK_Altroz has no Physics Asset: right-click it > Create > Physics Asset, keep one box on Root and delete the wheel bodies.')
else: unreal.log_error('SK_Altroz missing: rename the imported skeletal mesh to /Game/Vehicles/SK_Altroz.')

sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
for m in assets('/Game/City', unreal.StaticMesh) + assets('/Game/RaceBarriers', unreal.StaticMesh):
    n = m.get_editor_property('nanite_settings'); n.enabled = True; m.set_editor_property('nanite_settings', n)
    m.get_editor_property('body_setup').set_editor_property('collision_trace_flag', unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE); lib.save_loaded_asset(m)

if not lib.does_asset_exist('/Game/Materials/MPC_Weather'):
    c = tools.create_asset('MPC_Weather', '/Game/Materials', unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew()); ps = []
    for n in ('Wetness', 'Night'): p = unreal.CollectionScalarParameter(); p.set_editor_property('parameter_name', n); p.set_editor_property('default_value', 0.0); ps.append(p)
    c.set_editor_property('scalar_parameters', ps); lib.save_loaded_asset(c)

# --- materials: built from SourceAssets/materials.json so vertex tint, wetness, night glow, paint and lamps all work -----------------------
import json
ML, MP, X = unreal.MaterialEditingLibrary, unreal.MaterialProperty, unreal
SPEC = json.load(open(os.path.join(SRC, 'materials.json'))); TEX = {}
def texture(name, normal=False, linear=False):
    if not name: return None
    if name not in TEX:
        bring('Textures/' + name, '/Game/Textures'); t = lib.load_asset('/Game/Textures/' + name.rsplit('.', 1)[0])
        if normal: t.set_editor_property('compression_settings', X.TextureCompressionSettings.TC_NORMALMAP); t.set_editor_property('srgb', False); t.set_editor_property('flip_green_channel', True)   # glTF normals are +Y up
        elif linear: t.set_editor_property('compression_settings', X.TextureCompressionSettings.TC_MASKS); t.set_editor_property('srgb', False)
        lib.save_loaded_asset(t); TEX[name] = t
    return TEX[name]

def build(name, d, mpc):
    path = '/Game/Materials/' + name
    if lib.does_asset_exist(path): lib.delete_asset(path)
    m = tools.create_asset(name, '/Game/Materials', X.Material, X.MaterialFactoryNew()); m.set_editor_property('two_sided', d['two']); car = name == 'CarBody'
    if d['mode'] == 'MASK': m.set_editor_property('blend_mode', X.BlendMode.BLEND_MASKED); m.set_editor_property('opacity_mask_clip_value', d['cut'])
    if d['mode'] == 'BLEND': m.set_editor_property('blend_mode', X.BlendMode.BLEND_TRANSLUCENT); m.set_editor_property('translucency_lighting_mode', X.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    if name == 'CarBody' or name == 'CarTrim' or name == 'CarWheel': m.set_editor_property('used_with_skeletal_mesh', True)
    elif d['mode'] != 'BLEND': m.set_editor_property('used_with_nanite', True)
    if name in ('M_Leaves', 'M_Bark'): m.set_editor_property('used_with_instanced_static_meshes', True)
    node = lambda c, y=0: ML.create_material_expression(m, c, -600, y)
    def link(a, ao, b, bi): ML.connect_material_expressions(a, ao, b, bi)
    def op(c, a, b, ao='', bo=''): n = node(c); link(a, ao, n, 'A'); link(b, bo, n, 'B'); return n
    def const(v): n = node(X.MaterialExpressionConstant); n.set_editor_property('r', v); return n
    def vec(r, g, b): n = node(X.MaterialExpressionConstant3Vector); n.set_editor_property('constant', X.LinearColor(r, g, b, 1)); return n
    def scalar(p, v): n = node(X.MaterialExpressionScalarParameter); n.set_editor_property('parameter_name', p); n.set_editor_property('default_value', v); return n
    def sample(t, kind=X.MaterialSamplerType.SAMPLERTYPE_COLOR): n = node(X.MaterialExpressionTextureSample); n.set_editor_property('texture', t); n.set_editor_property('sampler_type', kind); return n
    def weather(p): n = node(X.MaterialExpressionCollectionParameter); n.set_editor_property('collection', mpc); n.set_editor_property('parameter_name', p); return n
    out = lambda n, o, p: ML.connect_material_property(n, o, p)
    col, tx = vec(*d['color']), None
    if d['base']: tx = sample(texture(d['base'])); col = op(X.MaterialExpressionMultiply, col, tx, '', 'RGB')
    if d['vcol']: col = op(X.MaterialExpressionMultiply, col, node(X.MaterialExpressionVertexColor))
    if tx and d['mode'] == 'MASK': out(tx, 'A', MP.MP_OPACITY_MASK)
    if tx and d['mode'] == 'BLEND': out(tx, 'A', MP.MP_OPACITY)
    if d['normal']: out(sample(texture(d['normal'], normal=True), X.MaterialSamplerType.SAMPLERTYPE_NORMAL), 'RGB', MP.MP_NORMAL)
    if car:
        MSK = X.MaterialSamplerType.SAMPLERTYPE_MASKS; mk = sample(texture('T_CarMask.png', linear=True), MSK); paint = node(X.MaterialExpressionVectorParameter); paint.set_editor_property('parameter_name', 'Paint'); paint.set_editor_property('default_value', X.LinearColor(.376, .002, .007, 1))
        shade = op(X.MaterialExpressionMultiply, paint, op(X.MaterialExpressionDivide, mk, const(.72), 'G')); mix = node(X.MaterialExpressionLinearInterpolate); link(col, '', mix, 'A'); link(shade, '', mix, 'B'); link(mk, 'R', mix, 'Alpha'); col = mix
        mr = sample(texture(d['mr'], linear=True), MSK); out(mr, 'G', MP.MP_ROUGHNESS); out(mr, 'B', MP.MP_METALLIC); m.set_editor_property('shading_model', X.MaterialShadingModel.MSM_CLEAR_COAT); out(const(1), '', MP.MP_CUSTOM_DATA0); out(const(.04), '', MP.MP_CUSTOM_DATA1)
        em = sample(texture(d['emissive'], linear=True), MSK); side = node(X.MaterialExpressionComponentMask); lp = node(X.MaterialExpressionLocalPosition)
        for c, v in (('r', False), ('g', True), ('b', False), ('a', False)): side.set_editor_property(c, v)
        link(lp, '', side, ''); right = node(X.MaterialExpressionSaturate); link(op(X.MaterialExpressionMultiply, side, const(100)), '', right, ''); ind = node(X.MaterialExpressionLinearInterpolate); link(scalar('IndL', 0), '', ind, 'A'); link(scalar('IndR', 0), '', ind, 'B'); link(right, '', ind, 'Alpha')
        def glow(ch, tint, par, k, idle): return op(X.MaterialExpressionMultiply, op(X.MaterialExpressionMultiply, vec(*tint), em, '', ch), op(X.MaterialExpressionAdd, const(idle), op(X.MaterialExpressionMultiply, par, const(k))))
        e = op(X.MaterialExpressionAdd, glow('R', (1, .03, .015), scalar('Brake', 0), 60, 2), glow('G', (.95, .97, 1), scalar('Head', 0), 60, 3)); out(op(X.MaterialExpressionAdd, e, op(X.MaterialExpressionAdd, glow('R', (1, .38, .02), ind, 50, 0), glow('G', (1, .38, .02), ind, 50, 0))), '', MP.MP_EMISSIVE_COLOR)
    else:
        rough = node(X.MaterialExpressionLinearInterpolate); link(const(d['rough']), '', rough, 'A'); link(const(min(d['rough'], .16)), '', rough, 'B'); link(weather('Wetness'), '', rough, 'Alpha'); out(rough, '', MP.MP_ROUGHNESS); out(const(d['metal']), '', MP.MP_METALLIC)
        dark = node(X.MaterialExpressionLinearInterpolate); link(const(1), '', dark, 'A'); link(const(.62), '', dark, 'B'); link(weather('Wetness'), '', dark, 'Alpha'); col = op(X.MaterialExpressionMultiply, col, dark)
        if name.startswith('M_City') and d['mode'] == 'OPAQUE':          # procedural noise in world space: blotches and grain that hide texture tiling
            for scale, lo, hi in ((.002, .72, 1.18), (.03, .88, 1.1)): nz = node(X.MaterialExpressionNoise); nz.set_editor_property('scale', scale); nz.set_editor_property('levels', 2); nz.set_editor_property('quality', 1); nz.set_editor_property('output_min', lo); nz.set_editor_property('output_max', hi); col = op(X.MaterialExpressionMultiply, col, nz)
        if d['emissive']: out(op(X.MaterialExpressionMultiply, sample(texture(d['emissive'])), op(X.MaterialExpressionMultiply, weather('Night'), const(6)), 'RGB'), '', MP.MP_EMISSIVE_COLOR)
    out(col, '', MP.MP_BASE_COLOR); ML.recompile_material(m); lib.save_loaded_asset(m); return m

mpc = lib.load_asset('/Game/Materials/MPC_Weather'); MADE = {n: build(n, d, mpc) for n, d in SPEC.items()}
def slot_key(slot): return next((n for n in sorted(MADE, key=len, reverse=True) if n.lower() in str(slot).lower()), None)
missing = 0
for folder in ('/Game/City', '/Game/RaceBarriers', '/Game/Foliage', '/Game/Traffic', '/Game/Vehicles'):
    for a in assets(folder, unreal.StaticMesh):
        for i, sm in enumerate(a.static_materials):
            k = slot_key(sm.material_slot_name) or slot_key(sm.material_interface.get_name() if sm.material_interface else '')
            if k: a.set_material(i, MADE[k])
            else: missing += 1
        lib.save_loaded_asset(a)
if sk:
    ms = list(sk.materials)
    for sm in ms:
        k = slot_key(sm.material_slot_name)
        if k: sm.set_editor_property('material_interface', MADE[k])
        else: missing += 1
    sk.set_editor_property('materials', ms); lib.save_loaded_asset(sk)
if missing: unreal.log_error(f'{missing} material slots did not match materials.json: assign them by hand from /Game/Materials.')

lv, ac = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem), unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
lv.new_level('/Game/Maps/VimanNagar')
for folder, tag in (('/Game/City', None), ('/Game/RaceBarriers', 'RaceOnly')):
    for m in assets(folder, unreal.StaticMesh):
        a = ac.spawn_actor_from_object(m, unreal.Vector(0, 0, 0)); a.set_folder_path(folder.split('/')[-1]); a.set_actor_label(m.get_name())
        if tag: a.set_editor_property('tags', [tag]); a.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)
lv.save_current_level(); unreal.log('Pune Street Drive: map built. Press Play.')
