// A four-stroke piston engine in the freeform 3D contract (ui/scene3d.html freeMain): THREE, add, get, S, scene, onFrame.
// The model writes code like this; tests run it in the card page. Cutaway: the block is clipped at z = 0, its cut faces red.
const cut = [new THREE.Plane(new THREE.Vector3(0, 0, -1), 0)];
const casing = new THREE.MeshStandardMaterial({ color: 0x8a8d93, metalness: 0.3, roughness: 0.6, clippingPlanes: cut });
const casingCut = new THREE.MeshBasicMaterial({ color: 0xa8503f, clippingPlanes: cut, side: THREE.BackSide });
const mat = (color, metal = 0.5, rough = 0.4) => new THREE.MeshStandardMaterial({ color, metalness: metal, roughness: rough });
const steel = mat(0xc9ccd2, 0.6, 0.3), dark = mat(0x2a2c31, 0.4, 0.5), rodBlue = mat(0x3a5fa8, 0.3, 0.45);
const intakeBlue = mat(0x4f8fdd, 0.2, 0.5), exhaustOrange = mat(0xf0a060, 0.2, 0.5), copper = mat(0xb5652d, 0.6, 0.35);
const springGreen = mat(0x3fbf5f, 0.3, 0.4), white = mat(0xeeeeee, 0.1, 0.3);
const lathe = (pts, seg = 64) => new THREE.LatheGeometry(pts.map(([x, y]) => new THREE.Vector2(x, y)), seg);
const cased = (group, geom) => group.add(new THREE.Mesh(geom, casing), new THREE.Mesh(geom, casingCut));

const R = 0.45, L = 1.5, BORE = 0.6, UP = 0.35, DN = 0.4, DECK = R + L + UP + 0.12;
const wallIn = BORE + 0.02, wallOut = 0.82;

// Block: finned cylinder, rounded crankcase and head, one cut-away casting
const block = new THREE.Group();
cased(block, lathe([[wallIn, 0.95], [wallOut, 0.95], [wallOut, DECK], [wallIn, DECK], [wallIn, 0.95]]));
for (let i = 0; i < 8; i++) { const y = 1.15 + i * 0.13; cased(block, lathe([[wallOut - 0.01, y], [1.15, y], [1.15, y + 0.06], [wallOut - 0.01, y + 0.06], [wallOut - 0.01, y]])); }
const bowl = [], inner = [];
for (let a = 0; a <= 1.0001; a += 0.05) { const t = -Math.PI / 2 + a * Math.PI * 0.62; bowl.push([1.15 * Math.cos(t), -0.15 + 1.15 * Math.sin(t)]); }
for (let a = 1; a >= -0.0001; a -= 0.05) { const t = -Math.PI / 2 + a * Math.PI * 0.6; inner.push([1.0 * Math.cos(t), -0.15 + 1.0 * Math.sin(t)]); }
cased(block, lathe([[0, -1.3], ...bowl, [wallOut, 0.95], [wallIn, 0.95], [wallIn, 0.75], ...inner, [0, -1.15]]));
const head = new THREE.Shape([[-0.95, 0], [0.95, 0], [0.95, 0.95], [-0.95, 0.95]].map(([x, y]) => new THREE.Vector2(x, y)));
head.holes.push(new THREE.Path([[-0.8, 0.45], [0.8, 0.45], [0.8, 0.85], [-0.8, 0.85]].map(([x, y]) => new THREE.Vector2(x, y))));
const headGeom = new THREE.ExtrudeGeometry(head, { depth: 1.6, bevelEnabled: false }); headGeom.translate(0, DECK, -0.8);
cased(block, headGeom);
add('block', block, 'Cylinder block');

const port = (side, material) => new THREE.Mesh(new THREE.TubeGeometry(new THREE.CubicBezierCurve3(
  new THREE.Vector3(side * 0.28, DECK + 0.02, 0), new THREE.Vector3(side * 0.32, DECK + 0.3, 0),
  new THREE.Vector3(side * 0.6, DECK + 0.32, 0), new THREE.Vector3(side * 1.0, DECK + 0.32, 0)), 40, 0.13, 24), material);
