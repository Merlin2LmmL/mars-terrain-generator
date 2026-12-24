const WORDS = {
  de: { preset: 'Vorlage', region: 'Region', more: 'Weitere Parameter', make: 'Erzeugen', task: 'Start und Ziel automatisch', place: 'Versetzen', lay: 'Lage', outside: 'Außerhalb des Geländes', move: 'Bewegen', climb: 'Höhe', share: 'Gemessen', natural: 'Oberfläche', height: 'Höhe', hazards: 'Befahrbarkeit', safe: 'sicher', risky: 'riskant',
    impassable: 'unpassierbar', export: 'Exportieren', world: 'Weltname', gravity: 'Marsschwerkraft', write: 'Speichern', dice: 'Neuer Seed', other: 'English', parameters: 'Parameter',
    path: 'Sicherer Weg', direct: 'Luftlinie', rocks: 'Steine', relief: 'Höhenunterschied', real: 'Rauheit im HiRISE-Bereich', contours: 'Höhenlinien',
    preview: 'Vorschau', working: 'Berechnung läuft', nopath: 'Kein sicherer Weg vorhanden', saved: 'Gespeichert: ', writing: 'Dateien werden geschrieben', reset: 'Zurücksetzen',
    offline: 'Keine Verbindung zum Programm', start: 'Start', goal: 'Ziel', testdrive: 'Testfahrt', cutout: 'Ausschnitt', land: 'Landschaft', position: 'Position', ground: ['Regolith', 'Sand', 'Fels', 'Stein'], made: 'Generiert', realplace: 'Realer Ort', onmap: 'Karte öffnen', random: 'Zufälliger Ort',
    useplace: 'Übernehmen', close: 'Schließen', loadmodel: 'Höhenmodell wird geladen', guess: 'geschätzt', pickarea: 'Ort auswählen', loadmap: 'Karte wird geladen', globe: 'Globus', flat: 'Karte', display: 'Darstellung', pictures: 'Bilder', measurements: 'Messdaten',
    viking: 'Viking, Farbe', themis: 'THEMIS, Infrarot bei Tag', shading: 'Schummerung', raise: 'Überhöhung', showmodels: 'HiRISE-Höhenmodelle', search: 'Suche', name: 'Name', nomeasure: 'keine Daten', east: 'O', measured: 'gemessen (HiRISE)', estimated: 'geschätzt aus globalem Höhenmodell', altitude: 'Höhe', slope: 'Neigung', searching: 'Ort wird gesucht',
    nodata: 'Keine Höhendaten an diesem Punkt', camera: 'Kamera', chase: 'Verfolger', front: 'Frontkamera', free: 'Frei', lidar: 'LiDAR', inset: 'Ausschnitt', points: 'Punktwolke', terrain: 'Aus',
    mapped: 'Kartiert', upright: 'Aufrichten', again: 'Zum Start', stop: 'Beenden', speed: 'Tempo', driven: 'Strecke', tilt: 'Neigung', underground: 'Untergrund', softsand: 'weicher Sand',
    arrived: a => `Ziel erreicht nach ${a} m`, tipped: 'Umgekippt', drivekeys: 'Fahren', shift: 'Umschalt', faster: 'Schneller', packed: 'Heruntergeladen: ', loading: 'Generator wird geladen',
    otherversion: (a, b) => `Link aus Version ${a}, berechnet mit ${b}: Das Gelände kann abweichen` },
  en: { preset: 'Preset', region: 'Region', more: 'More parameters', make: 'Generate', task: 'Automatic start and goal', place: 'Move', lay: 'Position', outside: 'Outside the terrain', move: 'Move', climb: 'Altitude', share: 'Measured', natural: 'Surface', height: 'Elevation', hazards: 'Traversability', safe: 'safe', risky: 'risky',
    impassable: 'impassable', export: 'Export', world: 'World name', gravity: 'Mars gravity', write: 'Save', dice: 'New seed', other: 'Deutsch', parameters: 'Parameters',
    path: 'Safe path', direct: 'Straight line', rocks: 'Rocks', relief: 'Height range', real: 'Roughness in HiRISE range', contours: 'Contours',
    preview: 'Preview', working: 'Computing', nopath: 'No safe path', saved: 'Saved: ', writing: 'Writing files', reset: 'Reset',
    offline: 'No connection to the program', start: 'Start', goal: 'Goal', testdrive: 'Test drive', cutout: 'Terrain', land: 'Landscape', position: 'Position', ground: ['regolith', 'sand', 'bedrock', 'rock'], made: 'Generated', realplace: 'Real place', onmap: 'Open map', random: 'Random place',
    useplace: 'Apply', close: 'Close', loadmodel: 'Loading elevation model', guess: 'estimated', pickarea: 'Select a place', loadmap: 'Loading map', globe: 'Globe', flat: 'Map', display: 'Layer', pictures: 'Images', measurements: 'Measurements',
    viking: 'Viking, colour', themis: 'THEMIS, daytime infrared', shading: 'Shaded relief', raise: 'Exaggeration', showmodels: 'HiRISE elevation models', search: 'Search', name: 'Name', nomeasure: 'no data', east: 'E', measured: 'measured (HiRISE)', estimated: 'estimated from global elevation model', altitude: 'elevation', slope: 'slope', searching: 'Searching',
    nodata: 'No elevation data at this point', camera: 'Camera', chase: 'Chase', front: 'Front camera', free: 'Free', lidar: 'LiDAR', inset: 'Inset', points: 'Point cloud', terrain: 'Off',
    mapped: 'Mapped', upright: 'Set upright', again: 'To start', stop: 'Exit', speed: 'Speed', driven: 'Distance', tilt: 'Tilt', underground: 'Ground', softsand: 'soft sand',
    arrived: a => `Goal reached after ${a} m`, tipped: 'Tipped over', drivekeys: 'Drive', shift: 'Shift', faster: 'Faster', packed: 'Downloaded: ', loading: 'Loading generator',
    otherversion: (a, b) => `Link from version ${a}, computed with ${b}: the terrain may differ` },
}
const $ = id => document.getElementById(id)
let lang = localStorage.lang || (navigator.language.startsWith('de') ? 'de' : 'en')
let info, values, base, current = null, view = 'natural'
const t = key => WORDS[lang][key]
const SITE = document.documentElement.dataset.engine === 'browser'      // set by scripts/build_site.py
const num = (v, digits = 1) => v.toLocaleString(lang, { maximumFractionDigits: digits })

