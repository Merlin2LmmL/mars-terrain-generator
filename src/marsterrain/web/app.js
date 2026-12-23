const WORDS = {
  de: { preset: 'Vorlage', region: 'Vorbild', more: 'Mehr Einstellungen', make: 'Erzeugen', natural: 'Natürlich', hazards: 'Gefahren', safe: 'sicher', risky: 'riskant',
    impassable: 'unpassierbar', export: 'Exportieren', world: 'Weltname', gravity: 'Marsschwerkraft', write: 'Dateien schreiben', dice: 'Neuer Seed', other: 'English',
    path: 'Sicherer Weg', direct: 'Luftlinie', rocks: 'Steine', relief: 'Höhenunterschied', real: 'Wie echtes Gelände', yes: 'ja', partly: (a, b) => `${a} von ${b} Größen`,
    preview: 'Grobe Vorschau, Gefahren wirken größer. Genau wird es mit „Erzeugen“.', working: 'Wird berechnet …', nopath: 'Kein sicherer Weg gefunden. Weniger Gefahren oder größere Fläche wählen.',
    saved: 'Gespeichert in ', writing: 'Dateien werden geschrieben …', assumption: 'Annahme, keine Messung.', source: 'Quelle', reset: 'Zurücksetzen', offline: 'Keine Verbindung zum Programm.', start: 'Start', goal: 'Ziel', route: 'sicherer Weg', testdrive: 'Testfahrt', made: 'Generiert', realplace: 'Echter Ort', onmap: 'Auf der Karte wählen', random: 'Zufällig', useplace: 'Diesen Ort nehmen', close: 'Schließen',
    loadmodel: 'Höhenmodell wird geladen …', known: 'Bekannte Orte', pickarea: 'Orange Fläche anklicken: Dort gibt es echte Höhendaten.', east: 'O', searching: 'Suche einen Ort …',
    nodata: 'Hier fehlen Höhendaten. Bitte einen anderen Punkt wählen.', measured: 'Große Form', frommars: 'gemessen', camera: 'Kamera', lidar: 'LiDAR', mapped: 'Kartiert', again: 'Neu starten', stop: 'Beenden',
    keys: 'W A S D oder Pfeiltasten: fahren · C: Kamera · L: LiDAR-Punkte · R: neu · Esc: Ende', driven: 'Gefahren', tilt: 'Neigung', underground: 'Untergrund',
    arrived: (a, b) => `Ziel erreicht: ${a} m gefahren, sicherer Weg ${b} m`, drive_slip: 'Weicher Sand, die Räder drehen durch', drive_high: 'Stufe zu hoch',
    drive_deep: 'Kante zu tief', drive_edge: 'Rand des Geländes', drive_steep: 'Zu steil, der Rover rutscht', drive_tipped: 'Umgekippt',
    pathhelp: 'Kürzester sicherer Weg, berechnet mit der ganzen Karte. Der Rover kennt ihn nicht, er dient zum Vergleich.',
    loading: 'Rechenprogramm wird geladen, nur beim ersten Mal …', slow: 'Wird in deinem Browser berechnet, das dauert etwas …', packed: 'Heruntergeladen: ' },
  en: { preset: 'Preset', region: 'Based on', more: 'More settings', make: 'Generate', natural: 'Natural', hazards: 'Hazards', safe: 'safe', risky: 'risky',
    impassable: 'impassable', export: 'Export', world: 'World name', gravity: 'Mars gravity', write: 'Write files', dice: 'New seed', other: 'Deutsch',
    path: 'Safe path', direct: 'Straight line', rocks: 'Rocks', relief: 'Height range', real: 'Like real terrain', yes: 'yes', partly: (a, b) => `${a} of ${b} scales`,
    preview: 'Rough preview, hazards look larger. Press "Generate" for the exact terrain.', working: 'Computing …', nopath: 'No safe path found. Choose fewer hazards or a larger area.',
    saved: 'Saved in ', writing: 'Writing files …', assumption: 'Assumption, not measured.', source: 'Source', reset: 'Reset', offline: 'No connection to the program.', start: 'start', goal: 'goal', route: 'safe path', testdrive: 'Test drive', made: 'Generated', realplace: 'Real place', onmap: 'Choose on the map', random: 'Random', useplace: 'Use this place', close: 'Close',
    loadmodel: 'Loading elevation model …', known: 'Known places', pickarea: 'Click an orange area: it has real elevation data.', east: 'E', searching: 'Looking for a place …',
    nodata: 'No elevation data here. Please choose another point.', measured: 'Large shape', frommars: 'measured', camera: 'Camera', lidar: 'LiDAR', mapped: 'Mapped', again: 'Restart', stop: 'Stop',
    keys: 'W A S D or arrow keys: drive · C: camera · L: LiDAR points · R: restart · Esc: stop', driven: 'Driven', tilt: 'Tilt', underground: 'Ground',
    arrived: (a, b) => `Goal reached: drove ${a} m, safe path ${b} m`, drive_slip: 'Soft sand, wheels are slipping', drive_high: 'Step too high',
    drive_deep: 'Drop too deep', drive_edge: 'Edge of the terrain', drive_steep: 'Too steep, the rover slides', drive_tipped: 'Tipped over',
    pathhelp: 'Shortest safe path, computed from the whole map. The rover does not know it, it is there for comparison.',
    loading: 'Loading the generator, only the first time …', slow: 'Computing in your browser, this takes a while …', packed: 'Downloaded: ' },
}
const $ = id => document.getElementById(id)
let lang = localStorage.lang || (navigator.language.startsWith('de') ? 'de' : 'en')
let info, values, base, current = null, view = 'natural'
const t = key => WORDS[lang][key]
const SITE = document.documentElement.dataset.engine === 'browser'      // set by scripts/build_site.py
const num = (v, digits = 1) => v.toLocaleString(lang, { maximumFractionDigits: digits })

