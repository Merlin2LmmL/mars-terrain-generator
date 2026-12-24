// The rover as a rigid body on six sprung wheels (metres, kilograms, x forward, y left, z up). Masses, sizes and the pose at rest
// are those of the Gazebo model. The spring rate is that of the real dampers: two per wheel, 80 g/mm, lever ratio 0.29.
// Damping and motor torque are assumptions.
// Nothing is forbidden here: whether a rock stops, tilts or tips the rover follows from the forces.
const ROVER = {
  mass: 5.6, body: 3.35, wheelMass: 0.374, inertia: [0.026, 0.05, 0.09], centre: [0.0074, 0, 0.0473],
  radius: 0.056, track: 0.1194, axles: [0.137, 0, -0.137],
  spring: 132, free: -0.0647, damping: 15, droop: -0.0377, bump: 0.0104, torque: 0.4, width: 0.042,
}
const createRover = ground => {
  const STEP = 1 / 480, G = 9.81, TYRE = 700, TYRE_DAMPING = 5, SPIN = 0.005, STOP = 6000
  const { radius: R } = ROVER, [GRIP, GRIP_SOFT] = ground.grip
  const wheels = ROVER.axles.flatMap(x => [1, -1].map(side => ({ x, side, y: side * ROVER.track, q: -0.023, u: 0, spin: 0, angle: 0, touching: 0, soft: false })))
  // points around a tyre: cosine, sine, distance from its middle plane
  const tread = [-0.38, 0, 0.38].flatMap(k => Array.from({ length: 60 }, (_, i) => [Math.cos(i * Math.PI / 30), Math.sin(i * Math.PI / 30), k * ROVER.width]))
  // belly, deck, camera arm and LiDAR cage
  const shell = [0.15, 0.075, 0, -0.075, -0.15].flatMap(x => [[x, 0.041, -0.038], [x, -0.041, -0.038], [x, 0, -0.038]])
    .concat([0.15, -0.15].flatMap(x => [[x, 0.041, 0.083], [x, -0.041, 0.083]]), [0.08, -0.158].flatMap(x => [[x, 0.04, 0.145], [x, -0.04, 0.145]]),
      [[0.15, 0], [0.03, 0], [0.09, 0.06], [0.09, -0.06]].map(([x, y]) => [x, y, 0.256]))
  const s = { p: [0, 0, 0], m: [1, 0, 0, 0, 1, 0, 0, 0, 1], v: [0, 0, 0], w: [0, 0, 0], go: 0, turn: 0, still: 0, wheels }      // p: base_link, m: its axes as rows x, y, z
  const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
  const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
  const add = (a, b, k = 1) => { a[0] += k * b[0]; a[1] += k * b[1]; a[2] += k * b[2] }
  const out = ([x, y, z], m = s.m) => [x * m[0] + y * m[3] + z * m[6], x * m[1] + y * m[4] + z * m[7], x * m[2] + y * m[5] + z * m[8]]
  const world = b => { const a = out(b); add(a, s.p); return a }

  // Where the tyre reaches into the ground. The force points to the axle, on ground that rises sideways also sideways.
  function contacts(c, X, Y, Z) {
    const found = []
    for (let i = 0; i < tread.length; i++) {
      const a = R * tread[i][0], b = R * tread[i][1], k = tread[i][2]
      const x = c[0] + a * X[0] + b * Z[0] + k * Y[0], y = c[1] + a * X[1] + b * Z[1] + k * Y[1], z = c[2] + a * X[2] + b * Z[2] + k * Y[2]
      const over = ground.height(x, y) - z
      if (over <= 0) continue
      const n = slope(x, y), side = dot(n, Y), up = -Math.sqrt(Math.max(0, 1 - side * side)) / R
      found.push({ at: [x, y, z], n: [0, 1, 2].map(i => up * (a * X[i] + b * Z[i]) + side * Y[i]), depth: Math.min(over * n[2], 0.4 * R) })
    }
    return found
  }
  function slope(x, y) {
    const e = ground.step, n = [ground.height(x - e, y) - ground.height(x + e, y), ground.height(x, y - e) - ground.height(x, y + e), 2 * e], k = Math.hypot(...n)
    return n.map(v => v / k)
  }
  // Coulomb friction, softened at very low sliding speed so that the time step stays stable
  function friction(v, n, load, mu, cap) {
    const f = [v[0], v[1], v[2]]
    add(f, n, -dot(v, n))
    const k = -Math.min(mu * load / Math.max(Math.hypot(...f), 0.03), cap)
    return f.map(a => a * k)
  }

  function advance(drive, turn) {
    const X = s.m.slice(0, 3), Y = s.m.slice(3, 6), Z = s.m.slice(6, 9), force = [0, 0, 0], moment = [0, 0, 0], centre = world(ROVER.centre)
    const push = (f, at) => { add(force, f); add(moment, cross([at[0] - centre[0], at[1] - centre[1], at[2] - centre[2]], f)) }
    const speed = at => { const v = cross(s.w, [at[0] - centre[0], at[1] - centre[1], at[2] - centre[2]]); add(v, s.v); return v }
    s.go += Math.max(-1.6 * STEP, Math.min(1.6 * STEP, drive - s.go))
    s.turn += Math.max(-10 * STEP, Math.min(10 * STEP, turn - s.turn))
    const steer = s.turn || Math.abs(s.go) > 0.02 ? 1.3 * s.turn + 1.5 * (s.turn - dot(s.w, Z)) : 0     // six wheels scrub sideways, so the gyro helps like on the real one
    // less power when the nose rises, otherwise it flips over backwards at every wall
    const nose = (Math.asin(Math.max(-1, Math.min(1, X[2]))) - 0.3 * dot(s.w, Y)) * Math.sign(s.go) * 180 / Math.PI, power = ROVER.torque * Math.max(0, Math.min(1, (50 - nose) / 12))
    for (const w of wheels) {
      const c = world([w.x, w.y, w.q]), carried = speed(c), slide = w.u - dot(carried, Z)
      const strut = ROVER.spring * (w.q - ROVER.free) + ROVER.damping * slide
        + (w.q > ROVER.bump ? STOP * (w.q - ROVER.bump) + 40 * slide : w.q < ROVER.droop ? STOP * (w.q - ROVER.droop) + 40 * slide : 0)
      const v = carried.slice(), sum = [0, 0, 0]
      add(v, Z, slide)
      const target = (s.go - w.side * ROVER.track * steer) / R, motor = Math.max(-power, Math.min(power, 0.6 * (target - w.spin)))
      let brake = 0
      w.touching = 0
      w.soft = ground.soft(c[0], c[1])
      for (const { at, n, depth } of contacts(c, X, Y, Z)) {
        const arm = [at[0] - c[0], at[1] - c[1], at[2] - c[2]], load = TYRE * depth * Math.min(3, 1 - TYRE_DAMPING * dot(v, n))
        if (load <= 0) continue
        const rub = cross(Y, arm).map((a, i) => a * w.spin + v[i]), f = friction(rub, n, load, w.soft ? GRIP_SOFT : GRIP, 30)
        add(f, n, load)
        add(sum, f)
        const twist = cross(arm, f), about = dot(twist, Y)
        brake += about
        add(moment, twist)
        add(moment, Y, -about)
        w.touching += load
      }
      if (w.soft && w.touching) brake -= 0.02 * w.touching * Math.tanh(w.spin)
      w.spin += STEP * (motor + brake) / SPIN
      w.angle += STEP * w.spin
      add(moment, Y, -motor)
      const along = dot(sum, Z)
      w.u += STEP * ((along - strut) / ROVER.wheelMass - G * Z[2])
      add(sum, Z, strut - along)
      push(sum, c)
      w.q += STEP * (w.u - dot(speed(c), Z))
    }
    for (const b of shell) {
      const at = world(b), depth = ground.height(at[0], at[1]) - at[2]
      if (depth <= 0) continue
      const n = slope(at[0], at[1]), v = speed(at), load = Math.max(0, 5000 * depth * n[2] - 50 * dot(v, n)), f = friction(v, n, load, 0.5, 120)
      add(f, n, load)
      push(f, at)
    }
    // the wheels move up and down on their own, in the other directions the body carries them
    const up = dot(force, Z)
    const pull = force.map((f, i) => (f - up * Z[i]) / ROVER.mass + up * Z[i] / ROVER.body)
    add(s.v, pull, STEP)
    s.v[2] -= STEP * G
    const spin = [dot(moment, X), dot(moment, Y), dot(moment, Z)].map((m, i) => m / ROVER.inertia[i])
    add(s.w, out(spin), STEP)
    s.w = s.w.map(a => a * (1 - 0.4 * STEP))
    move(centre)
  }

  function move(centre) {
    add(centre, s.v, STEP)
    const a = Math.hypot(...s.w) * STEP
    if (a > 1e-12) {
      const k = s.w.map(v => v * STEP / a), c = Math.cos(a), d = Math.sin(a)
      for (const i of [0, 3, 6]) { const r = s.m.slice(i, i + 3), x = cross(k, r), e = dot(k, r) * (1 - c); for (let j = 0; j < 3; j++) s.m[i + j] = r[j] * c + x[j] * d + k[j] * e }
      const X = s.m.slice(0, 3), l = Math.hypot(...X), x = X.map(v => v / l), y = s.m.slice(3, 6)
      add(y, x, -dot(x, y))
      const n = Math.hypot(...y), Y = y.map(v => v / n)
      s.m = [...x, ...Y, ...cross(x, Y)]
    }
    const offset = out(ROVER.centre)
    s.p = centre.map((v, i) => v - offset[i])
  }

  return {
    state: s,
    height: ground.height,
    // Puts the rover down at x, y, on its wheels
    put(x, y, yaw) {
      const c = Math.cos(yaw), d = Math.sin(yaw)
      let top = -Infinity
      for (let a = -0.2; a <= 0.2; a += 0.04) for (let b = -0.16; b <= 0.16; b += 0.04) top = Math.max(top, ground.height(x + a * c - b * d, y + a * d + b * c))
      Object.assign(s, { p: [x, y, top + 0.1], m: [c, d, 0, -d, c, 0, 0, 0, 1], v: [0, 0, 0], w: [0, 0, 0], go: 0, turn: 0, still: 0 })
      for (const w of wheels) Object.assign(w, { q: -0.03, u: 0, spin: 0 })
    },
    // drive: metres per second, turn: radians per second to the left
    run(seconds, drive, turn) {
      for (let t = 0; t < seconds - 1e-9; t += STEP) {
        const calm = !drive && !turn && Math.hypot(...s.v) < 0.05 && Math.hypot(...s.w) < 0.08
        s.still = calm ? s.still + STEP : 0
        if (s.still > 0.4) { s.v = [0, 0, 0]; s.w = [0, 0, 0]; s.go = s.turn = 0; for (const w of wheels) w.spin = w.u = 0; break }      // brakes hold
        advance(drive, turn)
      }
    },
    get lean() { return Math.acos(Math.max(-1, Math.min(1, s.m[8]))) * 180 / Math.PI },
  }
}