// ---------- settings ----------

// Shares are stored as 0 to 1 and shown in percent
const PERCENT = ['rocks', 'sand', 'burial', 'soft', 'bedrock']
function field(key) {
  const f = info.fields[key], box = document.createElement('div'), k = PERCENT.includes(key) ? 100 : 1, tidy = v => +(v * k).toFixed(4)
  box.className = 'field'
  box.dataset.key = key
  box.innerHTML = '<label></label><button class="undo">↺</button><input type="number"><span class="unit"></span><input type="range">'
  const [name, undo] = box.children, [number, range] = box.querySelectorAll('input')
  name.textContent = f[lang]
  name.htmlFor = number.id = 'field_' + key
  undo.title = t('reset')
  box.querySelector('.unit').textContent = k === 100 ? '%' : f.unit
  for (const input of [number, range]) {
    Object.assign(input, { min: tidy(f.lo), max: tidy(f.hi), step: tidy(f.step) })
    input.setAttribute('aria-label', f[lang])
  }
  const show = () => {
    number.value = range.value = tidy(values[key])
    box.classList.toggle('changed', values[key] !== base[key])
  }
  const set = v => {
    if (Number.isNaN(v)) return show()
    values[key] = Math.min(f.hi, Math.max(f.lo, +(v / k).toFixed(6)))
    show()
    if (key === 'size' || key === 'res') coarsen()
    preview()
  }
  range.oninput = () => set(+range.value)
  number.onchange = () => set(parseFloat(number.value))
  undo.onclick = () => set(base[key] * k)
  show()
  return box
}

// Large terrains need a wider grid
const CELLS = SITE ? 2000 : 4000
function coarsen() {
  const least = Math.ceil(values.size / CELLS / 0.005 - 1e-6) * 0.005
  if (values.res < least) {
    values.res = +least.toFixed(3)
    document.querySelector('.field[data-key=res]')?.replaceWith(field('res'))
  }
  tools.fit()
  tools.refresh()
}

// The address holds the seed, the place and all settings that differ from the preset
function writeLink() {
  const q = new URLSearchParams({ seed: values.seed })
  if ($('preset').value !== 'mixed') q.set('preset', $('preset').value)
  for (const k in values) if (k !== 'seed' && values[k] !== base[k]) q.set(k, values[k])
  q.set('version', info.version)
  history.replaceState(null, '', '?' + q.toString().replaceAll('%2C', ','))
}
function readLink() {
  const q = new URLSearchParams(location.search), preset = Object.hasOwn(info.presets, q.get('preset')) ? q.get('preset') : 'mixed'
  base = { ...info.presets[preset].values }
  values = { ...base }
  for (const [k, v] of q) {
    const f = Object.hasOwn(info.fields, k) && info.fields[k]
    if (f && v !== '' && Number.isFinite(+v)) values[k] = Math.min(f.hi, Math.max(f.lo, +v))
    if (k === 'seed' && /^\d{1,15}$/.test(v)) values.seed = +v
    if (k === 'task') values.task = v === 'true'
    if (['start', 'goal'].includes(k) && /^-?\d+(\.\d+)?(,-?\d+(\.\d+)?){1,2}$/.test(v)) values[k] = v
    if (['east', 'north'].includes(k) && Math.abs(+v) <= 1e5) values[k] = +v
    if (k === 'variant' && /^\d{1,3}$/.test(v)) values.variant = +v
    if (k === 'region' && info.regions.includes(v)) values.region = v
    if (k === 'place' && /^\w+(,-?\d+(\.\d+)?){2}$/.test(v)) values.place = v
  }
  const version = q.get('version')
  return { preset, version: /^[\d.]+$/.test(version) ? version : info.version }
}

