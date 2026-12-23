// Choosing a real place on Mars, on the globe or on the flat map, where the area can also be moved and resized.
// Outlined: HiRISE terrain models, everywhere else only the global model is known.
const place = (() => {
  const SITES = { 'Perseverance (Jezero)': [77.405, 18.49], 'Curiosity (Gale)': [137.38, -4.72], 'Opportunity (Meridiani)': [-5.527, -1.946], 'Spirit (Gusev)': [175.473, -14.568], 'InSight': [135.623, 4.502],
    'Phoenix': [-125.749, 68.219], 'Zhurong (Utopia)': [109.925, 25.066], 'Pathfinder': [-33.25, 19.09], 'Viking 1': [-47.95, 22.27], 'Viking 2': [134.29, 47.64], 'Oxia Planum': [-24.5, 18.2] }
  const PLACES = { ...SITES, 'Olympus Mons, Pangboche': [-133.3, 17.32], 'Olympus Mons, Nordhang': [-136.25, 23.27], 'Victoria (Meridiani)': [-5.496, -2.051], 'Valles Marineris, HiRISE': [-69.41, -11.48],
    'Mawrth Vallis, HiRISE': [-19.17, 24.25], 'Nili Fossae, HiRISE': [74.61, 21.61] }
  const DEGREE = 3396190 * Math.PI / 180, CLOSE = 17, FAR = 14
  let map, globe, models = [], features = [], outlines, base, layer, sharp, box, corners, centre, side = 0, chosen = null, model = null, asked = 0, mode = 'globe', shown = 'viking'

  const metres = () => values.size * values.scale
  const label = p => `${num(Math.abs(p.lat), 3)}° ${p.lat < 0 ? 'S' : 'N'}, ${num(Math.abs(p.lon), 3)}° ${p.lon < 0 ? 'W' : t('east')}`
  const tell = (text, error) => { $('mapText').textContent = text; $('mapText').classList.toggle('error', !!error) }
  const pixels = () => side / DEGREE * 512 / 360 * 2 ** map.getZoom()
  const covering = (lon, lat) => models.find(([, w, s, e, n]) => lon > w && lon < e && lat > s && lat < n)?.[0] ?? 'global'

  function outline(p) {
    const dy = side / 2 / DEGREE, dx = dy / Math.cos(p.lat * Math.PI / 180)
    return L.latLngBounds([p.lat - dy, p.lon - dx], [p.lat + dy, p.lon + dx])
  }
  // The area with a handle on each corner. Dragging inside moves it.
  function draw() {
    const b = outline(chosen), wide = pixels()
    if (!box) {
      box = L.rectangle(b, { color: '#fff', weight: 2, fillColor: '#1f5f8b', fillOpacity: 0.08, interactive: false }).addTo(map)
      centre = L.marker(b.getCenter(), { draggable: true, icon: L.divIcon() }).addTo(map)
      centre.on('drag', () => { const c = centre.getLatLng(); move(c.lng, c.lat) }).on('dragend', settle)
      corners = [0, 1, 2, 3].map(i => {
        const m = L.marker(b.getCenter(), { draggable: true, icon: L.divIcon({ className: 'corner', iconSize: [12, 12] }) }).addTo(map)
        return m.on('drag', () => resize(i, m.getLatLng())).on('dragend', settle)
      })
    }
    box.setBounds(b)
    const points = [b.getSouthWest(), b.getSouthEast(), b.getNorthEast(), b.getNorthWest()]
    corners.forEach((m, i) => { m.setLatLng(points[i]); m.setOpacity(wide > 40 ? 1 : 0); m.dragging[wide > 40 ? 'enable' : 'disable']() })
    centre.setLatLng(b.getCenter())
    tell(describe())
  }
  function settle() {
    if (mode === 'flat') {
      const wide = pixels(), small = wide < 24
      draw()
      centre.setIcon(L.divIcon({ className: small ? 'spot' : 'area', iconSize: small ? [22, 22] : [wide, wide] }))
    } else globe.mark(chosen.lon, chosen.lat)
    if (chosen.model === 'global') estimate()
    else tell(`${describe()}, ${t('measured')}`)
    measured()
  }
  const describe = () => `${label(chosen)}, ${num(side, 0)} m × ${num(side, 0)} m`
  async function estimate() {
    const mine = chosen
    tell(`${describe()}, ${t('estimated')}`)
    $('mapUse').disabled = true
    try {
      const g = await engine.globalPlace(mine.lon, mine.lat)
      if (mine !== chosen) return
      tell(`${describe()}, ${t('estimated')}: ${t('altitude')} ${num(g.elevation, 0)} m, ${t('slope')} ${num(g.slope)}°`)
      $('mapUse').disabled = false
    } catch (e) { if (mine === chosen) tell(e.message === 'no-data' ? t('nodata') : e.message, true) }
  }
  // What the global maps say about the chosen place
  async function measured() {
    const { lon, lat } = chosen, mine = chosen, rows = [[t('name'), feature(lon, lat) || '–']]
    const show = () => $('spot').replaceChildren(...rows.map(([a, b]) => { const r = document.createElement('tr'); for (const [kind, text] of [['th', a], ['td', b]]) { const c = document.createElement(kind); c.textContent = text; r.append(c) } return r }))
    for (const [name, about] of Object.entries(info.layers)) {
      try {
        const v = (await layers.load(name)).nearest(lon, lat)
        if (mine !== chosen) return
        rows.push([about[lang], v === v ? num(v, about.factor < 0.01 ? 3 : about.factor < 1 ? 1 : 0) + (about.unit === '°' ? '°' : ' ' + about.unit) : t('nomeasure')])
        show()
      } catch { /* the other maps still help */ }
    }
  }
  // The smallest named feature around a place
  function feature(lon, lat) {
    let best = null, small = Infinity
    for (const f of features) {
      const x = ((lon - f[2] + 540) % 360 - 180) * Math.cos(lat * Math.PI / 180), y = lat - f[3]
      if (f[4] < small && Math.hypot(x, y) * DEGREE / 1000 < f[4] / 2) { best = f; small = f[4] }
    }
    return best?.[0]
  }
  function move(lon, lat) {
    if (model) { lon = Math.max(model.w, Math.min(model.e, lon)); lat = Math.max(model.s, Math.min(model.n, lat)) }
    chosen = { ...chosen, lon: +lon.toFixed(5), lat: +lat.toFixed(5) }
    if (mode === 'flat') draw()
  }
  function resize(i, to) {
    const b = outline(chosen), fixed = [b.getNorthEast(), b.getNorthWest(), b.getSouthWest(), b.getSouthEast()][i], f = info.fields.size, k = Math.cos(chosen.lat * Math.PI / 180)
    const want = Math.max(Math.abs(to.lng - fixed.lng) * k, Math.abs(to.lat - fixed.lat)) * DEGREE / values.scale
    side = Math.max(f.lo, Math.min(f.hi, Math.round(want / f.step) * f.step)) * values.scale
    const half = side / 2 / DEGREE
    move(fixed.lng + (i === 1 || i === 2 ? half : -half) / k, fixed.lat + (i > 1 ? half : -half))
  }
  function forget() {
    asked++
    model = null
    for (const l of [layer, sharp]) if (l) map.removeLayer(l)
    layer = sharp = null
  }
  function choose(product, lon, lat) {
    if (product !== model?.model) forget()
    chosen = { model: product }
    map?.setMaxZoom(model ? CLOSE : FAR)
    move(lon, lat)
    $('mapUse').disabled = product === 'global'
    settle()
  }
  function approach() {
    if (pixels() < 80) map.setView([chosen.lat, chosen.lon], Math.min(CLOSE, Math.round(Math.log2(260 * 360 / 512 * DEGREE / side))))
  }
  async function open(product, at) {
    const mine = ++asked
    tell(t('loadmodel'))
    try {
      const m = await engine.model(product), picture = await engine.modelPicture(product)
      if (mine !== asked) return
      const [w, s, e, n] = m.bounds
      for (const l of [layer, sharp]) if (l) map.removeLayer(l)
      sharp = null
      layer = L.imageOverlay(picture, [[s, w], [n, e]], { interactive: false }).addTo(map)
      model = { ...m, w, s, e, n }
      if (map.getBoundsZoom([[s, w], [n, e]]) > map.getZoom()) map.fitBounds([[s, w], [n, e]])
      choose(product, at?.lng ?? (w + e) / 2, at?.lat ?? (s + n) / 2)
    } catch (err) { if (mine === asked) tell(err.message, true) }
  }
  // Sharper relief of the visible part of the model
  let wait
  function sharpen() {
    clearTimeout(wait)
    if (!model || map.getZoom() < 12) return
    wait = setTimeout(async () => {
      const mine = model, v = map.getBounds(), p = v.pad(0.25), zoom = map.getZoom()
      const cut = [Math.max(model.w, p.getWest()), Math.max(model.s, p.getSouth()), Math.min(model.e, p.getEast()), Math.min(model.n, p.getNorth())]
      if (cut[0] >= cut[2] || cut[1] >= cut[3] || (sharp && sharp.zoom >= zoom && sharp.getBounds().contains(v))) return
      try {
        const picture = await engine.detail(model.model, ...cut.map(a => +a.toFixed(6)), Math.min(900, Math.round(map.getSize().x)))
        if (mine !== model) return
        const next = L.imageOverlay(picture, [[cut[1], cut[0]], [cut[3], cut[2]]], { interactive: false, zIndex: 2 }).addTo(map), last = sharp
        next.zoom = zoom
        sharp = next
        next.once('load', () => { if (last) map.removeLayer(last) })
      } catch { /* the overview stays */ }
    }, 300)
  }

  function create() {
    map = L.map('map', { crs: L.CRS.EPSG4326, center: [18.45, 77.4], zoom: 6, minZoom: 1, maxZoom: FAR, attributionControl: true })
    map.attributionControl.setPrefix('')
    const canvas = L.canvas({ padding: 0.4 })
    outlines = L.layerGroup(models.map(([product, w, s, e, n]) => L.rectangle([[s, w], [n, e]], { renderer: canvas, color: '#00e0ff', weight: 1.5, fillOpacity: 0.12 })
      .on('click', ev => {
        L.DomEvent.stopPropagation(ev)
        if (model?.model !== product) return open(product, ev.latlng)
        choose(product, ev.latlng.lng, ev.latlng.lat)
        approach()
      }))).addTo(map)
    map.on('click', e => choose('global', L.Util.wrapNum(e.latlng.lng, [-180, 180], true), Math.max(-88, Math.min(88, e.latlng.lat))))
    map.on('zoomend', () => { if (chosen) settle() }).on('moveend', sharpen)
  }
  // A picture or measured values under the flat map
  async function flatLayer() {
    const p = PICTURES[shown], common = { maxZoom: CLOSE, noWrap: true, bounds: [[-90, -180], [90, 180]], attribution: 'HiRISE: NASA/JPL/University of Arizona/USGS' }
    let next
    if (p) {
      next = L.gridLayer({ ...common, maxNativeZoom: p.deep, attribution: p.by + ', ' + common.attribution })
      next.createTile = ({ x, y, z }, done) => Object.assign(new Image(), { alt: '', onload() { done(null, this) }, onerror() { done(Error(), this) }, src: p.url(z, x, y) })
    } else {
      const [values, high] = await Promise.all([layers.load(shown), layers.load('elevation')])
      next = L.gridLayer({ ...common, attribution: short(info.layers[shown].source) + ', ' + common.attribution })
      next.createTile = ({ x, y, z }) => { const c = document.createElement('canvas'), size = 180 / 2 ** z; c.width = c.height = 128; layers.paint(c, values, high, x * size - 180, 90 - y * size, size); return c }
    }
    if (base) map.removeLayer(base)
    base = next.addTo(map)
  }

  const short = source => info.sources[source].split('). ')[0] + ')'
  function legend() {
    const about = info.layers[shown]
    $('legend').hidden = !about
    if (!about) return
    const s = layers.stops(shown), low = s[0][0], high = s.at(-1)[0], ticks = shown === 'elevation' ? [-8000, 0, 8000, 16000] : [about.low, (about.low + about.high) / 2, about.high]
    $('legendName').textContent = about[lang] + (about.unit ? ` in ${about.unit}` : '')
    $('legendRamp').style.background = `linear-gradient(90deg, ${s.map(([v, c]) => `${c} ${100 * (v - low) / (high - low)}%`)})`
    $('legendTicks').replaceChildren(...ticks.map(v => { const e = document.createElement('span'); e.textContent = num(v, 3); e.style.left = 100 * (v - low) / (high - low) + '%'; return e }))
    $('legendSource').textContent = short(about.source)
    $('legendSource').href = info.sources[about.source].match(/https:\S+/)[0]
  }
  async function display() {
    legend()
    try { await (mode === 'globe' ? globe.show(shown) : flatLayer()) } catch (e) { tell(e.message, true) }
  }
  async function setMode(next) {
    mode = next
    document.querySelectorAll('#mapMode button').forEach(b => b.setAttribute('aria-pressed', b.dataset.mode === mode))
    $('globe').hidden = $('globeNames').hidden = $('raiseBox').hidden = mode !== 'globe'
    $('map').hidden = mode !== 'flat'
    if (mode === 'flat') {
      if (!map) create()
      map.invalidateSize()
      if (chosen) {
        map.setView([chosen.lat, chosen.lon], Math.max(map.getZoom(), 7))
        if (chosen.model !== 'global' && model?.model !== chosen.model) open(chosen.model, { lng: chosen.lon, lat: chosen.lat })
        else settle()
      } else map.setView([globe.eye.lat, globe.eye.lon], Math.max(1, Math.min(9, Math.round(Math.log2(2.6 / globe.eye.far)) + 2)))
    } else if (chosen) globe.fly(chosen.lon, chosen.lat)
    await display()
    globe.draw()
  }
  function pick(lon, lat) { choose(covering(lon, lat), lon, Math.max(-88, Math.min(88, lat))) }

  async function show() {
    $('mapPanel').hidden = false
    drive.stop()
    side = metres()
    if (!globe) {
      tell(t('loadmap'))
      const names = await (await get('globe/names.json')).json()
      models = await engine.models()
      // ridges, trenches, scarps and albedo markings give way to mountains, plains and craters
      const rank = ([, kind, , , size]) => size * (['DO', 'FO', 'RU', 'SU', 'MA', 'CA', 'RI'].includes(kind) ? 0.25 : 1)
      features = [...Object.entries(SITES).map(([name, at]) => [name, 'site', ...at, 0]), ...names.sort((a, b) => rank(b) - rank(a))]
      globe = createGlobe($('globe'), $('globeNames'), pick)
      words()
      $('placeList').replaceChildren(...[...Object.keys(PLACES), ...names.map(n => n[0])].map(n => new Option('', n)))
      await globe.start(models, features)
      if (values.place) { const [m, lon, lat] = values.place.split(','); choose(m, +lon, +lat) }
    }
    await setMode(mode)
    if (!chosen) tell(t('pickarea'))
  }
  function search() {
    const text = $('jump').value.trim().toLowerCase(), key = Object.keys(PLACES).find(k => k.toLowerCase() === text), f = features.find(f => f[0].toLowerCase() === text)
    if (!key && !f) return
    const [lon, lat, size] = key ? [...PLACES[key], 0] : f.slice(2)
    if (mode === 'globe') globe.fly(lon, lat, size ? Math.max(0.06, Math.min(3, 2.2 * size / 3389)) : 0.12, size > 1500 ? 0 : 45)
    else map.setView([lat, lon], size ? Math.max(2, Math.min(10, Math.round(Math.log2(12000 / size)) + 1)) : 9)
    if (key) pick(lon, lat)
  }
  function words() {
    const group = (name, list) => { const g = document.createElement('optgroup'); g.label = t(name); g.append(...list.map(([k, text]) => new Option(text, k))); return g }
    $('layer').replaceChildren(group('pictures', Object.keys(PICTURES).map(k => [k, t(k)])), group('measurements', Object.entries(info.layers).map(([k, a]) => [k, a[lang]])))
    $('layer').value = shown
    legend()
  }
  async function use(p) {
    values.place = `${p.model},${p.lon},${p.lat}`
    const rocks = (await layers.load('rocks')).nearest(p.lon, p.lat), { lo, hi } = info.fields.rocks
    if (rocks === rocks) values.rocks = Math.min(hi, Math.max(lo, rocks / 100))
    $('mapPanel').hidden = true
    build()
    make(false)
  }
  function refresh() {
    const real = !!values.place, estimated = values.place.startsWith('global,')
    document.querySelectorAll('#source button').forEach(b => b.setAttribute('aria-pressed', (b.dataset.source === 'real') === real))
    $('where').hidden = !real
    $('regionPick').hidden = real && !estimated
    if (real) {
      const [m, lon, lat] = values.place.split(',')
      $('placeName').textContent = label({ lon: +lon, lat: +lat }) + (estimated ? `, ${t('guess')}` : '')
      $('placeName').title = estimated ? t('estimated') : m
    }
    document.querySelectorAll('.field').forEach(f => { f.hidden = real && !estimated && info.from_data.includes(f.dataset.key) })
    if (globe) { words(); if (chosen) settle() }
  }

  $('source').onclick = e => {
    if (e.target.dataset.source === 'made' && values.place) { values.place = ''; refresh(); make(true) }
    if (e.target.dataset.source === 'real' && !values.place) show().catch(e => tell(e.message, true))
  }
  $('openMap').onclick = () => show().catch(e => tell(e.message, true))
  $('mapClose').onclick = () => { $('mapPanel').hidden = true }
  $('mapUse').onclick = () => { values.size = +(side / values.scale).toFixed(4); use(chosen).catch(e => tell(e.message, true)) }
  $('mapMode').onclick = e => { if (e.target.dataset.mode && e.target.dataset.mode !== mode) setMode(e.target.dataset.mode) }
  $('layer').onchange = () => { shown = $('layer').value; display() }
  $('raise').oninput = () => { $('raiseBy').textContent = $('raise').value + '×'; globe.exaggerate(+$('raise').value) }
  $('showModels').onchange = () => { const on = $('showModels').checked; globe.models(on); if (map) outlines[on ? 'addTo' : 'removeFrom'](map) }
  $('jump').onchange = search
  $('randomPlace').onclick = async () => {
    say(t('searching'))
    try { await use(await engine.randomPlace(metres())) } catch (e) { say(e.message, true) }
  }
  return { refresh, show, use, open, choose, approach, setMode, get map() { return map }, get globe() { return globe }, get chosen() { return chosen } }
})()
