// Choosing a real place on Mars. Orange: areas with a HiRISE terrain model.
const place = (() => {
  const KNOWN = { 'Jezero (Perseverance)': [77.405, 18.49], 'Gale (Curiosity)': [137.38, -4.72], 'Oxia Planum': [-24.5, 18.2], 'Meridiani (Opportunity)': [-5.4, -2.2],
    'Gusev (Spirit)': [175.5, -14.6], 'Valles Marineris': [-69, -11], 'Mawrth Vallis': [-19, 24.3], 'Nili Fossae': [74.5, 21.5] }
  const RADIUS = 3396190
  let map, layer, box, chosen = null, model = null, asked = 0

  const metres = () => values.size * values.scale
  const label = p => `${num(Math.abs(p.lat), 3)}° ${p.lat < 0 ? 'S' : 'N'}, ${num(Math.abs(p.lon), 3)}° ${p.lon < 0 ? 'W' : t('east')}`
  const tell = (text, error) => { $('mapText').textContent = text; $('mapText').classList.toggle('error', !!error) }

  function outline(p) {
    const dy = metres() / 2 / RADIUS * 180 / Math.PI, dx = dy / Math.cos(p.lat * Math.PI / 180)
    return [[p.lat - dy, p.lon - dx], [p.lat + dy, p.lon + dx]]
  }
  function choose(product, lon, lat) {
    chosen = { model: product, lon: +lon.toFixed(5), lat: +lat.toFixed(5) }
    if (box) box.setBounds(outline(chosen))
    else box = L.rectangle(outline(chosen), { color: '#fff', weight: 2, fillColor: '#2f7fb8', fillOpacity: 0.45, interactive: false }).addTo(map)
    $('mapUse').disabled = false
    tell(`${label(chosen)} · ${num(metres(), 0)} × ${num(metres(), 0)} m`)
  }
  async function open(product, at) {
    const mine = ++asked
    tell(t('loadmodel'))
    try {
      const m = await engine.model(product), picture = await engine.modelPicture(product)
      if (mine !== asked) return
      const [w, s, e, n] = m.bounds
      if (layer) map.removeLayer(layer)
      layer = L.imageOverlay(picture, [[s, w], [n, e]], { interactive: false }).addTo(map)
      model = { ...m, w, s, e, n }
      if (map.getBoundsZoom([[s, w], [n, e]]) > map.getZoom()) map.fitBounds([[s, w], [n, e]])
      choose(product, at?.lng ?? (w + e) / 2, at?.lat ?? (s + n) / 2)
    } catch (err) { if (mine === asked) tell(err.message, true) }
  }
  function create(models) {
    map = L.map('map', { crs: L.CRS.EPSG4326, center: [18.45, 77.4], zoom: 6, minZoom: 1, maxZoom: 14, attributionControl: true })
    map.attributionControl.setPrefix('')
    L.tileLayer('https://trek.nasa.gov/tiles/Mars/EQ/Mars_Viking_MDIM21_ClrMosaic_global_232m/1.0.0/default/default028mm/{z}/{y}/{x}.jpg',
      { tileSize: 256, maxNativeZoom: 7, noWrap: true, bounds: [[-90, -180], [90, 180]], attribution: 'NASA/JPL Mars Trek · HiRISE: NASA/JPL/University of Arizona/USGS' }).addTo(map)
    const canvas = L.canvas({ padding: 0.4 })
    for (const [product, w, s, e, n] of models) {
      L.rectangle([[s, w], [n, e]], { renderer: canvas, color: '#ff9a4a', weight: 1.5, fillOpacity: 0.2 })
        .on('click', ev => { L.DomEvent.stopPropagation(ev); model?.model === product ? choose(product, ev.latlng.lng, ev.latlng.lat) : open(product, ev.latlng) }).addTo(map)
    }
    $('jump').replaceChildren(new Option(t('known'), ''), ...Object.keys(KNOWN).map(k => new Option(k, k)))
    $('jump').onchange = () => { const k = KNOWN[$('jump').value]; if (k) map.setView([k[1], k[0]], 7) }
  }

  async function show() {
    $('mapPanel').hidden = false
    drive.stop()
    if (!map) create(await engine.models())
    map.invalidateSize()
    if (chosen && box) box.setBounds(outline(chosen))
    if (!chosen) tell(t('pickarea'))
  }
  function use(p) {
    chosen = p
    values.place = `${p.model},${p.lon},${p.lat}`
    $('mapPanel').hidden = true
    refresh()
    make(false)
  }
  function refresh() {
    const real = !!values.place
    document.querySelectorAll('#source button').forEach(b => b.classList.toggle('on', (b.dataset.source === 'real') === real || (b.dataset.source === 'real' && !$('where').hidden && !real)))
    $('where').hidden = !real
    $('regionPick').hidden = real
    if (real) {
      const [m, lon, lat] = values.place.split(',')
      $('placeName').textContent = label({ lon: +lon, lat: +lat })
      $('placeName').title = m
    }
    document.querySelectorAll('.field').forEach(f => { f.hidden = real && info.from_data.includes(f.dataset.key) })
    if ($('jump').options.length) $('jump').options[0].text = t('known')
  }

  $('source').onclick = e => {
    if (e.target.dataset.source === 'made' && values.place) { values.place = ''; refresh(); make(true) }
    if (e.target.dataset.source === 'real' && !values.place) show()
  }
  $('openMap').onclick = show
  $('mapClose').onclick = () => { $('mapPanel').hidden = true }
  $('mapUse').onclick = () => use(chosen)
  $('randomPlace').onclick = async () => {
    say(t('searching'))
    try { use(await engine.randomPlace(metres())) } catch (e) { say(e.message, true) }
  }
  return { refresh, show, use, open, get chosen() { return chosen } }
})()
