# Pune Street Drive: Viman Nagar

Two builds share one map file, `shared/viman_nagar.json`.

| Build | State |
|---|---|
| `web/` browser game | Playable and tested headlessly. Free drive, time trial, race, replay, four weathers. |
| `ue5/` Unreal Engine 5.5 project | C++ source, config, assets and setup script. **Never opened or compiled**: no Unreal Engine was available. Expect to fix some errors on first build. No packaged .exe. |

## Play the browser build
`python3 play.py`, in Chrome, Edge or Firefox with a graphics card. (Opening index.html directly does not work: browsers block modules from files.)

Keys: W/S or up/down throttle and brake (hold brake to reverse), A/D steer, Space handbrake, C camera, L lights, R recover, Esc pause. The rest are listed in the pause menu.

## Set up the Unreal project (Windows)
1. Install Unreal Engine 5.5 and Visual Studio 2022 with "Game development with C++".
2. Right-click `ue5/PuneStreetDrive.uproject` > Generate Visual Studio project files. Build *Development Editor / Win64*, then open the project. A missing-map warning is expected the first time.
3. Tools > Execute Python Script > `Content/Python/setup_project.py`. It imports the models, builds materials, enables Nanite and creates `/Game/Maps/VimanNagar`. Read the Output Log: it reports anything it could not match.
4. Check `SK_Altroz`: it must face +X and have a Physics Asset with one box on `Root` and no wheel bodies.
5. Open the map and press Play. Package with Platforms > Windows > Package Project.

Keys: W/S, A/D, Space, C camera, L lights, Z/X indicators, Q/E gears, R recover, T weather, M menu, Enter.

Not in the Unreal version yet: sound, replay, cinematic replay cameras, settings screen, pedestrians, cockpit interior, working signal lamps, puddles and rain particles, road-rule scoring. All of these except a true cinematic camera path exist in the browser build.

## Structure
- `web/js`: physics (240 Hz car model), world (map and collision), ai, city (geometry), textures, vehicles, carview, traffic, env (weather), audio, main (modes, HUD, menus)
- `ue5/Source/PuneStreetDrive`: MapSubsystem, VehiclePawn, AIDriver, GameMode, Traffic, Weather, HUD
- `tools`: fetch_overture.py > bake_map.py > (web) > export_ue_assets.cjs > pack_ue_assets.py; build_car.py makes the player's car, build_kwid.py the traffic car, build_bus.py the city bus, build_light.py the auto-rickshaw, scooter and motorcycle, build_people.py the pedestrians, all with vehicle_kit.py (see Vehicle models) and relief.py; rohan_patch.py is applied by bake_map.py
- `tests`: `node tests/physics.test.mjs`; `node tests/game.test.cjs race|free|ui` (needs Playwright; set CHROME to your browser path)

## Vehicle models
All vehicles are made by scripts with `tools/vehicle_kit.py` (needs `pip install bpy numpy pillow scipy scikit-image shapely meshoptimizer`). For a new vehicle, add parts to a `Kit` and it gets the same treatment:
- `box`, `prism`, `text`: Blender Bevel modifier, 3 to 5 segments. `lathe`, `tube`, `blob`: wheels, rails and curved panels. Normals are weighted by face area.
- `Relief.gap` and `panel`: door seams, inset glass and recessed lamps as real geometry on the traced car and bus bodies
- `PAL`: paint, rubber, glass, chrome, brushed metal and so on. One packed texture holds clear coat, roughness and metalness.
- `detail`: bakes occlusion (door gaps, wheel arches, mechanical parts) and tyre-tread coordinates into each vertex
- `lods`: three levels of detail (`Name`, `Name_LOD1`, `Name_LOD2`), plus an optional hand-made fourth. In the game, shadows always use the lightest of the three.

Then list the vehicle in `NODE` in `web/js/vehicles.js`. The bodies are approximations from the reference sheets, not manufacturer CAD.

## Procedural materials
`web/js/noise.js` makes two small tiling textures at load: one of fractal and Perlin noise, one of Voronoi cells and scratches. Shaders read them by world or body position, so patterns do not repeat with the texture tiles and fine detail fades out with distance.
- `finish` (vehicles): paint flakes, scratches, plastic grain, tyre tread, glass smudges, dust that gathers low down and in gaps. It reads the packed map to tell paint, glass, plastic and rubber apart, so new vehicles made with the kit need no extra work.
- `grain` (cockpit), `weather` (walls: stains, damp, cracks), `wetPatch` in `city.js` (roads: patches, two sizes of cracks, rain), `leafy` and `bark` (trees)
- Low quality keeps only dust and baked occlusion on vehicles. These shaders are browser only: the Unreal project gets the same base, roughness and clear-coat maps without the noise layers.