// ---------- settings ----------

function field(key) {
  const f = info.fields[key], box = document.createElement('div')
  box.className = 'field'
  box.dataset.key = key
  box.innerHTML = '<div class="top"><button class="name"></button><button class="quiet undo">↺</button><input type="number"><span class="unit"></span></div><input type="range"><p class="help" hidden></p>'
  const [name, undo] = box.querySelectorAll('button'), [number, range] = box.querySelectorAll('input'), help = box.querySelector('.help')
  name.textContent = f[lang]
  undo.title = t('reset')
  box.querySelector('.unit').textContent = f.unit
  for (const input of [number, range]) {
    Object.assign(input, { min: f.lo, max: f.hi, step: f.step })
    input.setAttribute('aria-label', f[lang])
  }
  name.onclick = () => { help.hidden = !help.hidden }
  help.textContent = f['help_' + lang] + ' '
  if (f.source === 'assumption') help.append(t('assumption'))
  else {
    const text = info.sources[f.source], link = text.match(/https?:\S+/)
    const a = document.createElement(link ? 'a' : 'span')
    if (link) Object.assign(a, { href: link[0].replace(/[.,]$/, ''), target: '_blank', rel: 'noreferrer' })
    a.textContent = text.split('). ')[0] + ')'
    help.append(t('source') + ': ', a)
  }
  const show = () => {
    number.value = range.value = values[key]
    box.classList.toggle('changed', values[key] !== base[key])
  }
  const set = v => {
    if (Number.isNaN(v)) return show()
    values[key] = Math.min(f.hi, Math.max(f.lo, v))
    show()
    preview()
  }
  range.oninput = () => set(+range.value)
  number.onchange = () => set(parseFloat(number.value))
  undo.onclick = () => set(base[key])
  show()
  return box
}

function build() {
  document.documentElement.lang = lang
  document.querySelectorAll('[data-t]').forEach(e => { e.textContent = t(e.dataset.t) })
  $('dice').title = t('dice')
  $('route').title = t('pathhelp')
  $('lang').textContent = t('other')
  const preset = $('preset').value || 'mixed', open = [...document.querySelectorAll('#groups details[open]')].map(d => d.dataset.group)
  $('preset').replaceChildren(...Object.entries(info.presets).map(([k, p]) => new Option(p[lang], k)))
  $('preset').value = preset
  $('region').replaceChildren(...info.regions.map(r => new Option(r[0].toUpperCase() + r.slice(1), r)))
  $('region').value = values.region
  $('seed').value = values.seed
  const inGroup = g => Object.keys(info.fields).filter(k => info.fields[k].group === g).map(field)
  $('main').replaceChildren(...inGroup('main'))
  $('groups').replaceChildren(...Object.keys(info.groups).filter(g => g !== 'main').map(g => {
    const d = document.createElement('details'), s = document.createElement('summary')
    s.textContent = info.groups[g][lang === 'de' ? 0 : 1]
    d.dataset.group = g
    d.open = open.includes(g)
    d.append(s, ...inGroup(g))
    return d
  }))
  place.refresh()
  facts()
}