function build(preset = $('preset').value) {
  document.documentElement.lang = lang
  document.querySelectorAll('[data-t]').forEach(e => { e.textContent = t(e.dataset.t) })
  $('dice').title = t('dice')
  $('lang').textContent = t('other')
  const open = [...document.querySelectorAll('#groups details[open]')].map(d => d.dataset.group)
  $('preset').replaceChildren(...Object.entries(info.presets).map(([k, p]) => new Option(p[lang], k)))
  $('preset').value = preset
  $('region').replaceChildren(...info.regions.map(r => new Option(r[0].toUpperCase() + r.slice(1), r)))
  $('region').value = values.region
  $('seed').value = values.seed
  $('task').checked = values.task
  const inGroup = g => Object.keys(info.fields).filter(k => info.fields[k].group === g).map(field)
  $('main').replaceChildren(...inGroup('main'))
  $('groups').replaceChildren(...Object.keys(info.groups).filter(g => g !== 'main').map(g => {
    const d = document.createElement('details'), s = document.createElement('summary')
    s.textContent = info.groups[g][lang === 'de' ? 0 : 1]
    d.dataset.group = g
    d.hidden = g === 'task' && !values.task
    d.open = open.includes(g)
    d.append(s, ...inGroup(g))
    return d
  }))
  place.refresh()
  tools.refresh()
  facts()
  model?.pins?.forEach(p => p.name())
  draw()
}

$('preset').onchange = () => {
  const keep = { seed: values.seed, region: values.region, size: values.size, res: values.res, place: values.place, task: values.task, start: values.start, goal: values.goal, east: values.east, north: values.north }
  base = { ...info.presets[$('preset').value].values }
  values = { ...base, ...keep }
  build()
  preview()
}
$('task').onchange = () => {
  values.task = $('task').checked
  document.querySelector('[data-group=task]').hidden = !values.task
  if (current && !current.preview) make(false)
}
$('region').onchange = () => { values.region = $('region').value; preview() }
$('seed').onchange = () => { values.seed = Math.max(0, Math.floor(+$('seed').value) || 0); values.variant = 0; $('seed').value = values.seed; preview() }
$('dice').onclick = () => { values.seed = Math.floor(Math.random() * 1e6); values.variant = 0; $('seed').value = values.seed; preview() }
$('lang').onclick = () => { lang = localStorage.lang = lang === 'de' ? 'en' : 'de'; build(); say(current?.preview ? t('preview') : '') }

// Another surface: its terrain lies at the origin and has no poses yet
const fresh = () => Object.assign(values, { east: 0, north: 0, start: '', goal: '', variant: 0 })
// Longitude and latitude x m east and y m north of the centre of a terrain
function spot(s, x = 0, y = 0) {
  const [, lon0, lat0] = s.place.split(',').map(Number), RAD = Math.PI / 180, e = s.east + x, n = s.north + y
  const away = Math.hypot(e, n) * s.scale / 3389500 || 1e-12, b = Math.atan2(e, n), sin = Math.sin(lat0 * RAD), cos = Math.cos(lat0 * RAD), lat = Math.asin(sin * Math.cos(away) + cos * Math.sin(away) * Math.cos(b))
  return { lon: lon0 + Math.atan2(Math.sin(b) * Math.sin(away) * cos, Math.cos(away) - sin * Math.sin(lat)) / RAD, lat: lat / RAD }
}

// ---------- generator: local server or Python in the browser ----------

let worker, calls = 0, loaded = false
const waiting = new Map()
function python(name, ...args) {
  if (!worker) {
    worker = new Worker('worker.js', { type: 'module' })
    worker.onmessage = ({ data }) => { loaded = true; waiting.get(data.id)(data.result); waiting.delete(data.id) }
    worker.onerror = () => { waiting.forEach(done => done({ error: t('offline') })); waiting.clear(); worker = null }
  }
  return new Promise((done, fail) => {
    waiting.set(++calls, r => r.error ? fail(Error(r.error)) : done(r))
    worker.postMessage({ id: calls, name, args })
  })
}
const get = async path => { const r = await fetch(path); if (!r.ok) throw Error(t('offline')); return r }

const engine = SITE ? {
  settings: async () => (await get('settings.json')).json(),
  first: async () => (await get('start/made.json')).json(),
  make: (settings, rough) => python('make', settings, rough),
  plan: (id, settings) => python('plan', id, settings),
  mesh: async id => id === 'start' ? (await get('start/mesh')).arrayBuffer() : (await python('mesh', id)).buffer,
  landscape: (settings, attempt) => python('landscape', settings, attempt),
  tile: async (...at) => (await python('tile', ...at)).buffer,
  models: async () => (await get('models.json')).json(),
  model: product => python('model', product),
  modelPicture: async product => URL.createObjectURL(new Blob([await python('model_picture', product)], { type: 'image/png' })),
  detail: async (...box) => URL.createObjectURL(new Blob([await python('detail', ...box)], { type: 'image/png' })),
  globalPlace: (lon, lat) => python('global_place', lon, lat),
  randomPlace: size => python('random_place', size),
  ground: async id => id === 'start' ? (await get('start/ground')).arrayBuffer() : (await python('ground', id)).buffer,
  picture: async (id, name) => id === 'start' ? `start/${name}.png` : URL.createObjectURL(new Blob([await python('picture', id, name)], { type: 'image/png' })),
  save: async (id, world, gravity) => {
    if (id === 'start') id = (await python('make', values, false)).id
    const link = document.createElement('a'), name = `mars-terrain-seed${values.seed}.zip`
    link.href = URL.createObjectURL(new Blob([await python('archive', id, world, gravity)], { type: 'application/zip' }))
    link.download = name
    link.click()
    return t('packed') + name
  },
} : {
  settings: async () => (await get('/api/settings')).json(),
  first: () => ask('/api/terrain', { settings: values }),
  make: (settings, rough) => ask('/api/terrain', { settings, preview: rough }),
  plan: (id, settings) => ask('/api/plan', { id, settings }),
  mesh: async id => (await get(`/api/terrain/${id}/mesh`)).arrayBuffer(),
  landscape: (settings, attempt) => ask('/api/landscape', { settings, attempt }),
  tile: async (...at) => (await get('/api/tile/' + at.join('/'))).arrayBuffer(),
  models: async () => (await get('/api/models')).json(),
  model: async product => { const r = await fetch('/api/model/' + product), data = await r.json(); if (!r.ok) throw Error(data.error); return data },
  modelPicture: async product => `/api/model/${product}.png`,
  detail: async (...box) => `/api/detail/${box}.png`,
  globalPlace: async (lon, lat) => { const r = await fetch(`/api/global/${lon},${lat}`), data = await r.json(); if (!r.ok) throw Error(data.error); return data },
  randomPlace: size => ask('/api/random', { size_m: size }),
  ground: async id => (await get(`/api/terrain/${id}/ground`)).arrayBuffer(),
  picture: async (id, name) => `/api/terrain/${id}/${name}.png`,
  save: async (id, world, gravity) => t('saved') + (await ask('/api/export', { id, world_name: world, mars_gravity: gravity })).folder,
}

