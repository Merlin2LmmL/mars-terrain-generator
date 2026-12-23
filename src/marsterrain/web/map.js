// Choosing a real place on Mars and the size of the area. Orange: HiRISE terrain models, everywhere else only the global model is known.
const place = (() => {
  const KNOWN = { 'Jezero (Perseverance)': [77.405, 18.49], 'Gale (Curiosity)': [137.38, -4.72], 'Oxia Planum': [-24.5, 18.2], 'Meridiani (Opportunity)': [-5.4, -2.2],
    'Gusev (Spirit)': [175.5, -14.6], 'Valles Marineris': [-69, -11], 'Mawrth Vallis': [-19, 24.3], 'Nili Fossae': [74.5, 21.5] }
  const DEGREE = 3396190 * Math.PI / 180, CLOSE = 17, FAR = 14
  let map, layer, sharp, box, corners, centre, side = 0, chosen = null, model = null, asked = 0

  const metres = () => values.size * values.scale
  const label = p => `${num(Math.abs(p.lat), 3)}° ${p.lat < 0 ? 'S' : 'N'}, ${num(Math.abs(p.lon), 3)}° ${p.lon < 0 ? 'W' : t('east')}`
  const tell = (text, error) => { $('mapText').textContent = text; $('mapText').classList.toggle('error', !!error) }
  const pixels = () => side / DEGREE * 512 / 360 * 2 ** map.getZoom()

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
    const wide = pixels(), small = wide < 24
    draw()
    centre.setIcon(L.divIcon({ className: small ? 'spot' : 'area', iconSize: small ? [22, 22] : [wide, wide] }))
    if (chosen.model === 'global') estimate()
    else tell(`${describe()}, ${t('measured')}`)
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
  function move(lon, lat) {
    if (model) { lon = Math.max(model.w, Math.min(model.e, lon)); lat = Math.max(model.s, Math.min(model.n, lat)) }
    chosen = { ...chosen, lon: +lon.toFixed(5), lat: +lat.toFixed(5) }
    draw()
  }
  function resize(i, to) {
    const b = outline(chosen), fixed = [b.getNorthEast(), b.getNorthWest(), b.getSouthWest(), b.getSouthEast()][i], f = info.fields.size, k = Math.cos(chosen.lat * Math.PI / 180)
    const want = Math.max(Math.abs(to.lng - fixed.lng) * k, Math.abs(to.lat - fixed.lat)) * DEGREE / values.scale
    side = Math.max(f.lo, Math.min(f.hi, Math.round(want / f.step) * f.step)) * values.scale
    const half = side / 2 / DEGREE
    move(fixed.lng + (i === 1 || i === 2 ? half : -half) / k, fixed.lat + (i > 1 ? half : -half))
  }
  function choose(product, lon, lat) {
    if (product === 'global') { asked++; model = null; for (const l of [layer, sharp]) if (l) map.removeLayer(l); layer = sharp = null }
    chosen = { model: product }
    map.setMaxZoom(model ? CLOSE : FAR)
    move(lon, lat)
    settle()
    $('mapUse').disabled = product === 'global'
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
  function create(models) {
    map = L.map('map', { crs: L.CRS.EPSG4326, center: [18.45, 77.4], zoom: 6, minZoom: 1, maxZoom: FAR, attributionControl: true })
    map.attributionControl.setPrefix('')
    L.tileLayer('https://trek.nasa.gov/tiles/Mars/EQ/Mars_Viking_MDIM21_ClrMosaic_global_232m/1.0.0/default/default028mm/{z}/{y}/{x}.jpg',
      { tileSize: 256, maxNativeZoom: 7, maxZoom: FAR, noWrap: true, bounds: [[-90, -180], [90, 180]], attribution: 'NASA/JPL Mars Trek, HiRISE: NASA/JPL/University of Arizona/USGS' }).addTo(map)
    const canvas = L.canvas({ padding: 0.4 })
    for (const [product, w, s, e, n] of models) {
      L.rectangle([[s, w], [n, e]], { renderer: canvas, color: '#ff9a4a', weight: 1.5, fillOpacity: 0.2 })
        .on('click', ev => { L.DomEvent.stopPropagation(ev); 
          if (model?.model !== product) return open(product, ev.latlng)
          choose(product, ev.latlng.lng, ev.latlng.lat)
          approach()
        }).addTo(map)
    }
    map.on('click', e => choose('global', L.Util.wrapNum(e.latlng.lng, [-180, 180], true), Math.max(-88, Math.min(88, e.latlng.lat))))
    map.on('zoomend', () => { if (chosen) settle() }).on('moveend', sharpen)
    $('jump').replaceChildren(new Option(t('known'), ''), ...Object.keys(KNOWN).map(k => new Option(k, k)))
    $('jump').onchange = () => { const k = KNOWN[$('jump').value]; if (k) map.setView([k[1], k[0]], 7) }
  }

  async function show() {
    $('mapPanel').hidden = false
    drive.stop()
    if (!map) create(await engine.models())
    map.invalidateSize()
    side = metres()
    if (chosen) settle()
    else tell(t('pickarea'))
  }
  function use(p) {
    values.place = `${p.model},${p.lon},${p.lat}`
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
    if ($('jump').options.length) $('jump').options[0].text = t('known')
  }

  $('source').onclick = e => {
    if (e.target.dataset.source === 'made' && values.place) { values.place = ''; refresh(); make(true) }
    if (e.target.dataset.source === 'real' && !values.place) show()
  }
  $('openMap').onclick = show
  $('mapClose').onclick = () => { $('mapPanel').hidden = true }
  $('mapUse').onclick = () => { values.size = +(side / values.scale).toFixed(4); use(chosen) }
  $('randomPlace').onclick = async () => {
    say(t('searching'))
    try { use(await engine.randomPlace(metres())) } catch (e) { say(e.message, true) }
  }
  return { refresh, show, use, open, choose, approach, get map() { return map }, get chosen() { return chosen } }
})()