const intake = new THREE.Group();
intake.add(port(-1, intakeBlue));
const hose = new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.1, 0.6, 24), dark); hose.rotation.z = Math.PI / 2; hose.position.set(-1.3, DECK + 0.32, 0);
const filter = new THREE.Mesh(new THREE.CylinderGeometry(0.38, 0.38, 0.3, 40), mat(0x3a62c8, 0.2, 0.5)); filter.rotation.z = Math.PI / 2; filter.position.set(-1.85, DECK + 0.32, 0);
intake.add(hose, filter);
add('intake', intake, 'Air intake');

const exhaust = new THREE.Group();
exhaust.add(port(1, exhaustOrange));
exhaust.add(new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3([
  new THREE.Vector3(0.95, DECK + 0.32, 0), new THREE.Vector3(1.5, DECK + 0.34, 0), new THREE.Vector3(1.85, DECK + 0.1, 0),
  new THREE.Vector3(1.95, DECK - 0.6, 0), new THREE.Vector3(1.95, -0.6, 0)]), 80, 0.09, 20), copper));
const muffler = new THREE.Mesh(new THREE.CapsuleGeometry(0.26, 0.9, 8, 32), dark); muffler.position.set(1.95, -1.2, 0); exhaust.add(muffler);
add('exhaust', exhaust, 'Exhaust');

const plug = new THREE.Mesh(lathe([[0, 0], [0.05, 0], [0.05, 0.25], [0.09, 0.3], [0.09, 0.7], [0.06, 0.75], [0.06, 1.15], [0, 1.2]], 32), white);
plug.position.set(0, DECK - 0.02, 0);
add('plug', plug, 'Spark plug');
const spark = new THREE.PointLight(0xffaa44, 0, 2.5); spark.position.set(0, DECK - 0.15, 0); scene.add(spark);
const flash = new THREE.Mesh(new THREE.CylinderGeometry(BORE - 0.01, BORE - 0.01, 1, 48),
  new THREE.MeshBasicMaterial({ color: 0xff8a30, transparent: true, opacity: 0, clippingPlanes: cut, depthWrite: false }));
add('flash', flash);

function valve(x, material) {
  const g = new THREE.Group();
  g.add(new THREE.Mesh(lathe([[0, 0], [0.2, 0], [0.2, 0.03], [0.05, 0.12], [0.035, 0.2], [0.035, 0.85], [0, 0.85]], 40), material));
  const pts = []; for (let i = 0; i <= 200; i++) { const t = i / 200; pts.push(new THREE.Vector3(0.1 * Math.cos(t * Math.PI * 14), 0.45 + t * 0.32, 0.1 * Math.sin(t * Math.PI * 14))); }
  g.add(new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 200, 0.014, 8), springGreen));
  const cap = new THREE.Mesh(new THREE.CylinderGeometry(0.13, 0.13, 0.04, 24), steel); cap.position.y = 0.8; g.add(cap);
  g.position.set(x, DECK + 0.01, 0);
  return g;
}
const vIn = add('intakeValve', valve(-0.32, intakeBlue), 'Intake valve');
const vEx = add('exhaustValve', valve(0.32, exhaustOrange), 'Exhaust valve');
function cam(x) {
  const s = new THREE.Shape();
  for (let i = 0; i <= 64; i++) {
    const a = i / 64 * Math.PI * 2, r = 0.13 + 0.08 * Math.pow(Math.max(0, Math.cos(a)), 3);
    i ? s.lineTo(r * Math.sin(a), r * Math.cos(a)) : s.moveTo(r * Math.sin(a), r * Math.cos(a));
  }
  const g = new THREE.ExtrudeGeometry(s, { depth: 0.18, bevelEnabled: true, bevelSize: 0.01, bevelThickness: 0.01 }); g.translate(0, 0, -0.09);
  const grp = new THREE.Group(), shaft = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.04, 1.4, 16), steel); shaft.rotation.x = Math.PI / 2;
  grp.add(new THREE.Mesh(g, steel), shaft); grp.position.set(x, DECK + 1.02, 0);
  return grp;
}
const camIn = add('camIn', cam(-0.32), 'Camshaft'), camEx = add('camEx', cam(0.32));