async function ask(path, body) {
  let r
  try { r = await fetch(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }) } catch { throw Error(t('offline')) }
  const data = await r.json()
  if (!r.ok) throw Error(data.error)
  return data
}

function say(text, error = false) { $('note').textContent = text; $('note').classList.toggle('error', error) }

let timer, running = false, next = null
function preview() { clearTimeout(timer); timer = setTimeout(() => make(true), 250) }
async function make(rough, first = false) {
  clearTimeout(timer)
  if (running) { next = { rough }; return }
  running = true
  const ready = first && !location.search
  if (!first) writeLink()
  drive.stop()
  $('driveStart').disabled = true
  $('make').disabled = !rough
  $('export').disabled = true
  say(t(!SITE || ready || loaded ? 'working' : 'loading'))
  try {
    const asked = ready ? { ...info.defaults } : { ...values }, build = async quick => { const made = await (ready ? engine.first() : engine.make(asked, quick)); made.settings = asked; await show(made); return made }
    if (!rough && !ready && JSON.stringify(current?.settings) !== JSON.stringify(asked)) { await build(true); say(t('working')) }
    const made = await build(rough)
    const failed = !rough && (made.info.task_ok === false || !!made.task && made.task.safe_path_m === null)
    say(rough ? t('preview') : failed ? t('nopath') : '', failed)
  } catch (e) { say(e.message === 'no-data' ? t('nodata') : e.message, true) }
  running = false
  $('make').disabled = false
  if (next) { const n = next; next = null; make(n.rough) }
}
$('make').onclick = () => make(false)

$('export').onclick = () => { $('options').hidden = !$('options').hidden }
$('options').onsubmit = async e => {
  e.preventDefault()
  $('options').hidden = true
  $('export').disabled = true
  say(t('writing'))
  try { say(await engine.save(current.id, $('world').value, $('gravity').checked)) } catch (err) { say(err.message, true) }
  $('export').disabled = false
}

function facts() {
  if (!current) return
  const r = current.result, k = current.task, about = current.preview ? '~' : '', rows = []
  if (k) rows.push([t('path'), k.safe_path_m === null ? '–' : num(k.safe_path_m) + ' m'], [t('direct'), num(k.straight_line_m) + ' m'])
  if (!current.preview) rows.push([t('risky'), num(100 * r.risky) + ' %'], [t('impassable'), num(100 * r.impassable) + ' %'])
  rows.push([t('relief'), num(current.info.relief_m, 2) + ' m'], [t('rocks'), about + num(current.info.rocks, 0)])
  if (current.settings.place && !current.settings.place.startsWith('global,')) rows.push([t('share'), num(100 * r.measured, 0) + ' %'])
  const checks = Object.values(current.info.real_range), good = checks.filter(c => c.inside).length
  if (checks.length) rows.push([t('real'), `${good} / ${checks.length}`])
  $('facts').replaceChildren(...rows.map(([a, b]) => {
    const d = document.createElement('div'), dt = document.createElement('dt'), dd = document.createElement('dd')
    dt.textContent = a
    dd.textContent = b
    d.append(dt, dd)
    return d
  }))
}

// ---------- 3D view ----------

const HAZE = new THREE.Color(0xc9b091).convertSRGBToLinear()
const css = name => getComputedStyle(document.documentElement).getPropertyValue(name).trim()
const renderer = new THREE.WebGLRenderer({ canvas: $('view'), antialias: true, logarithmicDepthBuffer: true })      // from centimetres to hundreds of kilometres
renderer.outputEncoding = THREE.sRGBEncoding
renderer.shadowMap.enabled = true
renderer.shadowMap.type = THREE.PCFSoftShadowMap
const scene = new THREE.Scene()
scene.fog = new THREE.Fog(HAZE, 1e5, 1e6)
const camera = new THREE.PerspectiveCamera(42, 1, 0.05, 1000)
camera.up.set(0, 0, 1)
const orbit = new THREE.OrbitControls(camera, renderer.domElement)
orbit.screenSpacePanning = false
orbit.maxPolarAngle = Math.PI * 0.495
orbit.addEventListener('change', draw)
scene.add(new THREE.HemisphereLight(0xeee6dc, 0x8a7663, 0.75))
const sun = new THREE.DirectionalLight(0xfff6ea, 0.95)
sun.castShadow = true
sun.shadow.mapSize.set(4096, 4096)
sun.shadow.normalBias = 0.03
scene.add(sun, sun.target)
let model = null, framed = 0, outside = false      // outside: with the land around the terrain
const wide = () => outside && (landscape.complete || drive.active)         // the block stays until the land has arrived

