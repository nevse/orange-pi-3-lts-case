{
const box = document.getElementById('view'), msg = document.getElementById('viewmsg');
const slider = document.getElementById('explode');
const LIFT = {lid: 48, fan: 26, board: 0, base: -26, feet: -40};   // mm at full explosion

const start = () => {
  const bytes = s => Uint8Array.from(atob(s), c => c.charCodeAt(0)).buffer;
  const renderer = new THREE.WebGLRenderer({antialias: true, alpha: true});
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  const canvas = renderer.domElement;
  box.append(canvas);

  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(32, 1, 1, 2000);
  camera.up.set(0, 0, 1);
  scene.add(new THREE.HemisphereLight(0xffffff, 0x8a8078, .62));
  for (const [x, y, z, k] of [[-60, -200, 260, .48], [220, -100, 60, .3], [0, 150, -200, .25]]) {
    const l = new THREE.DirectionalLight(0xffffff, k); l.position.set(x, y, z); scene.add(l);
  }

  const groups = {};
  for (const p of CASE_MODEL.parts) {
    const raw = new Int16Array(bytes(p.v)), g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(Float32Array.from(raw, n => n * CASE_MODEL.step), 3));
    g.setIndex(new THREE.BufferAttribute(new Uint32Array(bytes(p.i)), 1));
    const mat = new THREE.MeshStandardMaterial({color: p.colour, flatShading: true, roughness: .75,
      polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1});
    const lines = new THREE.LineSegments(new THREE.EdgesGeometry(g, 35),
      new THREE.LineBasicMaterial({color: 0x14100d, transparent: true, opacity: .4}));
    (groups[p.group] ??= scene.add(new THREE.Group()).children.at(-1)).add(new THREE.Mesh(g, mat), lines);
  }

  const controls = new THREE.OrbitControls(camera, canvas);
  controls.enablePan = false; controls.minDistance = 90; controls.maxDistance = 520;
  canvas.style.touchAction = 'pan-y';                              // a phone can still scroll the page
  // Plain wheel scrolls the page; pinch and Ctrl/Cmd + wheel zoom the model.
  box.addEventListener('wheel', e => { if (!e.ctrlKey && !e.metaKey) e.stopPropagation(); }, true);

  let queued = false, apart = 1;
  const draw = () => { if (!queued) { queued = true; requestAnimationFrame(() => { queued = false; renderer.render(scene, camera); }); } };
  const spread = () => {
    for (const n in groups) groups[n].position.z = LIFT[n] * slider.value / 100;
    const k = 1 + .55 * slider.value / 100;                        // step back so the exploded stack fits
    camera.position.setLength(Math.min(520, camera.position.length() * k / apart)); apart = k;
    controls.update(); draw();
  };
  const zoom = k => {
    const d = Math.min(520, Math.max(90, camera.position.length() * k));
    camera.position.setLength(d); controls.update(); draw();
  };
  const reset = () => {
    camera.position.set(.55, -.68, .48).setLength(box.clientWidth < 560 ? 245 : 175);
    slider.value = 0; apart = 1;
    document.querySelectorAll('[data-part]').forEach(c => { c.checked = true; groups[c.dataset.part].visible = true; });
    controls.update(); spread();
  };

  controls.addEventListener('change', draw);
  slider.addEventListener('input', spread);
  document.querySelectorAll('[data-part]').forEach(c =>
    c.addEventListener('change', () => { groups[c.dataset.part].visible = c.checked; draw(); }));
  document.getElementById('zin').addEventListener('click', () => zoom(.8));
  document.getElementById('zout').addEventListener('click', () => zoom(1.25));
  document.getElementById('home').addEventListener('click', reset);
  box.addEventListener('keydown', e => {
    const step = {ArrowLeft: [-.15, 0], ArrowRight: [.15, 0], ArrowUp: [0, -.12], ArrowDown: [0, .12]}[e.key];
    if (!step) return;
    e.preventDefault();
    const r = camera.position.length(), a = Math.atan2(camera.position.y, camera.position.x) + step[0];
    const t = Math.min(3.1, Math.max(.05, Math.acos(camera.position.z / r) + step[1]));
    camera.position.set(r * Math.sin(t) * Math.cos(a), r * Math.sin(t) * Math.sin(a), r * Math.cos(t));
    controls.update(); draw();
  });

  const ro = new ResizeObserver(() => {
    const w = box.clientWidth, h = box.clientHeight;
    renderer.setSize(w, h); camera.aspect = w / h; camera.updateProjectionMatrix(); draw();
  });
  ro.observe(box);
  reset();
  msg.remove();
};

try { start(); } catch (e) { console.error(e); msg.textContent = '3D-просмотр не запустился: браузер не дал WebGL или страница открыта без скриптов.'; }
}