## Normal maps
All are tangent space with green pointing up (OpenGL style), which three.js and glTF expect; `setup_project.py` flips green for Unreal.
- **Baked onto the car bodies** (`tools/relief.py`): shut lines, lamp ribs, grille mesh, body creases. They come from height fields traced on the reference sheets, not from scanned or sculpted high-poly models. Altroz and Kwid 2048 x 2560, bus 2048 x 2620. All three levels of detail share the map. The clear coat uses it too
- **Detail layers** (`surfTex` in `noise.js`): one array texture of six 1024 layers with their own mip chains: tyre tread, tyre sidewall, stitched leather, lamp lens, cement plaster, cast concrete. Tyres, auto and two-wheeler seats and lamps, and the cockpit seats read it through a tangent frame built from screen derivatives
- **Streets and buildings** (`textures.js`): asphalt and facades are 2048 on high and ultra and 1024 on medium; paving, walls and roofs 1024; potholes, patches, covers, gratings and road paint 512. Low skips the detail layers
- Gully gratings along the kerbs are decoration at even spacing, not surveyed positions. The brand on the tyres is made up


## Pedestrians
`tools/build_people.py` models eight figures from rounded volumes, with no scans or photos and no real person as a model: office worker, man in a polo shirt, student with backpack, woman in kurta and dupatta, woman in a sari, college student, elder in kurta pyjama and cap, school child. Output is `web/assets/people.glb`: 15,000, 5,600 and 1,500 triangles by distance, 13 joints each.
`web/js/people.js` gives every person skin, cloth colour and pattern (plain, check, stripe, print, woven) when they appear, and drives the walk: hip, knee and ankle angles over a step, with step length matched to walking speed so that feet stay close to where they land. About one in four stands, looking at a phone or talking in a pair. They turn their head and step aside when the car comes close.
Number of people: 14 low, 22 medium, 28 high, 34 ultra. Limits: faces are simple and do not move, cloth follows the joints and is not simulated, and people are not solid: they step aside, but a car can still pass through them.

## Geography: what is real and what is not
Origin: 10 Biz Park, 18.5752 N, 73.9098 E. 1 unit = 1 m, true orientation.

**From open data (Overture Maps 2026-12-16):** road centrelines, names, one-way flags, building footprints, most signal locations. Not surveyed on site.

**Inferred**
- 10 Biz Park's footprint (absent from the open data; placed from its mapped driveway). Its front and east side are modelled from your photos, which show six storeys. Metre heights are scaled from the photo. The west side is a mirror of the east, and the back is a guess
- Symbiosis Law School: the outline is an unnamed building inside the mapped "Symbiosis International" plot. Its main front, facing Airport New Road, is modelled from your three photos. Metre heights, portico depth and the north and east window layouts are estimates. The south side, on Symbiosis Law School Road, is a likeness modelled by eye from your Street View screenshot; its far (east) third, the porch and the exact gate and wall positions are estimates
- Rohan Mithila: outlines and names are from OpenStreetMap. The front on Airport New Road (block 2) is modelled from your two photos; that the photos show this block is inferred from the hedged median and the corner. The exact bay pattern, all other sides, the fence line and the gate cabin's position are estimates. Block 1 uses the same style without a photo. The building mapped as "Upper Parijat" on Symbiosis Law School Road is also built as Rohan Mithila, on your identification; the matching block opposite joins four small mapped footprints into one, and the block west of that joins two more
- Flats and shops opposite 10 Biz Park: the outline is mapped. The front is a likeness modelled by eye from your Street View screenshot, with ten residential storeys counted above the shops. Metre heights, the number of towers across the front, and all other sides are estimates. Shop names and the bank are fictional
- Airport New Road / Symbiosis Law School Road junction, west side: the curved flats over shops and the glass office are likenesses modelled by eye from your Street View screenshot, on mapped outlines. The shop podium's outline, the office height (28 m), and the sides not in the photo are estimates. Shop names are fictional
- West Avenue north of the bend: the mapped road is a narrow unnamed street; its name, 11 m width, footpaths, wall, red
  fence, lamps and pavilion follow your Street View screenshot by eye
- Symbiosis Law School Road beside 10 Biz Park (dental shop corner): the shops use two mapped sheds moved up to the
  footpath, by eye from your two screenshots. The society gate's full name is not readable there, so it says only NIRVANA.
  Shop, gym and clinic names are fictional
- White block under construction west of the towers: not on the map. Its place, 30 x 20 m footprint and 35 m height are by
  eye from your Street View screenshot, it replaces two mapped sheds, and only the street face was visible
- Sun position (`env.js`, `sunAt`): computed for Viman Nagar's latitude and longitude at the clock time shown (mid-March; July for rain).
- Soft shadows (`shadows.js`, Medium and up): percentage-closer soft shadows from two maps. The near one is fine (1 to 2.5 cm a pixel), the far one
  covers the street and is redrawn every third picture. Blur grows with the distance from the caster; the sun is drawn about twice its real width so
  the effect shows. Maps move in whole pixels, so edges stay still while the camera moves. High and Ultra headlights cast shadows at night.