let queued = 0
function draw() { queued ||= requestAnimationFrame(() => { queued = 0; if (model && !drive.active) render() }) }     // the test drive draws by itself
function render() {
  if (outside) landscape.update()
  if (model) model.position.z = wide() ? -landscape.bend * (camera.position.x ** 2 + camera.position.y ** 2) : 0
  if (wide()) {
    if (!drive.active) camera.position.z = Math.max(camera.position.z, landscape.height(camera.position.x, camera.position.y) + 0.5)
    sky.position.copy(camera.position)
    if (view === 'height') rescale(landscape.range())
  }
  renderer.render(scene, camera)
}
function resize() {
  const box = $('view').parentElement
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2))
  renderer.setSize(box.clientWidth, box.clientHeight, false)
  camera.aspect = box.clientWidth / box.clientHeight
  camera.updateProjectionMatrix()
  draw()
}
new ResizeObserver(resize).observe($('view').parentElement)

async function texture(name) {
  const url = await engine.picture(current.id, name)
  return new Promise((done, fail) => new THREE.TextureLoader().load(url, x => {
    if (url.startsWith('blob:')) URL.revokeObjectURL(url)
    x.encoding = THREE.sRGBEncoding
    x.anisotropy = 8
    done(x)
  }, undefined, fail))
}
const picture = () => texture(view === 'hazards' ? 'hazards' : 'natural')

// Elevation colours and contour lines, drawn over the picture of the surface
const RAMP = ['#20405f', '#3f7389', '#7fa595', '#cbc191', '#f5ead0']
const heights = { on: { value: 0 }, lo: { value: 0 }, hi: { value: 1 }, gap: { value: 1 }, unit: { value: 1 }, zero: { value: 0 }, ramp: { value: RAMP.map(c => new THREE.Color(c).convertSRGBToLinear()) } }
// bend: how far the ground falls away with the distance because Mars is round
function landMaterial(look, bend = 0) {
  const m = new THREE.MeshLambertMaterial(look)
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, { bend: { value: bend }, hOn: heights.on, hLo: heights.lo, hHi: heights.hi, hGap: heights.gap, hUnit: heights.unit, hZero: heights.zero, hRamp: heights.ramp })
    s.vertexShader = 'varying float vHigh;\nuniform float bend, hUnit, hZero;\n' + s.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>
      vec3 place = (modelMatrix * vec4(position, 1.0)).xyz;
      vHigh = place.z * hUnit + hZero;
      transformed.z -= bend * dot(place.xy - cameraPosition.xy, place.xy - cameraPosition.xy);`).replace('#include <color_vertex>', `#include <color_vertex>
      #ifdef USE_COLOR_ALPHA
        vColor = vec4(pow(vColor.rgb, vec3(2.2)), 1.0);
      #endif`)
    s.fragmentShader = 'varying float vHigh;\nuniform float hOn, hLo, hHi, hGap;\nuniform vec3 hRamp[5];\n' + s.fragmentShader.replace('#include <color_fragment>', `#include <color_fragment>
      if (hOn > 0.5) {
        float k = clamp((vHigh - hLo) / (hHi - hLo), 0.0, 1.0) * 4.0;
        vec3 c = mix(hRamp[0], hRamp[1], clamp(k, 0.0, 1.0));
        for (int i = 1; i < 4; i++) c = mix(c, hRamp[i + 1], clamp(k - float(i), 0.0, 1.0));
        float line = vHigh / hGap, wide = fwidth(line);
        float thin = 1.0 - smoothstep(0.5, 1.3, abs(fract(line - 0.5) - 0.5) / wide), thick = 1.0 - smoothstep(1.0, 2.0, abs(fract(line / 5.0 - 0.5) - 0.5) * 5.0 / wide);
        diffuseColor.rgb = c * (1.0 - 0.6 * max(0.55 * thin * (1.0 - smoothstep(0.3, 0.8, wide)), thick));
      }`)
  }
  return m
}
const nice = v => { const p = 10 ** Math.floor(Math.log10(v)); return [1, 2, 5, 10].map(k => k * p).find(k => k >= v) }

