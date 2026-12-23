// Mars as a globe. The relief comes from the elevation map and can be exaggerated, on it lies a picture or a map of measured values.
const createGlobe = (canvas, names, picked) => {
  const RADIUS = 3389.5, RAD = Math.PI / 180, GRID = 48, ROOT = 2, NEAR = 0.03, FAR = 5, HIGHEST = 21.3
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true }), scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(35, 1, 0.01, 10)
  const shared = { heights: { value: null }, colours: { value: null }, measured: { value: 0 }, raise: { value: 10 / RADIUS }, steep: { value: 11 } }
  const eye = { lon: -105, lat: 8, far: 3.3, heading: 0, tilt: 0 }
  const loader = new THREE.TextureLoader(), blank = new THREE.DataTexture(new Uint8Array([150, 150, 150, 255]), 1, 1)
  blank.needsUpdate = true
  let high = null, source = 'viking', tiles = new Map(), frame = 0, queued = 0, footprints = null, features = [], marker = null

  const direction = (lon, lat) => new THREE.Vector3(Math.cos(lat * RAD) * Math.cos(lon * RAD), Math.cos(lat * RAD) * Math.sin(lon * RAD), Math.sin(lat * RAD))
  const surface = (lon, lat) => 1 + shared.raise.value * high.value(lon, lat) / 1000
  const degrees = p => [Math.atan2(p.y, p.x) / RAD, Math.asin(p.z / p.length()) / RAD]
  const wrap = lon => ((lon + 180) % 360 + 360) % 360 - 180

  // ---------- surface ----------

  const POSITION = `uniform sampler2D heights;
    uniform float raise;
    varying vec2 spot;
    vec3 raised(vec2 place, float more) {
      spot = vec2((place.x + 180.0) / 360.0, (90.0 - place.y) / 180.0);
      vec2 a = radians(place);
      return (1.0 + raise * (texture2D(heights, spot).r + more)) * vec3(cos(a.y) * cos(a.x), cos(a.y) * sin(a.x), sin(a.y));
    }`
  const vertexShader = `${POSITION}
    uniform vec4 box;
    varying vec2 within;
    void main() {
      within = position.xy;
      gl_Position = projectionMatrix * modelViewMatrix * vec4(raised(box.xy + position.xy * box.zw, -3.0 * position.z), 1.0);
    }`
  // Light from the north-west, 45° high, as on printed maps
  const fragmentShader = `uniform sampler2D heights, colours, picture;
    uniform float measured, steep;
    varying vec2 spot, within;
    void main() {
      vec2 slope = texture2D(heights, spot).gb * (measured > 0.5 ? steep : 0.5 * steep);
      float light = clamp((1.0 + 0.707 * (slope.x - slope.y)) / length(vec3(slope, 1.0)), 0.25, 1.4);
      if (measured > 0.5) light = 0.35 + 0.65 * light;
      gl_FragColor = vec4(light * (measured > 0.5 ? texture2D(colours, spot).rgb : texture2D(picture, within).rgb), 1.0);
    }`

  // A square with an edge that hangs down and hides the gaps between tiles of different size
  const patch = new THREE.BufferGeometry(), side = GRID + 3, corner = [], index = []
  for (let i = 0; i < side; i++) for (let j = 0; j < side; j++) {
    const x = (j - 1) / GRID, y = (i - 1) / GRID, cut = v => Math.max(0, Math.min(1, v))
    corner.push(cut(x), cut(y), x !== cut(x) || y !== cut(y) ? 1 : 0)
    if (i && j) { const a = i * side + j; index.push(a - side - 1, a - side, a, a - side - 1, a, a - 1) }
  }
  patch.setAttribute('position', new THREE.Float32BufferAttribute(corner, 3))
  patch.setIndex(index)

  function tile(z, x, y) {
    const key = `${z}/${x}/${y}`
    let one = tiles.get(key)
    if (!one) {
      const size = 180 / 2 ** z, west = x * size - 180, south = 90 - (y + 1) * size, picture = { value: blank }
      const mesh = new THREE.Mesh(patch, new THREE.ShaderMaterial({ vertexShader, fragmentShader, uniforms: { ...shared, picture, box: { value: new THREE.Vector4(west, south, size, size) } } }))
      mesh.frustumCulled = false
      one = { z, x, y, mesh, size: size * RAD, middle: direction(west + size / 2, south + size / 2), ready: !PICTURES[source] }
      one.load = () => {
        one.load = null
        if (!one.ready) loader.load(PICTURES[source].url(z, x, y), map => { map.anisotropy = 4; picture.value = map; one.ready = true; draw() }, undefined, () => {})
      }
      tiles.set(key, one)
      scene.add(mesh)
    }
    one.used = frame
    return one
  }
  function clear() {
    for (const [key, one] of tiles) drop(key, one)
  }
  function drop(key, one) {
    scene.remove(one.mesh)
    const map = one.mesh.material.uniforms.picture.value
    if (map !== blank) map.dispose()
    one.mesh.material.dispose()
    tiles.delete(key)
  }
  // Finer tiles where they appear large, but only once all four of them have arrived
  function select(one, outside, focal) {
    const { z, x, y, middle, size } = one, away = middle.distanceTo(camera.position), reach = 0.75 * size + shared.raise.value * HIGHEST
    const horizon = Math.acos(Math.min(1, 1 / camera.position.length())) + Math.acos(1 / (1 + shared.raise.value * HIGHEST))
    if (middle.angleTo(camera.position) > horizon + 0.75 * size || !outside.intersectsSphere(new THREE.Sphere(middle, reach))) return
    one.load?.()
    if (z < (PICTURES[source]?.deep ?? 5) && size * focal / Math.max(away - reach, 0.3 * eye.far) > 420) {
      const parts = [[0, 0], [1, 0], [0, 1], [1, 1]].map(([a, b]) => tile(z + 1, 2 * x + a, 2 * y + b))
      parts.forEach(p => p.load?.())
      if (parts.every(p => p.ready)) return parts.forEach(p => select(p, outside, focal))
    }
    one.mesh.visible = true
  }

  // ---------- view ----------

  function look() {
    const up = direction(eye.lon, eye.lat), a = eye.lon * RAD, b = eye.lat * RAD, h = eye.heading * RAD, k = eye.tilt * RAD
    const north = new THREE.Vector3(-Math.sin(b) * Math.cos(a), -Math.sin(b) * Math.sin(a), Math.cos(b)), east = new THREE.Vector3(-Math.sin(a), Math.cos(a), 0)
    const ahead = north.multiplyScalar(Math.cos(h)).addScaledVector(east, Math.sin(h)), target = up.clone().multiplyScalar(surface(eye.lon, eye.lat))
    camera.position.copy(target).addScaledVector(up, eye.far * Math.cos(k)).addScaledVector(ahead, -eye.far * Math.sin(k))
    const lowest = surface(...degrees(camera.position)) + 0.1 * NEAR
    if (camera.position.length() < lowest) camera.position.setLength(lowest)
    camera.up.copy(up).multiplyScalar(Math.sin(k)).addScaledVector(ahead, Math.cos(k))
    camera.near = 0.05 * eye.far
    camera.far = eye.far + 3
    camera.updateProjectionMatrix()
    camera.lookAt(target)
    camera.updateMatrixWorld()
  }
  const draw = () => { queued ||= requestAnimationFrame(render) }
  function render() {
    queued = 0
    if (!high || !canvas.clientWidth) return
    frame++
    look()
    const outside = new THREE.Frustum().setFromProjectionMatrix(new THREE.Matrix4().multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse))
    tiles.forEach(one => { one.mesh.visible = false })
    for (let y = 0; y < 2 ** ROOT; y++) for (let x = 0; x < 2 ** (ROOT + 1); x++) select(tile(ROOT, x, y), outside, canvas.clientHeight / (2 * Math.tan(camera.fov * RAD / 2)))
    if (tiles.size > 700) for (const [key, one] of tiles) if (one.z > ROOT && one.used < frame - 60) drop(key, one)
    scene.background = new THREE.Color(css('--view'))
    renderer.render(scene, camera)
    label()
  }
  function resize() {
    if (!canvas.parentElement.clientWidth) return
    const { clientWidth: w, clientHeight: h } = canvas.parentElement
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2))
    renderer.setSize(w, h, false)
    camera.aspect = w / h
    camera.fov = w < h ? 2 * Math.atan(Math.tan(17.5 * RAD) * h / w) / RAD : 35
    draw()
  }
  new ResizeObserver(resize).observe(canvas.parentElement)

  // Place in pixels, null behind the horizon
  function onScreen(lon, lat) {
    const p = direction(lon, lat)
    if (p.dot(camera.position) < 1) return null
    p.multiplyScalar(surface(lon, lat)).project(camera)
    return Math.abs(p.x) < 1 && Math.abs(p.y) < 1 ? [(p.x + 1) / 2 * canvas.clientWidth, (1 - p.y) / 2 * canvas.clientHeight] : null
  }
  // The largest features first, names that would cover another one are left out
  function label() {
    const taken = [], shown = [], focal = canvas.clientHeight / (2 * Math.tan(camera.fov * RAD / 2))
    const put = (text, kind, at, wide) => {
      const box = kind === 'here' ? [at[0] - 9, at[1] - 9, at[0] + 9, at[1] + 9] : [at[0] - wide / 2, at[1] - 9, at[0] + wide / 2, at[1] + 9]
      if (kind !== 'here' && taken.some(b => box[0] < b[2] && box[2] > b[0] && box[1] < b[3] && box[3] > b[1])) return
      taken.push(box)
      shown.push([text, kind, at])
    }
    if (marker) { const at = onScreen(...marker); if (at) put('', 'here', at) }
    for (const [name, kind, lon, lat, size] of features) {
      if (shown.length > 32) break
      const pixels = size / RADIUS * focal / eye.far
      if (kind !== 'site' && (pixels < 55 || pixels > 2.5 * canvas.clientHeight)) continue
      const at = onScreen(lon, lat)
      if (at) put(name, kind === 'site' ? 'site' : '', at, 7 * name.length + 12)
    }
    while (names.children.length < shown.length) names.append(document.createElement('span'))
    ;[...names.children].forEach((e, i) => {
      e.hidden = !shown[i]
      if (!shown[i]) return
      e.textContent = shown[i][0]
      e.className = shown[i][1]
      e.style.transform = `translate(${shown[i][2].map(v => v.toFixed(1) + 'px').join()}) translate(-50%, -50%)`
    })
  }

  // First point of the relief under the pointer
  function hit(x, y) {
    const ray = new THREE.Vector3(2 * x / canvas.clientWidth - 1, 1 - 2 * y / canvas.clientHeight, 0.5).unproject(camera).sub(camera.position).normalize()
    const top = 1 + shared.raise.value * HIGHEST, b = camera.position.dot(ray), c = camera.position.lengthSq() - top * top, root = b * b - c
    if (root < 0) return null
    const at = s => camera.position.clone().addScaledVector(ray, s), under = s => { const p = at(s); return p.length() < surface(...degrees(p)) }
    const end = -b + Math.sqrt(root)
    let from = Math.max(0, -b - Math.sqrt(root)), step = (end - from) / 600
    for (let s = from; s < end; from = s, s += step) if (under(s)) {
      let to = s
      for (let i = 0; i < 14; i++) { const m = (from + to) / 2; if (under(m)) to = m; else from = m }
      return degrees(at(to))
    }
    return null
  }

  // ---------- control: drag to turn, right button or Ctrl to tilt, wheel to zoom ----------

  const fingers = new Map()
  let moved = 0, flight = 0
  const local = e => { const r = canvas.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top] }
  function turn(dx, dy) {
    const k = 2 * Math.tan(camera.fov * RAD / 2) * Math.min(eye.far, 2.2) / canvas.clientHeight / RAD, h = eye.heading * RAD, c = Math.cos(h), s = Math.sin(h)
    eye.lon = wrap(eye.lon - k * (dx * c + dy * s) / Math.max(0.12, Math.cos(eye.lat * RAD)))
    eye.lat = Math.max(-89, Math.min(89, eye.lat + k * (dy * c - dx * s)))
  }
  function lean(dx, dy) {
    eye.heading = (eye.heading + 0.3 * dx) % 360
    eye.tilt = Math.max(0, Math.min(78, eye.tilt - 0.3 * dy))
  }
  function zoom(by, at) {
    const p = by < 1 && at && hit(...at), before = eye.far
    eye.far = Math.max(NEAR, Math.min(FAR, eye.far * by))
    if (!p) return
    const k = 1 - eye.far / before
    eye.lon = wrap(eye.lon + k * wrap(p[0] - eye.lon))
    eye.lat += k * (p[1] - eye.lat)
  }
  canvas.addEventListener('contextmenu', e => e.preventDefault())
  canvas.addEventListener('pointerdown', e => { canvas.setPointerCapture(e.pointerId); fingers.set(e.pointerId, local(e)); moved = fingers.size > 1 ? 99 : 0; cancelAnimationFrame(flight) })
  canvas.addEventListener('pointermove', e => {
    const old = fingers.get(e.pointerId), now = local(e)
    if (!old) return
    const dx = now[0] - old[0], dy = now[1] - old[1]
    moved += Math.hypot(dx, dy)
    if (fingers.size === 2) {
      const other = [...fingers].find(([id]) => id !== e.pointerId)[1], wide = p => Math.hypot(p[0] - other[0], p[1] - other[1])
      zoom(wide(old) / Math.max(1, wide(now)))
      lean(0, dy / 2)
    } else if (e.buttons & 2 || e.ctrlKey) lean(dx, dy)
    else if (moved > 4) turn(dx, dy)
    fingers.set(e.pointerId, now)
    draw()
  })
  canvas.addEventListener('pointerup', e => {
    fingers.delete(e.pointerId)
    if (moved > 4 || e.button) return
    const p = hit(...local(e))
    if (p) picked(...p)
  })
  canvas.addEventListener('pointercancel', e => fingers.delete(e.pointerId))
  canvas.addEventListener('wheel', e => { e.preventDefault(); cancelAnimationFrame(flight); zoom(Math.exp(Math.max(-0.4, Math.min(0.4, e.deltaY * 0.0015))), local(e)); draw() }, { passive: false })

  function fly(lon, lat, far = eye.far, tilt = eye.tilt) {
    cancelAnimationFrame(flight)
    const from = { ...eye }, by = wrap(lon - eye.lon), begin = performance.now(), time = matchMedia('(prefers-reduced-motion: reduce)').matches ? 1 : 1100
    const step = now => {
      const s = Math.min(1, Math.max(0, now - begin) / time), k = s * s * (3 - 2 * s)
      eye.lon = wrap(from.lon + k * by)
      eye.lat = from.lat + k * (lat - from.lat)
      eye.far = Math.exp(Math.log(from.far) + k * Math.log(far / from.far)) + 0.6 * Math.sin(Math.PI * k) * Math.min(1, Math.abs(by) / 90)
      eye.tilt = from.tilt + k * (tilt - from.tilt)
      draw()
      if (s < 1) flight = requestAnimationFrame(step)
    }
    flight = requestAnimationFrame(step)
  }

  // ---------- content ----------

  function texture(data, kind) {
    const map = new THREE.DataTexture(data, layers.COLUMNS, layers.ROWS, THREE.RGBAFormat, kind)
    map.wrapS = THREE.RepeatWrapping
    map.magFilter = map.minFilter = THREE.LinearFilter
    map.needsUpdate = true
    return map
  }
  async function start(models, list) {
    high = await layers.load('elevation')
    const half = THREE.DataUtils.toHalfFloat, data = new Uint16Array(4 * layers.ROWS * layers.COLUMNS)
    for (let i = 0, o = 0; i < layers.ROWS; i++) for (let j = 0; j < layers.COLUMNS; j++, o += 4) {
      const [east, north] = layers.gradient(high, i, j)
      data[o] = half(high.cell(i, j) / 1000)
      data[o + 1] = half(east)
      data[o + 2] = half(north)
    }
    shared.heights.value = texture(data, THREE.HalfFloatType)
    const lines = models.flatMap(([, w, s, e, n]) => [w, s, 0, e, s, 0, e, s, 0, e, n, 0, e, n, 0, w, n, 0, w, n, 0, w, s, 0]), g = new THREE.BufferGeometry()
    g.setAttribute('position', new THREE.Float32BufferAttribute(lines, 3))
    footprints = new THREE.LineSegments(g, new THREE.ShaderMaterial({ uniforms: shared, vertexShader: `${POSITION}
      void main() { gl_Position = projectionMatrix * modelViewMatrix * vec4(raised(position.xy, 0.0), 1.0); gl_Position.z -= 0.002 * gl_Position.w; }`,
    fragmentShader: 'void main() { gl_FragColor = vec4(0.0, 0.88, 1.0, 1.0); }' }))
    footprints.frustumCulled = false
    scene.add(footprints)
    features = list
    resize()
  }
  async function show(name) {
    const values = PICTURES[name] ? null : await layers.load(name)
    clear()
    source = name
    shared.measured.value = values ? 1 : 0
    if (values) {
      shared.colours.value?.dispose()
      shared.colours.value = texture(layers.picture(values), THREE.UnsignedByteType)
    }
    draw()
  }
  return {
    start, show, fly, draw, hit, eye,
    exaggerate(k) { shared.raise.value = k / RADIUS; shared.steep.value = 6 + 0.5 * k; draw() },
    models(on) { footprints.visible = on; draw() },
    mark(lon, lat) { marker = [lon, lat]; draw() },
  }
}