const piston = new THREE.Group();
piston.add(new THREE.Mesh(lathe([[0, UP], [BORE - 0.02, UP], [BORE - 0.02, -DN], [BORE - 0.06, -DN], [BORE - 0.06, UP - 0.15], [0, UP - 0.15]]), steel));
for (let i = 0; i < 3; i++) { const ring = new THREE.Mesh(new THREE.TorusGeometry(BORE - 0.015, 0.012, 8, 64), dark); ring.rotation.x = Math.PI / 2; ring.position.y = UP - 0.08 - i * 0.07; piston.add(ring); }
const pin = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.08, BORE * 2 - 0.1, 24), white); pin.rotation.x = Math.PI / 2; piston.add(pin);
add('piston', piston, 'Piston');

const rod = new THREE.Group();
const beam = new THREE.Mesh(new THREE.BoxGeometry(0.14, L, 0.1), rodBlue); beam.position.y = L / 2; rod.add(beam);
rod.add(new THREE.Mesh(new THREE.TorusGeometry(0.16, 0.06, 16, 40), rodBlue));
const small = new THREE.Mesh(new THREE.TorusGeometry(0.11, 0.045, 16, 40), rodBlue); small.position.y = L; rod.add(small);
add('rod', rod, 'Connecting rod');

const crank = new THREE.Group();
for (const z of [-0.2, 0.2]) {
  const cw = new THREE.Mesh(new THREE.CylinderGeometry(0.72, 0.72, 0.14, 48, 1, false, Math.PI / 2, Math.PI), dark); cw.rotation.x = Math.PI / 2; cw.position.z = z; crank.add(cw);
  const arm = new THREE.Mesh(new THREE.BoxGeometry(0.4, R + 0.05, 0.14), dark); arm.position.set(0, R / 2, z); crank.add(arm);
  const boss = new THREE.Mesh(new THREE.CylinderGeometry(0.2, 0.2, 0.14, 32), dark); boss.rotation.x = Math.PI / 2; boss.position.set(0, R, z); crank.add(boss);
}
const crankPin = new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.1, 0.5, 24), steel); crankPin.rotation.x = Math.PI / 2; crankPin.position.y = R; crank.add(crankPin);
const main = new THREE.Mesh(new THREE.CylinderGeometry(0.15, 0.15, 1.6, 6), steel); main.rotation.x = Math.PI / 2; crank.add(main);
add('crank', crank, 'Crankshaft');

const lift = (ph, start) => { const u = (ph - start) / Math.PI; return u > 0 && u < 1 ? Math.sin(u * Math.PI) : 0; };
onFrame(t => {
  const theta = t * 2.2, ph = theta % (4 * Math.PI), s = Math.sin(theta), c = Math.cos(theta);
  const pinY = R * c + Math.sqrt(L * L - (R * s) ** 2), cx = R * s, cy = R * c;
  crank.rotation.z = -theta;
  rod.position.set(cx, cy, 0); rod.rotation.z = Math.atan2(cx, pinY - cy);
  piston.position.y = pinY;
  vIn.position.y = DECK + 0.01 - lift(ph, 2 * Math.PI) * 0.16; vEx.position.y = DECK + 0.01 - lift(ph, Math.PI) * 0.16;
  camIn.rotation.z = -(ph / 2 - Math.PI * 1.25); camEx.rotation.z = -(ph / 2 - Math.PI * 0.75);
  const burn = ph < 1.2 ? 1 - ph / 1.2 : 0, top = pinY + UP;
  spark.intensity = burn * 8; flash.scale.y = Math.max(0.01, DECK - top); flash.position.y = (DECK + top) / 2; flash.material.opacity = burn * 0.55;
});