// What lies around the terrain: a cut block with a scale, or open land with sky
const surroundings = (() => {
  function border(z, n, count) {
    const at = (i, j) => z[Math.round(i) * n + Math.round(j)], k = (n - 1) / count, ring = []
    for (let a = 0; a < count; a++) ring.push([a, 0])
    for (let a = 0; a < count; a++) ring.push([count, a])
    for (let a = count; a > 0; a--) ring.push([a, count])
    for (let a = count; a > 0; a--) ring.push([0, a])
    return ring.map(([x, y]) => [2 * x / count - 1, 2 * y / count - 1, at(y * k, x * k)])
  }
  function strip(rings, colour) {
    const m = rings[0].length, g = new THREE.BufferGeometry(), index = []
    for (let r = 0; r + 1 < rings.length; r++) for (let i = 0; i < m; i++) {
      const a = r * m + i, b = r * m + (i + 1) % m
      index.push(a, a + m, b, b, a + m, b + m)
    }
    g.setAttribute('position', new THREE.Float32BufferAttribute(rings.flat(2), 3))
    g.setIndex(index)
    g.computeVertexNormals()
    return new THREE.Mesh(g, new THREE.MeshLambertMaterial({ color: new THREE.Color(colour).convertSRGBToLinear(), side: THREE.DoubleSide }))
  }
  function scale(half, low) {
    const S = 2048, wide = 2.6 * half, c = document.createElement('canvas'), g = c.getContext('2d'), px = v => (v / wide + 0.5) * S, unit = S / wide, ink = css('--soft')
    c.width = c.height = S
    g.shadowColor = 'rgba(0,0,0,.35)'
    g.shadowBlur = 40
    g.fillRect(px(-half) + 6, px(-half) + 6, 2 * half * unit - 12, 2 * half * unit - 12)
    g.shadowBlur = 0
    g.shadowColor = 'transparent'
    g.fillStyle = g.strokeStyle = ink
    g.lineWidth = 3
    const gap = nice(half / 3.1), from = half * 1.03, long = half * 0.035, size = Math.round(0.062 * half * unit)
    g.font = size + 'px ' + getComputedStyle(document.body).fontFamily
    g.textBaseline = 'middle'
    const line = (x0, y0, x1, y1) => { g.beginPath(); g.moveTo(px(x0), px(y0)); g.lineTo(px(x1), px(y1)); g.stroke() }
    line(-half, from, half, from)
    line(-from, half, -from, -half)
    for (let v = 0; v <= 2 * half + 1e-6; v += gap) {
      line(v - half, from, v - half, from + long)
      line(-from, half - v, -from - long, half - v)
      g.textAlign = 'center'
      g.fillText(num(v, 1) + (v + gap > 2 * half + 1e-6 ? ' m' : ''), px(v - half), px(from + 2.4 * long))
      g.textAlign = 'right'
      if (v) g.fillText(num(v, 1), px(-from - 1.5 * long), px(half - v))
    }
    const x = px(1.14 * half), y = px(-0.86 * half), a = 0.075 * half * unit
    g.beginPath(); g.moveTo(x, y - a); g.lineTo(x + a * 0.42, y + a * 0.5); g.lineTo(x, y + a * 0.2); g.lineTo(x - a * 0.42, y + a * 0.5); g.closePath(); g.fill()
    g.textAlign = 'center'
    g.fillText('N', x, y + a * 1.1)
    const map = new THREE.CanvasTexture(c)
    map.encoding = THREE.sRGBEncoding
    map.anisotropy = 8
    const plane = new THREE.Mesh(new THREE.PlaneGeometry(wide, wide), new THREE.MeshBasicMaterial({ map, transparent: true, depthWrite: false, fog: false }))
    plane.position.z = low
    return plane
  }
  function dome() {
    const g = new THREE.SphereGeometry(400, 32, 24), p = g.attributes.position, colour = new Float32Array(3 * p.count), top = new THREE.Color(0x9c8468).convertSRGBToLinear(), c = new THREE.Color()
    for (let i = 0; i < p.count; i++) c.copy(HAZE).lerp(top, Math.max(0, p.getY(i) / 400) ** 0.7).toArray(colour, 3 * i)
    g.setAttribute('color', new THREE.BufferAttribute(colour, 3))
    const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.BackSide, fog: false, depthWrite: false, depthTest: false }))
    m.rotation.x = Math.PI / 2
    m.renderOrder = -1
    m.visible = m.frustumCulled = false
    scene.add(m)
    return m
  }
  function add(group, z, n, half, mid, lowest) {
    const low = lowest - 0.07 * half, ring = border(z, n, n - 1)
    const block = strip([ring.map(([x, y, h]) => [x * half, y * half, h]), ring.map(([x, y]) => [x * half, y * half, low])], 0x8b735e)
    block.receiveShadow = true
    const frame = new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints(ring.map(([x, y, h]) => new THREE.Vector3(x * half, y * half, h + 0.03))), new THREE.LineBasicMaterial({ color: 0xffffff, fog: false, transparent: true, depthTest: false }))
    frame.renderOrder = 1
    for (const [m, where] of [[block, 'cut'], [scale(half, low), 'cut'], [frame, 'wide']]) { m[where] = m.still = true; group.add(m) }
  }
  // Shows either the cut block with its scale or the open land. points: only the point cloud of the LiDAR.
  function arrange(points = false) {
    const open = wide()
    scene.background = open ? HAZE : new THREE.Color(css('--view'))        // three.js does not convert the background
    landscape.group.visible = sky.visible = open && !points
    if (!model) return
    model.children.forEach(m => { m.visible = !points && !((m.cut || m.block) && open) && !(m.wide && !open) && !(m.still && drive.active) })
    const far = landscape.reach, haze = open && (view !== 'height' || drive.active)
    scene.fog.near = haze ? 0.12 * far : 1e5
    scene.fog.far = haze ? 1.25 * far : 1e6
    camera.near = outside ? 0.03 : 0.05
    camera.far = outside ? 3 * far + 1000 : 1000
    camera.updateProjectionMatrix()
    orbit.maxDistance = outside ? 0.4 * far : 7 * model.half
  }
  return { add, arrange, sky: dome() }
})()
const sky = surroundings.sky

