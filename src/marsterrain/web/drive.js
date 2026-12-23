// Test drive with the rover of physics.js
const drive = (() => {
  const SOFT_SAND = 4, SPEED = 0.6, FAST = 1.4, TURN = 1.7, CURVE = 1.2
  const LOOKS = ['chase', 'front', 'free']
  let ground = null, rover, car, trail, points, state, keys = new Set(), touch = {}, frame = 0, last = 0, look = 'chase', wanted = 0
  const chase = { around: 0, up: 0.27, far: 1.45, heading: 0, moved: 0 }

  const at = (x, y) => {
    const { n, step, half, z } = ground
    const u = Math.min(n - 1.001, Math.max(0, (x + half) / step)), v = Math.min(n - 1.001, Math.max(0, (y + half) / step))
    const j = Math.floor(u), i = Math.floor(v), a = u - j, b = v - i, k = i * n + j
    return (z[k] * (1 - a) + z[k + 1] * a) * (1 - b) + (z[k + n] * (1 - a) + z[k + n + 1] * a) * b
  }
  const land = (x, y) => car.height(x / ground.size, y / ground.size) * ground.size       // also beyond the edge
  const hazard = (x, y) => {
    const { n, step, half, code } = ground
    if (Math.max(Math.abs(x), Math.abs(y)) > half) return { level: -1 }
    const c = i => Math.min(n - 1, Math.max(0, Math.round((i + half) / step)))
    const v = code[c(y) * n + c(x)]
    return { level: v % 4, kind: Math.floor(v / 4) }
  }

  // What the upside-down LiDAR has hit so far, one point per 5 cm cell. Directions are random because a Livox Mid-360 never repeats its pattern either.
  const LIDAR = { x: 0.09, z: 0.2, low: -52, high: 7, range: 40, rate: 200000, noise: 0.02 }
  const NIGHT = new THREE.Color(0x15191c)
  const VIEWS = { inset: 'points', points: 'terrain', terrain: 'inset' }
  const above = new THREE.PerspectiveCamera(50, 1, 0.05, 300)
  above.up.set(0, 0, 1)
  const colour = new THREE.Color(), ray = new THREE.Vector3(), eye = new THREE.Vector3()
  let scan = null, show = 'inset'

  // Colours show the height above the plane through the terrain, otherwise a sloping terrain hides its own hills
  function relief() {
    const spots = [], half = ground.half * 0.98
    for (let i = -20; i <= 20; i++) for (let j = -20; j <= 20; j++) spots.push([i * half / 20, j * half / 20])
    const z = spots.map(q => at(...q)), xx = spots.reduce((a, q) => a + q[0] * q[0], 0)
    const [east, north] = [0, 1].map(k => spots.reduce((a, q, i) => a + q[k] * z[i], 0) / xx)
    const above = spots.map((q, i) => z[i] - east * q[0] - north * q[1]).sort((a, b) => a - b)
    return { east, north, lo: above[Math.floor(0.03 * above.length)], hi: above[Math.floor(0.97 * above.length)] }
  }

  function newScan() {
    if (scan) scene.remove(scan.points)
    const n = Math.min(1200, Math.ceil(2 * ground.half / 0.05)), g = new THREE.BufferGeometry()
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(3 * n * n), 3))
    g.setAttribute('color', new THREE.BufferAttribute(new Uint8Array(3 * n * n), 3, true))
    scan = { n, ...relief(), count: 0, seen: new Uint8Array(n * n), points: new THREE.Points(g, new THREE.PointsMaterial({ size: 0.045, vertexColors: true })) }
    scan.points.frustumCulled = false
    scene.add(scan.points)
  }

  // Distance along the current ray to the ground, 0 if there is nothing in range
  function hit() {
    const over = r => eye.z + r * ray.z - at(eye.x + r * ray.x, eye.y + r * ray.y)
    let last = 0.2
    for (let r = last; r < LIDAR.range; last = r, r += Math.max(ground.step, 0.012 * r)) {
      if (Math.max(Math.abs(eye.x + r * ray.x), Math.abs(eye.y + r * ray.y)) > ground.half) return 0
      if (over(r) > 0) continue
      for (let i = 0; i < 5; i++) { const m = (last + r) / 2; if (over(m) > 0) last = m; else r = m }
      return r
    }
    return 0
  }
  function measure(dt) {
    const { position, color } = scan.points.geometry.attributes, first = scan.count, cell = 2 * ground.half / scan.n
    rover.group.updateMatrixWorld()
    eye.set(LIDAR.x, 0, LIDAR.z).applyMatrix4(rover.group.matrixWorld)
    for (let k = 0; k < LIDAR.rate * dt; k++) {
      const a = Math.random() * 2 * Math.PI, e = (LIDAR.low + Math.random() * (LIDAR.high - LIDAR.low)) * Math.PI / 180
      ray.set(Math.cos(a) * Math.cos(e), Math.sin(a) * Math.cos(e), Math.sin(e)).transformDirection(rover.group.matrixWorld)
      let r = hit()
      if (!r) continue
      r += 2 * LIDAR.noise * (Math.random() + Math.random() + Math.random() - 1.5)
      const x = eye.x + r * ray.x, y = eye.y + r * ray.y, z = eye.z + r * ray.z
      const c = Math.floor((y + ground.half) / cell) * scan.n + Math.floor((x + ground.half) / cell)
      if (scan.seen[c] !== 0) continue
      scan.seen[c] = 1
      position.setXYZ(scan.count, x, y, z)
      const high = (z - scan.east * x - scan.north * y - scan.lo) / (scan.hi - scan.lo || 1)
      colour.setHSL(0.68 * (1 - Math.max(0, Math.min(1, high))), 0.9, 0.55).convertSRGBToLinear()
      color.setXYZ(scan.count++, colour.r, colour.g, colour.b)
    }
    for (const b of [position, color]) {
      b.updateRange = { offset: 3 * first, count: 3 * (scan.count - first) }
      b.needsUpdate = scan.count > first
    }
    scan.points.geometry.setDrawRange(0, scan.count)
  }
  function present(mode) {
    scan.points.visible = mode !== 'terrain'
    model.children.forEach(m => { m.visible = mode !== 'points' && !m.overview })
    scene.background = mode === 'points' ? NIGHT : HAZE
  }
  // Main view, and in the corner the map as the LiDAR builds it
  function render() {
    present(show === 'points' ? 'points' : 'terrain')
    draw()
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
    if (Math.hypot(x - points[3 * n - 3], y - points[3 * n - 2]) > 0.08) points.push(x, y, land(x, y) + 0.015)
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
      eye.z = Math.max(eye.z, land(eye.x, eye.y) + 0.12 * k)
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
    const s = state, level = ['safe', 'risky', 'impassable'][s.under.level] || 'outside'
    const rows = [[t('speed'), num(s.speed < 0.02 ? 0 : s.speed, 2) + ' m/s'], [t('driven'), num(s.distance) + ' m'], [t('tilt'), num(s.lean, 0) + '°'],
      [t('underground'), t(level) + (s.under.kind === SOFT_SAND ? ', ' + t('softsand') : ''), level], [t('mapped'), num(100 * scan.count / scan.n ** 2, 0) + ' %']]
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
    render()
    frame = requestAnimationFrame(tick)
  }

  function reset() {
    const a = current.task?.start || current.spawn, k = ground.size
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
      const [buffer, body] = await Promise.all([engine.ground(id), roverModel.build()]), data = new Float32Array(buffer), n = data[0], step = data[1]
      if (mine !== wanted || id !== current.id) return
      const size = values.rover_length / 0.4
      ground = { n, step, size, half: (n - 1) * step / 2, z: data.subarray(2, 2 + n * n), code: data.subarray(2 + n * n) }
      car = roverModel.terrain(ground.z, n, step, size, (x, y) => hazard(x * size, y * size).kind === SOFT_SAND)
      rover = body
    } finally { $('driveStart').disabled = false }
    reset()
    trail = new THREE.Line(new THREE.BufferGeometry(), new THREE.LineBasicMaterial({ color: new THREE.Color(0x1f5f8b).convertSRGBToLinear() }))
    trail.frustumCulled = false
    scene.add(rover.group, trail)
    surroundings.driving(true)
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
    model?.children.forEach(m => { m.visible = true })
    ground = null
    keys.clear()
    $('drive').hidden = true
    document.body.classList.remove('driving')
    camera.up.set(0, 0, 1)
    orbit.enabled = true
    surroundings.driving(false)
    if (model) sunlight(0, 0, model.mid, 1.5 * model.half)
    framed = 0
    home()
  }
  function setLook(next) {
    look = next
    orbit.enabled = look === 'free'
    if (look === 'free') { orbit.target.set(...state.p); camera.up.set(0, 0, 1) }
    camera.fov = look === 'front' ? 70 : 42
    camera.near = 0.03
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