- Under vehicles (`ground.js`, every quality level): share of sky hidden by body, floor pan and tyres, drawn on the road.
- Screen-space light (`lightpass.js`, Medium and up): ambient occlusion on sky light only, short contact shadows, and one bounce of coloured
  light on High and Ultra.
- Car paint (`finish` in `noise.js`): base coat (roughness 0.20 to 0.35, metal by finish, flakes that flash in sun) under a clear coat
  (strength 1, index 1.5, roughness about 0.05 to 0.08, up to 0.12 and more only where scratched or dusty). Lacquer goes on paint, glass and lamps
  by the vehicles' own maps, never on rubber, cloth or matte plastic.
- Vehicle reflections (`reflect.js`, Medium and up): the street round the player's car is drawn live into a small cube, one face at a time.
  Other vehicles share that cube, so far from you their reflections are approximate. Vehicles and people are not reflected. Low reflects the sky only.
- Street openness (`skyvis.js`): how much sky each spot sees, from building outlines and trees, worked out at load.
- The bounced light is an approximation, not ray tracing: it only knows surfaces on screen, plus an average glow from the ground.
- Unreal uses its own lights and the light's source angle, untested
- Normal maps (stone joints, plaster, window frames, shutters, hedges) are computed from the generated textures (`relief` in
  `web/js/textures.js`), not scanned. They are exported to Unreal; the fine grain on plain walls and bark is browser-only
- Procedural noise (`web/js/noise.js`): stains, rain streaks, worn paint, bark and road dust are generated, not surveyed. The
  Unreal materials get a simpler version (two noise layers), untested
- Beveled edges on the player's car, traffic car and bus: outlines traced from your sheets; how far each part stands out or
  sits in is by eye
- City bus: 9.5 m long, scaled from your sheet, which shows only the door side. The right side is the same picture with the
  doors replaced by windows
- West Avenue near the bend, by eye from your two Street View screenshots: Camelot uses its mapped outline, but its height,
  hidden sides and the exact gate position are estimates. The unfinished concrete frame is put on the mapped block at the
  bend because the view lines up; that match is not confirmed. The white shop-and-flats block is **not on the map**: its
  position, size and rear are estimates, and its shop name is fictional
- Rohan Mithila, corner block opposite that plot: identified by you; the outline is mapped. The balcony layout, tree
  positions and heights, fence line, planters and gate cabin are modelled by eye from your Street View screenshot, and
  trees hide most of the east side. The boards on the corner carry fictional names
- Walled corner plot at the east junction of Symbiosis Law School Road: a likeness modelled by eye from your Street View
  screenshot. The junction was identified from the road layout and the road name painted on the image. The two water
  tanks' positions and sizes are by eye (the first replaces a mapped building of unknown type), and the gate position, wall
  height, hall roofs and the red hoarding's length are estimates
- Nearly all building heights: only 83 of 10,816 buildings carry a height or floor count
- Road and footpath widths; the signal at Datta Mandir Chowk, placed from your photo

**Invented, for atmosphere**
- Facades, shop names and signs, trees, lamps, poles, walls, parked vehicles, potholes, patches, breakers, bus stops, stalls, and where direction boards stand. Marathi sign text needs a native reader's check.

**Missing**
- Terrain height (the world is flat) and flyover or underpass levels
- 335,082 square metres of airport and military land, left out on purpose

## Missing assets
- A licensed Altroz model. The current body is a generated approximation textured from your reference sheet: confirm you hold the rights to that image and to the Tata name and badge before any release. Replace it with Settings > Import GLB (web) or `SK_Altroz` (Unreal; bones Root, Wheel_FL, Wheel_FR, Wheel_RL, Wheel_RR).
- Rights to the Renault Kwid, Bajaj RE, Olectra, BYD and PMPML names and badges, and to the Kwid and bus sheets their textures are made from: confirm before any release. In Unreal the traffic Kwid is white only
- Scanned street materials, real facade photography, tree models, scanned people (the pedestrians are modelled by script, see Pedestrians). These are the main gap to photorealism.
- Recorded engine and street sound. The web audio is synthesised.
- Manufacturer data for gear ratios, centre of mass, springs and tyres: estimated.

## Phase status
1. 10 Biz Park section, car, cameras: done in the browser build
2. Wider map, traffic, signals: done in the browser build
3. Racing and AI: done in the browser build
4. Weather, night, sound: done in the browser build
5. Optimisation and packaging: open. Frame rate has not been measured on a real graphics card

## Licences
Map data (c) OpenStreetMap contributors, Overture Maps Foundation; buildings also from Microsoft and Google Open Buildings; ODbL 1.0. three.js: MIT. Mukta and Saira Semi Condensed: SIL OFL 1.1. No Google Maps imagery, textures or map data are included; Street View screenshots supplied by the owner were used as visual references only. Unofficial prototype, not affiliated with Tata Motors, Renault, Bajaj Auto, Rohan Builders or 10 Biz Park.
