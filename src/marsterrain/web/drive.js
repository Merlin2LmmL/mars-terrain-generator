// Test drive with the rover of physics.js
const drive = (() => {
  const SPEED = 0.6, FAST = 1.4, TURN = 1.7, CURVE = 1.2
  const LOOKS = ['chase', 'front', 'free']
  let ground = null, before = false, rover, car = null, trail, points, state, keys = new Set(), touch = {}, frame = 0, last = 0, look = 'chase', wanted = 0
  const chase = { around: 0, up: 0.27, far: 1.45, heading: 0, moved: 0 }

  // Heights around the rover: fine ones under the wheels, wider ones as far as the LiDAR reaches
  const read = (p, x, y) => {
    const u = (x - p.x0) / p.step, v = (y - p.y0) / p.step, j = Math.floor(u), i = Math.floor(v), a = u - j, b = v - i, k = i * p.n + j
    if (i < 0 || j < 0 || i > p.n - 2 || j > p.n - 2) return NaN
    return (p.z[k] * (1 - a) + p.z[k + 1] * a) * (1 - b) + (p.z[k + p.n] * (1 - a) + p.z[k + p.n + 1] * a) * b
  }
  const at = (x, y) => { const h = read(ground.near, x, y); return h === h ? h : read(ground.far, x, y) }
  const below = (x, y) => {
    const { near } = ground, i = Math.round((y - near.y0) / near.step), j = Math.round((x - near.x0) / near.step)
    return near.ground[Math.max(0, Math.min(near.n - 1, i)) * near.n + Math.max(0, Math.min(near.n - 1, j))]
  }
  // Follows the rover. When finer tiles arrive the ground changes a little, the rover is then lifted with it.
  function survey(x, y) {
    const { near, far } = ground, moved = (p, k) => !p || Math.max(Math.abs(x - p.x), Math.abs(y - p.y)) > k * p.step * p.n, news = ground.version !== landscape.version, before = near && at(x, y)
    if (moved(far, 0.1) || (news && !far.whole && performance.now() - far.time > 500)) {
      ground.far = Object.assign(landscape.patch(x, y, 2, 1000), { x, y, time: performance.now() })
      if (scan) scan.plane = plane(x, y)
    }
    if (!moved(near, 0.25) && !(news && !near.whole)) return
    ground.near = Object.assign(landscape.patch(x, y, 0, 240), { x, y })
    ground.version = landscape.version
    const lift = at(x, y) - before
    if (near && Math.abs(lift) > 0.002) { car.state.p[2] += lift / ground.size; state.p[2] += lift }
  }
  const hazard = (x, y) => {
    const { n, step, half, code } = ground, kind = below(x, y) & 7, soft = below(x, y) > 7
    if (Math.max(Math.abs(x), Math.abs(y)) > half) return { kind, soft }
    const c = i => Math.min(n - 1, Math.max(0, Math.round((i + half) / step)))
    return { level: code[c(y) * n + c(x)] % 4, kind, soft }
  }

  // What the upside-down LiDAR has hit so far, one point per 5 cm cell. Directions are random because a Livox Mid-360 never repeats its pattern either.
  const LIDAR = { x: 0.09, z: 0.2, low: -52, high: 7, range: 40, rate: 200000, noise: 0.02 }
  const NIGHT = new THREE.Color(0x15191c)
  const VIEWS = { inset: 'points', points: 'terrain', terrain: 'inset' }
  const above = new THREE.PerspectiveCamera(50, 1, 0.05, 300)
  above.up.set(0, 0, 1)
  const colour = new THREE.Color(), ray = new THREE.Vector3(), eye = new THREE.Vector3()
  let scan = null, show = 'inset'

  // Colours show the height above the plane through the surroundings, otherwise a sloping terrain hides its own hills
  function plane(x, y) {
    const spots = []
    for (let i = -20; i <= 20; i++) for (let j = -20; j <= 20; j++) spots.push([0.4 * ground.size * i, 0.4 * ground.size * j])
    const z = spots.map(q => read(ground.far, x + q[0], y + q[1]) || 0), mean = z.reduce((a, b) => a + b) / z.length, xx = spots.reduce((a, q) => a + q[0] * q[0], 0)
    const [east, north] = [0, 1].map(k => spots.reduce((a, q, i) => a + q[k] * z[i], 0) / xx), base = mean - east * x - north * y
    const above = spots.map((q, i) => z[i] - mean - east * q[0] - north * q[1]).sort((a, b) => a - b)
    return { east, north, base, lo: above[Math.floor(0.03 * above.length)], hi: above[Math.floor(0.97 * above.length)] }
  }

  // The oldest points make room for new ones
  function newScan() {
    if (scan) scene.remove(scan.points)
    const most = 1.2e6, g = new THREE.BufferGeometry()
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(3 * most), 3))
    g.setAttribute('color', new THREE.BufferAttribute(new Uint8Array(3 * most), 3, true))
    scan = { most, plane: plane(...state.p), count: 0, seen: new Set(), cells: new Float64Array(most), points: new THREE.Points(g, new THREE.PointsMaterial({ size: 0.045, vertexColors: true, fog: false })) }
    scan.points.frustumCulled = false
    scene.add(scan.points)
  }

  // Distance along the current ray to the ground, 0 if there is nothing in range
  function hit() {
    const over = r => eye.z + r * ray.z - at(eye.x + r * ray.x, eye.y + r * ray.y)
    let last = 0.2
    for (let r = last; r < LIDAR.range; last = r, r += Math.max(ground.near.step, 0.012 * r)) {
      const gap = over(r)
      if (gap > 0) continue
      if (gap !== gap) return 0
      for (let i = 0; i < 5; i++) { const m = (last + r) / 2; if (over(m) > 0) last = m; else r = m }
      return r
    }
    return 0
  }
  function measure(dt) {
    const { position, color } = scan.points.geometry.attributes, first = scan.count, { east, north, base, lo, hi } = scan.plane
    rover.group.updateMatrixWorld()
    eye.set(LIDAR.x, 0, LIDAR.z).applyMatrix4(rover.group.matrixWorld)
    for (let k = 0; k < LIDAR.rate * dt; k++) {
      const a = Math.random() * 2 * Math.PI, e = (LIDAR.low + Math.random() * (LIDAR.high - LIDAR.low)) * Math.PI / 180
      ray.set(Math.cos(a) * Math.cos(e), Math.sin(a) * Math.cos(e), Math.sin(e)).transformDirection(rover.group.matrixWorld)
      let r = hit()
      if (!r) continue
      r += 2 * LIDAR.noise * (Math.random() + Math.random() + Math.random() - 1.5)
      const x = eye.x + r * ray.x, y = eye.y + r * ray.y, z = eye.z + r * ray.z
      const c = (Math.floor(20 * y) + 2 ** 25) * 2 ** 26 + Math.floor(20 * x) + 2 ** 25, i = scan.count % scan.most      // cells of 5 cm
      if (scan.seen.has(c)) continue
      if (scan.count >= scan.most) scan.seen.delete(scan.cells[i])
      scan.seen.add(c)
      scan.cells[i] = c
      position.setXYZ(i, x, y, z)
      const high = (z - base - east * x - north * y - lo) / (hi - lo || 1)
      colour.setHSL(0.68 * (1 - Math.max(0, Math.min(1, high))), 0.9, 0.55).convertSRGBToLinear()
      color.setXYZ(i, colour.r, colour.g, colour.b)
      scan.count++
    }
    for (const b of [position, color]) {
      const from = first % scan.most, added = scan.count - first
      b.updateRange = from + added > scan.most ? { offset: 0, count: -1 } : { offset: 3 * from, count: 3 * added }
      b.needsUpdate = scan.count > first
    }
    scan.points.geometry.setDrawRange(0, Math.min(scan.count, scan.most))
  }
  function present(mode) {
    surroundings.arrange(mode === 'points')
    scan.points.visible = mode !== 'terrain'
    if (mode === 'points') scene.background = NIGHT
  }
  // Main view, and in the corner the map as the LiDAR builds it
  function picture() {
    present(show === 'points' ? 'points' : 'terrain')
    render()
    if (show !== 'inset') return
    const { clientWidth: W, clientHeight: H } = renderer.domElement, w = Math.round(Math.min(360, 0.4 * W)), h = Math.round(0.72 * w), k = ground.size, [x, y, z] = state.p, c = Math.cos(chase.heading), d = Math.sin(chase.heading)
    above.position.set(x - 2.8 * k * c, y - 2.8 * k * d, z + 3.6 * k)
    above.lookAt(x + k * c, y + k * d, z)
    above.aspect = w / h
    above.updateProjectionMatrix()
    present('points')
    renderer.setScissorTest(true)
    renderer.setViewport(W - w - 12, 12, w, h)
    renderer.setScissor(W - w - 12, 12, w, h)
    renderer.render(scene, above)
    renderer.setScissorTest(false)
    renderer.setViewport(0, 0, W, H)
  }

  // Lengths are divided by the size of the rover, times by its root: a rover twice as long then moves like one twice as long
  function advance(dt, throttle, turn, fast) {
    const k = ground.size, s = state, before = s.p
    survey(before[0], before[1])
    car.run(dt / Math.sqrt(k), throttle * (fast ? FAST : SPEED), (throttle < 0 ? -turn : turn) * (throttle ? CURVE : TURN))
    s.p = car.state.p.map(v => v * k)
    const [x, y, z] = s.p, step = Math.hypot(x - before[0], y - before[1])
    s.distance += step
    s.speed += (step / dt - s.speed) * Math.min(1, 6 * dt)
    s.lean = car.lean
    s.under = hazard(x, y)
    s.tipped = s.lean > 70 ? s.tipped + dt : 0
    if (current.task && !s.arrived && Math.hypot(x - current.task.goal.x, y - current.task.goal.y) < 0.4 * k) s.arrived = s.distance
    const n = points.length / 3
    if (Math.hypot(x - points[3 * n - 3], y - points[3 * n - 2]) > 0.08) points.push(x, y, at(x, y) + 0.015)
  }

  function place(dt) {
    const m = car.state.m, k = ground.size, [x, y, z] = state.p
    rover.pose(car.state, k)
    const spot = [x, y].map(v => Math.round(v / k) * k)
    if (spot.join() !== state.lit) { state.lit = spot.join(); sunlight(...spot, z, 6 * k) }
    if (points.length / 3 !== trail.length) {
      trail.length = points.length / 3
      trail.geometry.dispose()
      trail.geometry = new THREE.BufferGeometry()
      trail.geometry.setAttribute('position', new THREE.Float32BufferAttribute(points, 3))
    }
    const yaw = Math.atan2(m[1], m[0]), turn = Math.atan2(Math.sin(yaw - chase.heading), Math.cos(yaw - chase.heading))
    if (state.lean < 70) chase.heading += turn * Math.min(1, 3.5 * dt)
    camera.up.set(0, 0, 1)
    if (look === 'chase') {
      if (state.speed > 0.1 && performance.now() - chase.moved > 1500) chase.around *= 1 - Math.min(1, 1.5 * dt)
      const a = chase.heading + Math.PI + chase.around, flat = chase.far * k * Math.cos(chase.up)
      const eye = new THREE.Vector3(x + flat * Math.cos(a), y + flat * Math.sin(a), z + 0.1 * k + chase.far * k * Math.sin(chase.up))
      eye.z = Math.max(eye.z, at(eye.x, eye.y) + 0.12 * k)
      camera.position.lerp(eye, state.fresh ? 1 : Math.min(1, 9 * dt))
      camera.lookAt(x, y, z + 0.22 * k)
    } else if (look === 'front') {
      const go = v => new THREE.Vector3(...[0, 1, 2].map(i => v[0] * m[i] + v[1] * m[3 + i] + v[2] * m[6 + i])).multiplyScalar(k)      // front camera, 15 degrees down
      camera.position.set(x, y, z).add(go([0.165, 0, 0.044]))
      camera.up.copy(go([0, 0, 1]))
      camera.lookAt(camera.position.clone().add(go([0.966, 0, -0.259])))
    } else {
      const shift = new THREE.Vector3(x, y, z).sub(orbit.target)
      orbit.target.add(shift)
      camera.position.add(shift)
      orbit.update()
    }
    state.fresh = false
  }

  function report() {
    const s = state, level = ['safe', 'risky', 'impassable'][s.under.level], spot = position()
    const rows = [[t('speed'), num(s.speed < 0.02 ? 0 : s.speed, 2) + ' m/s'], [t('driven'), num(s.distance) + ' m'], [t('tilt'), num(s.lean, 0) + '°'],
      [t('underground'), (s.under.soft ? t('softsand') : t('ground')[s.under.kind]) + (level ? ', ' + t(level) : ''), level], ...spot, [t('mapped'), num(scan.count / 400, 0) + ' m²']]
    $('driveFacts').replaceChildren(...rows.map(([a, b, mark]) => {
      const r = document.createElement('tr'), [th, td] = [document.createElement('th'), document.createElement('td')]
      th.textContent = a
      td.textContent = b
      if (mark) td.className = 'mark ' + mark
      r.append(th, td)
      return r
    }))
    $('driveNote').textContent = s.tipped > 0.8 ? t('tipped') : s.arrived ? t('arrived')(num(s.arrived)) : ''
    $('driveUpright').classList.toggle('primary', s.tipped > 0.8)
  }

  // Where the rover is on Mars, or how far from the centre of a generated terrain
  function position() {
    const { place, scale } = current.settings, [x, y, z] = state.p
    if (!place) return [[t('position'), `${num(x)} m, ${num(y)} m`]]
    const [, lon0, lat0] = place.split(',').map(Number), RAD = Math.PI / 180, away = Math.hypot(x, y) * scale / 3389500 || 1e-12, b = Math.atan2(x, y), s = Math.sin(lat0 * RAD), c = Math.cos(lat0 * RAD)
    const lat = Math.asin(s * Math.cos(away) + c * Math.sin(away) * Math.cos(b)), lon = lon0 + Math.atan2(Math.sin(b) * Math.sin(away) * c, Math.cos(away) - s * Math.sin(lat)) / RAD
    return [[t('position'), `${num(Math.abs(lat / RAD), 5)}° ${lat < 0 ? 'S' : 'N'}, ${num(Math.abs(lon), 5)}° ${lon < 0 ? 'W' : t('east')}`], [t('height'), num(current.info.start_m + current.info.low_m + z * scale, 0) + ' m']]
  }

  function input() {
    const on = (...k) => k.some(x => keys.has(x) || touch[x]), pad = [...(navigator.getGamepads?.() || [])].find(Boolean), dead = v => Math.abs(v) < 0.12 ? 0 : v
    let throttle = on('w', 'arrowup') - on('s', 'arrowdown'), turn = on('a', 'arrowleft') - on('d', 'arrowright')
    if (pad) { throttle ||= -dead(pad.axes[1]); turn ||= -dead(pad.axes[0]) }
    return [throttle, turn, on('shift') || pad?.buttons[7]?.pressed]
  }
  function tick(now) {
    const dt = Math.max(0.001, Math.min(0.05, (now - last) / 1000 || 0))
    last = now
    advance(dt, ...input())
    place(dt)
    report()
    measure(dt)
    landscape.focus({ x: state.p[0], y: state.p[1] })
    picture()
    frame = requestAnimationFrame(tick)
  }

  function reset() {
    const a = current.task?.start || current.spawn, k = ground.size
    ground.near = ground.far = null
    survey(a.x, a.y)
    car.put(a.x / k, a.y / k, a.yaw)
    car.run(0.6, 0, 0)
    state = { p: car.state.p.map(v => v * k), distance: 0, speed: 0, lean: 0, under: hazard(a.x, a.y), tipped: 0, arrived: 0, fresh: true }
    points = [a.x, a.y, at(a.x, a.y) + 0.015]
    Object.assign(chase, { heading: a.yaw, around: 0 })
    newScan()
  }
  // Back on the wheels at the same spot
  function upright() {
    const m = car.state.m, k = ground.size, flat = Math.hypot(m[0], m[1])
    car.put(state.p[0] / k, state.p[1] / k, flat > 0.3 ? Math.atan2(m[1], m[0]) : chase.heading)
    state.tipped = 0
  }

  async function start() {
    stop()
    const mine = ++wanted, id = current.id
    $('driveStart').disabled = true
    try {
      say(t(SITE && !loaded ? 'loading' : 'working'))
      const [buffer, body] = await Promise.all([engine.ground(id), roverModel.build(), landscape.open(current)]), data = new Float32Array(buffer), n = data[0], step = data[1]
      if (mine !== wanted || id !== current.id) return
      const size = current.settings.rover_length / 0.4, a = current.task?.start || current.spawn
      before = outside
      outside = true
      landscape.focus(a)
      surroundings.arrange()
      while (!landscape.patch(a.x, a.y, 0, 60).whole) {
        draw()
        await new Promise(done => setTimeout(done, 60))
        if (mine !== wanted) return
      }
      ground = { n, step, size, half: (n - 1) * step / 2, code: data.subarray(2 + n * n), near: null, far: null, version: -1 }
      car = createRover({ step: landscape.patch(a.x, a.y, 0, 2).step / size, height: (x, y) => at(x * size, y * size) / size, soft: (x, y) => below(x * size, y * size) > 7 })
      rover = body
      say('')
    } finally {
      $('driveStart').disabled = false
      if (mine === wanted && !ground) { outside = before; surroundings.arrange() }
    }
    reset()
    trail = new THREE.Line(new THREE.BufferGeometry(), new THREE.LineBasicMaterial({ color: new THREE.Color(0x1f5f8b).convertSRGBToLinear() }))
    trail.frustumCulled = false
    scene.add(rover.group, trail)
    document.activeElement?.blur()
    $('drive').hidden = false
    document.body.classList.add('driving')
    setLook('chase')
    last = performance.now()
    frame = requestAnimationFrame(tick)
  }
  function stop() {
    wanted++
    if (!ground) return
    cancelAnimationFrame(frame)
    scene.remove(rover.group, trail, scan.points)
    rover.dispose()
    ground = car = null
    landscape.focus(null)
    keys.clear()
    $('drive').hidden = true
    document.body.classList.remove('driving')
    camera.up.set(0, 0, 1)
    orbit.enabled = true
    outside = before
    surroundings.arrange()
    if (model) sunlight(0, 0, model.mid, 1.5 * model.half)
    framed = 0
    home()
  }
  function setLook(next) {
    look = next
    orbit.enabled = look === 'free'
    if (look === 'free') { orbit.target.set(...state.p); camera.up.set(0, 0, 1) }
    camera.fov = look === 'front' ? 70 : 42
    camera.updateProjectionMatrix()
    $('driveCamera').value = look
    if (state) state.fresh = true
  }
  function switchView(next) { show = next; $('driveLidar').value = next }

  const canvas = renderer.domElement
  canvas.addEventListener('pointermove', e => {
    if (!ground || look !== 'chase' || !e.buttons) return
    chase.around -= e.movementX * 0.006
    chase.up = Math.max(-0.05, Math.min(1.45, chase.up + e.movementY * 0.005))
    chase.moved = performance.now()
  })
  canvas.addEventListener('wheel', e => {
    if (!ground || look !== 'chase') return
    e.preventDefault()
    chase.far = Math.max(0.6, Math.min(12, chase.far * Math.exp(e.deltaY * 0.001)))
  }, { passive: false })

  const DRIVE_KEYS = ['w', 'a', 's', 'd', 'arrowup', 'arrowdown', 'arrowleft', 'arrowright', 'shift']
  addEventListener('keydown', e => {
    if (!ground || e.ctrlKey || e.metaKey || e.altKey) return
    const k = e.key.toLowerCase()
    if (DRIVE_KEYS.includes(k)) { keys.add(k); e.preventDefault(); document.activeElement?.blur() }
    if (e.repeat) return
    if (k === 'c') setLook(LOOKS[(LOOKS.indexOf(look) + 1) % LOOKS.length])
    if (k === 'l') switchView(VIEWS[show])
    if (k === 'r') upright()
    if (k === 'escape') stop()
  })
  addEventListener('keyup', e => keys.delete(e.key.toLowerCase()))
  addEventListener('blur', () => keys.clear())
  document.querySelectorAll('#pad button').forEach(b => {
    b.onpointerdown = () => { touch[b.dataset.key] = true }
    b.onpointerup = b.onpointerleave = b.onpointercancel = () => { touch[b.dataset.key] = false }
  })
  $('driveCamera').onchange = e => { setLook(e.target.value); e.target.blur() }
  $('driveLidar').onchange = e => { switchView(e.target.value); e.target.blur() }
  $('driveUpright').onclick = upright
  $('driveReset').onclick = reset
  $('driveStop').onclick = stop
  $('driveStart').onclick = () => start().catch(e => say(e.message, true))
  return { start, stop, advance, measure, get state() { return state }, get scan() { return scan }, get car() { return car }, get active() { return !!ground } }
})()