$('extent').onclick = async e => {
  const next = e.target.dataset.extent === 'wide'
  if (!e.target.dataset.extent || next === outside || !model) return
  await widen(next).catch(e => say(e.message, true))
}
async function widen(on) {
  if (on) {
    say(t(SITE && !loaded ? 'loading' : 'working'))
    if (!await landscape.open(current)) return
  }
  outside = on
  document.body.classList.toggle('wide', on)
  document.querySelectorAll('#extent button').forEach(b => b.setAttribute('aria-pressed', (b.dataset.extent === 'wide') === on))
  if (on && view === 'hazards') $('tabs').querySelector('[data-view=natural]').click()
  $('tabs').querySelector('[data-view=hazards]').disabled = on
  surroundings.arrange()
  rescale([model.lo, model.hi])
  if (!on) { framed = 0; home() }
  draw()
  while (outside && !landscape.complete) await new Promise(done => setTimeout(done, 100))
  say('')
}
// The land around a real place shows its elevation on Mars, otherwise heights count from the lowest point of the terrain
function rescale(range) {
  if (!range) return
  const { settings, info } = current, real = wide() && settings.place, unit = heights.unit.value = real ? settings.scale : 1, zero = heights.zero.value = real ? info.start_m + info.low_m : 0
  range = range.map(z => z * unit + zero)
  if (wide()) { const step = nice((range[1] - range[0]) / 10); range = [Math.floor(range[0] / step) * step, Math.ceil(range[1] / step) * step] }       // stays the same while the view turns
  if (heights.lo.value === range[0] && heights.hi.value === range[1]) return
  heights.lo.value = range[0]
  heights.hi.value = range[1]
  heights.gap.value = nice((range[1] - range[0]) / 25)
  legend()
}

// Shadows are drawn within reach of a point, the closer the sharper
function sunlight(x, y, z, reach) {
  const far = model.half
  sun.target.position.set(x, y, z)
  sun.position.set(x - 2.2 * far, y + 1.3 * far, z + 1.7 * far)
  Object.assign(sun.shadow.camera, { left: -reach, right: reach, top: reach, bottom: -reach, near: 1, far: 8 * far })
  sun.shadow.camera.updateProjectionMatrix()
  sun.shadow.normalBias = reach / 750
}

async function show(made) {
  current = made
  const [buffer, colour] = await Promise.all([engine.mesh(made.id), picture()])
  const data = new Float32Array(buffer), n = data[0], step = data[1], half = (n - 1) * step / 2, z = data.subarray(3, 3 + n * n)
  const ground = new THREE.PlaneGeometry(2 * half, 2 * half, n - 1, n - 1), p = ground.attributes.position.array
  for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) p[3 * (i * n + j) + 2] = z[(n - 1 - i) * n + j]      // the plane starts at the top row
  ground.computeVertexNormals()
  const next = new THREE.Group(), land = new THREE.Mesh(ground, landMaterial({ map: colour }))
  next.add(land)
  const tri = data.subarray(3 + n * n)
  if (tri.length) {
    const g = new THREE.BufferGeometry()
    g.setAttribute('position', new THREE.BufferAttribute(tri.slice(), 3))
    const uv = new Float32Array(tri.length / 3 * 2)       // rocks take their colour from the same picture as the ground
    for (let i = 0; i < uv.length / 2; i++) { uv[2 * i] = tri[3 * i] / (2 * half) + 0.5; uv[2 * i + 1] = tri[3 * i + 1] / (2 * half) + 0.5 }
    g.setAttribute('uv', new THREE.BufferAttribute(uv, 2))
    g.computeVertexNormals()
    next.add(new THREE.Mesh(g, land.material))
  }
  next.children.forEach(m => { m.castShadow = m.receiveShadow = m.block = true })
  const mid = z.reduce((a, b) => a + b, 0) / z.length, [lo, hi] = z.reduce(([a, b], h) => [Math.min(a, h), Math.max(b, h)], [Infinity, -Infinity])
  surroundings.add(next, z, n, half, mid, lo)
  poses(next, made)
  if (model) {
    scene.remove(model)
    model.traverse(o => { if (o.shared) return; o.geometry?.dispose(); o.material?.map?.dispose(); o.material?.dispose() })
  }
  model = Object.assign(next, { land, half, mid, lo, hi, z, n, step, pins: next.pins })
  scene.add(model)
  if (outside && !await landscape.open(made)) return
  rescale([lo, hi])
  sunlight(0, 0, mid, 1.5 * half)
  surroundings.arrange()
  home()
  $('export').disabled = $('driveStart').disabled = made.preview
  facts()
  legend()
  draw()
  if (!made.preview) rest(next, made)
}

// Start, goal and path of a terrain, instead of those before
function poses(group, made) {
  for (const m of group.children.filter(m => m.pose)) { group.remove(m); m.traverse(o => { if (!o.shared) { o.geometry?.dispose(); o.material?.dispose() } }) }
  const start = made.task?.start ?? (made.settings.start && made.spawn), added = start ? route(made.task, start, group.half ?? made.size / 2) : []
  added.forEach(m => { m.pose = true })
  if (added.length) group.add(...added)
  group.pins = added.filter(m => m.name instanceof Function)
  if (group === model) rest(group, made)
}
function rest(group, made) {
  const start = made.task?.start ?? (made.settings.start && made.spawn)
  if (start) park(group, made, start).catch(() => {})
}
// Flat arrow of length 2 that shows a heading
function arrow(colour) {
  const s = new THREE.Shape([[0, -0.1], [1.3, -0.1], [1.3, -0.35], [2, 0], [1.3, 0.35], [1.3, 0.1], [0, 0.1]].map(p => new THREE.Vector2(...p)))
  const m = new THREE.Mesh(new THREE.ShapeGeometry(s), new THREE.MeshBasicMaterial({ color: new THREE.Color(colour).convertSRGBToLinear(), side: THREE.DoubleSide, transparent: true, depthTest: false, fog: false }))
  m.renderOrder = 1
  return m
}

