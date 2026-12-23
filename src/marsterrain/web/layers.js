// Global maps with 8 values per degree, made by scripts/build_globe.py. First row north, first column 180° W.
const layers = (() => {
  const COLUMNS = 2880, ROWS = 1440, RAD = Math.PI / 180, CELL = 3389500 * RAD / 8, EMPTY = [128, 142, 153]
  const EVEN = ['#fff6dc', '#fdd99b', '#f8b065', '#ec7f45', '#d14f35', '#a3292f', '#6b1130', '#360a26']       // none of them is as grey as a gap in the data
  const RAMPS = {
    elevation: [[-8200, '#24124d'], [-5000, '#1f4e8c'], [-2500, '#2f8f9d'], [0, '#86b875'], [2000, '#e0c66a'], [5000, '#d08a4a'], [9000, '#a9563a'], [14000, '#d9b8ab'], [21200, '#ffffff']],
    albedo: ['#1c1c1c', '#f4f4f4'],
  }
  const stops = name => { const { low, high } = info.layers[name], r = RAMPS[name] ?? EVEN; return Array.isArray(r[0]) ? r : r.map((c, i) => [low + (high - low) * i / (r.length - 1), c]) }

  // Colours for 1024 steps between the lowest and the highest stop
  function table(name) {
    const s = stops(name).map(([v, c]) => [v, [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16))]), low = s[0][0], high = s.at(-1)[0], rgb = new Uint8Array(3 * 1024)
    for (let i = 0, k = 0; i < 1024; i++) {
      const v = low + (high - low) * i / 1023
      while (k < s.length - 2 && v > s[k + 1][0]) k++
      const a = Math.min(1, (v - s[k][0]) / (s[k + 1][0] - s[k][0]))
      for (let c = 0; c < 3; c++) rgb[3 * i + c] = s[k][1][c] * (1 - a) + s[k + 1][1][c] * a
    }
    return { rgb, at: v => 3 * Math.max(0, Math.min(1023, Math.round((v - low) / (high - low) * 1023))) }
  }

  const loaded = {}
  const load = name => loaded[name] ??= (async () => {
    const about = info.layers[name], r = await fetch(`globe/${name}.z`)
    if (!r.ok) throw Error(t('offline'))
    const bytes = await new Response(r.body.pipeThrough(new DecompressionStream('deflate'))).arrayBuffer()
    const raw = new (about.type === '<i2' ? Int16Array : Uint8Array)(bytes)
    for (let i = 0; i < raw.length; i++) if (i % COLUMNS) raw[i] += raw[i - 1]         // stored as differences along each row
    const cell = (i, j) => { const v = raw[Math.max(0, Math.min(ROWS - 1, i)) * COLUMNS + (j + 2 * COLUMNS) % COLUMNS]; return v === about.empty ? NaN : v * about.factor + about.offset }
    const nearest = (lon, lat) => cell(Math.floor((90 - lat) * 8), Math.floor((lon + 180) * 8))
    const value = (lon, lat) => {
      const v = (90 - lat) * 8 - 0.5, u = (lon + 180) * 8 - 0.5, i = Math.floor(v), j = Math.floor(u), a = u - j, b = v - i
      const z = (cell(i, j) * (1 - a) + cell(i, j + 1) * a) * (1 - b) + (cell(i + 1, j) * (1 - a) + cell(i + 1, j + 1) * a) * b
      return z === z ? z : nearest(lon, lat)
    }
    return { name, raw, cell, nearest, value, colours: table(name) }
  })().catch(e => { delete loaded[name]; throw e })

  // The whole map as a picture with four bytes per value
  function picture({ raw, name, colours: { rgb, at } }) {
    const { factor, offset, empty } = info.layers[name], out = new Uint8Array(4 * raw.length)
    for (let i = 0; i < raw.length; i++) {
      const k = at(raw[i] * factor + offset)
      for (let c = 0; c < 3; c++) out[4 * i + c] = raw[i] === empty ? EMPTY[c] : rgb[k + c]
      out[4 * i + 3] = 255
    }
    return out
  }

  // Slope towards east and north. Close to the poles the columns are closer together, so more of them are skipped.
  function gradient(high, i, j) {
    const cos = Math.cos((90 - (i + 0.5) / 8) * RAD), k = Math.max(1, Math.round(1 / cos))
    return [(high.cell(i, j + k) - high.cell(i, j - k)) / (2 * k * CELL * cos), (high.cell(i - 1, j) - high.cell(i + 1, j)) / (2 * CELL)]
  }

  // One tile of the flat map, coloured by value and shaded with light from the north-west
  function paint(canvas, layer, high, west, north, size) {
    const n = canvas.width, g = canvas.getContext('2d'), image = g.createImageData(n, n), { rgb, at } = layer.colours, e = Math.max(size / n, 1 / 8), cell = 2 * e * RAD * 3389500
    for (let i = 0, o = 0; i < n; i++) {
      const lat = north - (i + 0.5) * size / n, cos = Math.max(0.05, Math.cos(lat * RAD))
      for (let j = 0; j < n; j++, o += 4) {
        const lon = west + (j + 0.5) * size / n, v = layer.value(lon, lat), k = at(v)
        const x = -6 * (high.value(lon + e, lat) - high.value(lon - e, lat)) / (cell * cos), y = -6 * (high.value(lon, lat + e) - high.value(lon, lat - e)) / cell
        const light = 0.4 + 0.6 * Math.max(0.2, Math.min(1.4, (1 + 0.707 * (y - x)) / Math.hypot(x, y, 1)))
        for (let c = 0; c < 3; c++) image.data[o + c] = light * (v === v ? rgb[k + c] : EMPTY[c])
        image.data[o + 3] = 255
      }
    }
    g.putImageData(image, 0, 0)
  }
  return { load, picture, gradient, paint, stops, COLUMNS, ROWS }
})()

// Pictures of the surface as tiles, 180° / 2^z wide
const PICTURES = {
  viking: { deep: 7, by: 'NASA/JPL Mars Trek', url: (z, x, y) => `https://trek.nasa.gov/tiles/Mars/EQ/Mars_Viking_MDIM21_ClrMosaic_global_232m/1.0.0/default/default028mm/${z}/${y}/${x}.jpg` },
  themis: { deep: 9, by: 'NASA/JPL/ASU, USGS', url: (z, x, y) => usgs('THEMIS', z, x, y) },
  shading: { deep: 8, by: 'NASA, ESA/DLR/FU Berlin, USGS', url: (z, x, y) => usgs('HRSC_MOLA_Blend_Hillshade', z, x, y) },
}
function usgs(layer, z, x, y) {
  const size = 180 / 2 ** z, west = x * size - 180, north = 90 - y * size
  return `https://planetarymaps.usgs.gov/cgi-bin/mapserv?map=/maps/mars/mars_simp_cyl.map&SERVICE=WMS&VERSION=1.1.1&REQUEST=GetMap&LAYERS=${layer}&STYLES=&SRS=EPSG:4326&BBOX=${west},${north - size},${west + size},${north}&WIDTH=256&HEIGHT=256&FORMAT=image/jpeg`
}