$('preset').onchange = () => {
  const keep = { seed: values.seed, region: values.region, size: values.size, place: values.place }
  base = { ...info.presets[$('preset').value].values }
  values = { ...base, ...keep }
  build()
  preview()
}
$('region').onchange = () => { values.region = $('region').value; preview() }
$('seed').onchange = () => { values.seed = Math.max(0, Math.floor(+$('seed').value) || 0); $('seed').value = values.seed; preview() }
$('dice').onclick = () => { values.seed = Math.floor(Math.random() * 1e6); $('seed').value = values.seed; preview() }
$('lang').onclick = () => { lang = localStorage.lang = lang === 'de' ? 'en' : 'de'; build(); say(current?.preview ? t('preview') : '') }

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
  mesh: async id => id === 'start' ? (await get('start/mesh')).arrayBuffer() : (await python('mesh', id)).buffer,
  models: async () => (await get('models.json')).json(),
  model: product => python('model', product),
  modelPicture: async product => URL.createObjectURL(new Blob([await python('model_picture', product)], { type: 'image/png' })),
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
  mesh: async id => (await get(`/api/terrain/${id}/mesh`)).arrayBuffer(),
  models: async () => (await get('/api/models')).json(),
  model: async product => { const r = await fetch('/api/model/' + product), data = await r.json(); if (!r.ok) throw Error(data.error); return data },
  modelPicture: async product => `/api/model/${product}.png`,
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
  drive.stop()
  $('driveStart').disabled = true
  $('make').disabled = !rough
  $('export').disabled = true
  say(t(!SITE || first ? 'working' : loaded ? 'slow' : 'loading'))
  try {
    const made = await (first ? engine.first() : engine.make(values, rough))
    await show(made)
    say(rough ? t('preview') : made.info.task_ok ? '' : t('nopath'), !rough && !made.info.task_ok)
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
  const r = current.result, k = current.task, about = current.preview ? '≈ ' : '', rows = []
  if (k) rows.push([t('path'), num(k.safe_path_m) + ' m'], [t('direct'), num(k.straight_line_m) + ' m'])
  if (!current.preview) rows.push([t('risky'), num(100 * r.risky) + ' %'], [t('impassable'), num(100 * r.impassable) + ' %'])
  rows.push([t('relief'), num(current.info.relief_m, 2) + ' m'], [t('rocks'), about + num(current.info.rocks, 0)])
  const checks = Object.values(current.info.real_range), good = checks.filter(c => c.inside).length
  if (current.info.model) rows.push([t('measured'), t('frommars')])
  if (checks.length) rows.push([t('real'), good === checks.length ? t('yes') : t('partly')(good, checks.length)])
  $('facts').replaceChildren(...rows.map(([a, b]) => {
    const d = document.createElement('div'), dt = document.createElement('dt'), dd = document.createElement('dd')
    dt.textContent = a
    dd.textContent = b
    d.append(dt, dd)
    return d
  }))
}

// ---------- 3D view ----------

const SKY = 0xc2ab8a
const renderer = new THREE.WebGLRenderer({ canvas: $('view'), antialias: true })
renderer.outputEncoding = THREE.sRGBEncoding
renderer.shadowMap.enabled = true
renderer.shadowMap.type = THREE.PCFSoftShadowMap
const scene = new THREE.Scene()
scene.background = new THREE.Color(SKY)
scene.fog = new THREE.Fog(SKY, 40, 160)
const camera = new THREE.PerspectiveCamera(42, 1, 0.05, 500)
camera.up.set(0, 0, 1)
const orbit = new THREE.OrbitControls(camera, renderer.domElement)
orbit.maxPolarAngle = Math.PI * 0.495
orbit.addEventListener('change', draw)
scene.add(new THREE.HemisphereLight(0xe6dccd, 0x8a7663, 0.7))
const sun = new THREE.DirectionalLight(0xfff6ea, 0.95)
sun.castShadow = true
sun.shadow.mapSize.set(4096, 4096)
sun.shadow.normalBias = 0.03
scene.add(sun, sun.target)
let model = null, framed = 0