// The rover at the start
async function park(group, made, start) {
  const { z, n, step } = group, size = values.rover_length / 0.4, body = await roverModel.build(), car = roverModel.terrain(z, n, step, size)
  if (group !== model || made.task !== current.task || made.spawn !== current.spawn) return
  car.put(start.x / size, start.y / size, start.yaw)
  car.run(1.5, 0, 0)
  body.pose(car.state, size)
  body.group.still = body.group.pose = true
  body.group.visible = !drive.active
  body.group.traverse(o => { o.shared = true })
  group.add(body.group)
  draw()
}

function home() {
  const { half, mid } = model
  camera.fov = 42
  camera.updateProjectionMatrix()
  if (framed !== half && !(outside && landscape.complete)) {
    camera.position.set(-1.3 * half, -2.65 * half, 1.95 * half + mid)
    orbit.target.set(-0.02 * half, -0.2 * half, mid - 0.05 * half)
    orbit.update()
    framed = half
  }
  draw()
}

function route(task, from, half) {
  const big = half / 15, line = task?.path.length > 1 && new THREE.CatmullRomCurve3(task.path.filter((_, i) => i % 3 === 0 || i === task.path.length - 1).map(q => new THREE.Vector3(q[0], q[1], q[2] + 0.05)))
  const tube = radius => new THREE.Mesh(new THREE.TubeGeometry(line, 2 * task.path.length, radius, 6), new THREE.MeshBasicMaterial({ color: 0xffffff }))
  const ways = line ? [tube(0.03 * big), tube(0.006)] : []
  if (line) ways[0].still = ways[1].wide = true
  const pin = (at, key, colour) => {
    const m = new THREE.MeshBasicMaterial({ color: new THREE.Color(colour).convertSRGBToLinear() }), pole = new THREE.Mesh(new THREE.CylinderGeometry(0.03 * big, 0.03 * big, 1.5 * big), m)
    pole.rotation.x = Math.PI / 2
    const c = document.createElement('canvas'), map = new THREE.CanvasTexture(c), sign = new THREE.Sprite(new THREE.SpriteMaterial({ map, sizeAttenuation: false, depthTest: false, fog: false })), g = new THREE.Group()
    map.encoding = THREE.sRGBEncoding
    g.name = () => {
      const p = c.getContext('2d'), font = '600 40px ' + getComputedStyle(document.body).fontFamily
      p.font = font
      c.width = p.measureText(t(key)).width + 36
      c.height = 60
      p.font = font
      p.fillStyle = colour
      p.fillRect(0, 0, c.width, c.height)
      p.fillStyle = '#fff'
      p.textBaseline = 'middle'
      p.fillText(t(key), 18, 32)
      sign.scale.set(0.024 * c.width / c.height, 0.024, 1)
      map.dispose()
      map.needsUpdate = true
    }
    g.name()
    pole.position.z = 0.75 * big
    sign.position.z = 1.6 * big
    sign.renderOrder = 2
    g.add(pole, sign)
    if (at.yaw !== undefined && key === 'goal') { const a = arrow(colour); a.rotation.z = at.yaw; a.position.z = 0.05; a.scale.setScalar(big); g.add(a) }
    g.position.set(at.x, at.y, at.z)
    return g
  }
  const start = pin(from, 'start', '#1f5f8b')
  start.still = true
  return [...ways, start, ...(task ? [pin(task.goal, 'goal', '#a5352a')] : [])]
}

function legend() {
  $('classes').hidden = view !== 'hazards'
  $('heights').hidden = view !== 'height'
  if (!model) return
  const { lo, hi, gap } = heights, digits = hi.value - lo.value > 100 ? 0 : 2
  $('ramp').style.background = `linear-gradient(90deg, ${RAMP.join()})`
  $('lowest').textContent = num(lo.value, digits) + ' m'
  $('highest').textContent = num(hi.value, digits) + ' m'
  $('gap').textContent = `${t('contours')} ${num(gap.value, 3)} m`
}

$('tabs').onclick = async e => {
  if (!e.target.dataset.view || view === e.target.dataset.view) return
  const before = view
  view = e.target.dataset.view
  document.querySelectorAll('#tabs button').forEach(b => b.setAttribute('aria-pressed', b === e.target))
  heights.on.value = view === 'height' ? 1 : 0
  legend()
  if (!model) return
  surroundings.arrange()
  if ((before === 'hazards') !== (view === 'hazards')) {
    const mine = model, map = await picture()
    if (mine !== model) return map.dispose()
    model.land.material.map.dispose()
    model.land.material.map = map
  }
  draw()
}

matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => { if (!drive.active) { surroundings.arrange(); draw() } })

engine.settings().then(data => {
  info = data
  const link = readLink()
  build(link.preset)
  resize()
  make(false, true).then(() => {
    if (current && !current.preview && link.version !== info.version) say(t('otherversion')(link.version, info.version))
    if (SITE && !loaded && current) engine.landscape(current.settings, current.info.attempt).catch(() => {})       // starts Python in the background
  })
}).catch(() => say(t('offline'), true))