function draw() { renderer.render(scene, camera) }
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

async function show(made) {
  current = made
  const [buffer, colour] = await Promise.all([engine.mesh(made.id), texture(view)])
  const data = new Float32Array(buffer), n = data[0], step = data[1], half = (n - 1) * step / 2, z = data.subarray(3, 3 + n * n)
  const ground = new THREE.PlaneGeometry(2 * half, 2 * half, n - 1, n - 1), p = ground.attributes.position.array
  for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) p[3 * (i * n + j) + 2] = z[(n - 1 - i) * n + j]      // the plane starts at the top row
  ground.computeVertexNormals()
  const next = new THREE.Group()
  const land = new THREE.Mesh(ground, new THREE.MeshLambertMaterial({ map: colour }))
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
  next.children.forEach(m => { m.castShadow = m.receiveShadow = true })
  if (made.task) {
    next.marks = route(made.task, half / 15)       // path, start, goal, rover
    next.add(...next.marks)
  }
  if (model) {
    scene.remove(model)
    model.traverse(o => { o.geometry?.dispose(); o.material?.map?.dispose(); o.material?.dispose() })
  }
  model = next
  model.land = land
  scene.add(model)
  const mid = z.reduce((a, b) => a + b, 0) / z.length
  Object.assign(sun.shadow.camera, { left: -half * 1.5, right: half * 1.5, top: half * 1.5, bottom: -half * 1.5, near: 1, far: 8 * half })
  sun.position.set(-2.2 * half, 1.3 * half, 1.7 * half + mid)
  sun.shadow.camera.updateProjectionMatrix()
  scene.fog.near = 3 * half
  scene.fog.far = 12 * half
  Object.assign(model, { half, mid })
  home()
  $('export').disabled = $('driveStart').disabled = made.preview
  $('route').hidden = !made.task
  facts()
  draw()
}

function home() {
  const { half, mid } = model
  if (framed !== half) {
    camera.position.set(-1.1 * half, -1.75 * half, 1.25 * half + mid)
    orbit.target.set(0, -0.1 * half, mid)
    orbit.maxDistance = 6 * half
    orbit.update()
    framed = half
  }
  draw()
}

function route(task, big) {
  const line = new THREE.CatmullRomCurve3(task.path.filter((_, i) => i % 3 === 0 || i === task.path.length - 1).map(q => new THREE.Vector3(q[0], q[1], q[2] + 0.06)))
  const tube = new THREE.Mesh(new THREE.TubeGeometry(line, task.path.length, 0.04 * big, 6), new THREE.MeshBasicMaterial({ color: 0xfdf6e8 }))
  const pin = (at, colour) => {
    const g = new THREE.Group(), m = new THREE.MeshBasicMaterial({ color: new THREE.Color(colour).convertSRGBToLinear() })
    const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.035, 1.6), m), ball = new THREE.Mesh(new THREE.SphereGeometry(0.28, 20, 14), m)
    pole.rotation.x = Math.PI / 2
    pole.position.z = 0.8
    ball.position.z = 1.8
    g.add(pole, ball)
    g.scale.setScalar(big)
    g.position.set(at.x, at.y, at.z)
    return g
  }
  const rover = new THREE.Mesh(new THREE.BoxGeometry(values.rover_length, values.rover_width, 0.12), new THREE.MeshLambertMaterial({ color: 0xf2f2ee }))
  rover.position.set(task.start.x, task.start.y, task.start.z + values.wheel + 0.06)
  rover.rotation.z = task.start.yaw
  rover.castShadow = true
  return [tube, pin(task.start, 0x2f7fb8), pin(task.goal, 0xc23b22), rover]
}

$('tabs').onclick = async e => {
  if (!e.target.dataset.view) return
  view = e.target.dataset.view
  document.querySelectorAll('#tabs button').forEach(b => b.classList.toggle('on', b === e.target))
  $('classes').hidden = view !== 'hazards'
  if (!model) return
  const old = model.land.material.map
  model.land.material.map = await texture(view)
  old.dispose()
  draw()
}

engine.settings().then(data => {
  info = data
  base = { ...info.defaults }
  values = { ...base }
  build()
  resize()
  make(false, true)
}).catch(() => say(t('offline'), true))
