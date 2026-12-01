"""3D hero component.

`render_hero_3d()` embeds a Three.js scene (rotating wireframe orb, orbiting rings and
gold coins, floating particles, mouse parallax). If the Three.js CDN cannot be reached
(offline / blocked), a pure-CSS 3D rotating cube is shown instead.
"""
import streamlit as st

_HTML = """
<!doctype html>
<html><head><meta charset="utf-8">
<style>
  html,body{margin:0;height:100%;background:transparent;font-family:Inter,system-ui,-apple-system,Segoe UI,sans-serif;overflow:hidden}
  .wrap{display:flex;align-items:center;height:100%;padding:0 8px}
  .text{flex:1.1;z-index:2}
  .badge{display:inline-block;font-size:11px;letter-spacing:1.4px;text-transform:uppercase;color:#7dffd0;
    border:1px solid rgba(56,230,163,.5);background:rgba(56,230,163,.12);padding:4px 10px;border-radius:999px}
  h1{margin:12px 0 6px;font-size:34px;line-height:1.1;color:#fff;
    background:linear-gradient(90deg,#fff,#9fb0ff 60%,#00e5ff);-webkit-background-clip:text;background-clip:text;color:transparent;
    text-shadow:0 8px 30px rgba(124,92,255,.35)}
  p{margin:0;color:#aab4e6;font-size:14px;max-width:360px;line-height:1.5}
  #stage{flex:1;height:100%;position:relative;min-width:240px}
  /* ---- CSS 3D fallback cube ---- */
  .scene{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;perspective:700px}
  .cube{width:110px;height:110px;position:relative;transform-style:preserve-3d;animation:spin 9s linear infinite}
  .face{position:absolute;inset:0;border:1.5px solid rgba(0,229,255,.75);border-radius:14px;
    background:linear-gradient(145deg,rgba(124,92,255,.35),rgba(0,229,255,.12));box-shadow:0 0 24px rgba(0,229,255,.35) inset;
    display:flex;align-items:center;justify-content:center;font-size:34px}
  .f1{transform:translateZ(55px)}.f2{transform:rotateY(180deg) translateZ(55px)}
  .f3{transform:rotateY(90deg) translateZ(55px)}.f4{transform:rotateY(-90deg) translateZ(55px)}
  .f5{transform:rotateX(90deg) translateZ(55px)}.f6{transform:rotateX(-90deg) translateZ(55px)}
  @keyframes spin{from{transform:rotateX(-20deg) rotateY(0)}to{transform:rotateX(-20deg) rotateY(360deg)}}
</style></head>
<body>
<div class="wrap">
  <div class="text">
    <span class="badge">&#9679; Live 24&times;7</span>
    <h1>__BRAND__ Support</h1>
    <p>Ask about cards, transfers, loans or any request. Our AI agents answer instantly and hand over to a human when needed.</p>
  </div>
  <div id="stage">
    <div class="scene" id="fallback"><div class="cube">
      <div class="face f1">&#127974;</div><div class="face f2">&#128179;</div><div class="face f3">&#128274;</div>
      <div class="face f4">&#128176;</div><div class="face f5">&#10024;</div><div class="face f6">&#128172;</div>
    </div></div>
  </div>
</div>

<script>
/* ===== Three.js 3D hero: render_hero_3d() scene ===== */
function initThree(){
  const el = document.getElementById('stage');
  const W = el.clientWidth, H = el.clientHeight;
  const scene = new THREE.Scene();
  const cam = new THREE.PerspectiveCamera(45, W/H, 0.1, 100); cam.position.set(0,0,6.2);
  const r = new THREE.WebGLRenderer({antialias:true, alpha:true});
  r.setSize(W,H); r.setPixelRatio(Math.min(window.devicePixelRatio||1,2));
  scene.add(new THREE.AmbientLight(0x6670ff, .55));
  const l1 = new THREE.PointLight(0x00e5ff, 2.2, 25); l1.position.set(4,3,5); scene.add(l1);
  const l2 = new THREE.PointLight(0x9b6bff, 2.2, 25); l2.position.set(-4,-2,4); scene.add(l2);

  const group = new THREE.Group(); scene.add(group);
  const core = new THREE.Mesh(new THREE.IcosahedronGeometry(1.1,2),
    new THREE.MeshStandardMaterial({color:0x2b2f8f, metalness:.85, roughness:.25, emissive:0x1a1f6b, emissiveIntensity:.7, flatShading:true}));
  const wire = new THREE.Mesh(new THREE.IcosahedronGeometry(1.5,1),
    new THREE.MeshBasicMaterial({color:0x00e5ff, wireframe:true, transparent:true, opacity:.35}));
  group.add(core, wire);

  const rings = [[1.95,0x9b6bff,.5],[2.35,0x00e5ff,-1.0]].map(([rad,col,tilt])=>{
    const m = new THREE.Mesh(new THREE.TorusGeometry(rad,0.02,16,180), new THREE.MeshBasicMaterial({color:col}));
    m.rotation.x = 1.2; m.rotation.y = tilt; group.add(m); return m; });

  const coins = [];
  for(let i=0;i<6;i++){
    const c = new THREE.Mesh(new THREE.CylinderGeometry(.17,.17,.045,28),
      new THREE.MeshStandardMaterial({color:0xffc857, metalness:.6, roughness:.35, emissive:0xb87a00, emissiveIntensity:.8}));
    c.userData.a = i/6*Math.PI*2; coins.push(c); group.add(c); }

  const N = 220, pos = new Float32Array(N*3);
  for(let i=0;i<N*3;i++) pos[i] = (Math.random()-.5)*9;
  const pg = new THREE.BufferGeometry(); pg.setAttribute('position', new THREE.BufferAttribute(pos,3));
  const pts = new THREE.Points(pg, new THREE.PointsMaterial({color:0x9fb0ff, size:.03, transparent:true, opacity:.7}));
  scene.add(pts);

  let mx = 0, my = 0;
  window.addEventListener('mousemove', e => { mx = (e.clientX/innerWidth-.5); my = (e.clientY/innerHeight-.5); });
  const clock = new THREE.Clock();
  (function animate(){
    const t = clock.getElapsedTime();
    core.rotation.y = t*.45; core.rotation.x = t*.2; wire.rotation.y = -t*.3; wire.rotation.z = t*.15;
    rings[0].rotation.z = t*.5; rings[1].rotation.z = -t*.35;
    coins.forEach(c => { const a = c.userData.a + t*.6;
      c.position.set(Math.cos(a)*2.15, Math.sin(a*2+t)*.55, Math.sin(a)*2.15); c.rotation.x = t*2; c.rotation.z = t; });
    pts.rotation.y = t*.03;
    group.rotation.y += (mx*1.2 - group.rotation.y)*.04; group.rotation.x += (my*.8 - group.rotation.x)*.04;
    group.position.y = Math.sin(t*1.2)*.12;
    r.render(scene, cam); requestAnimationFrame(animate);
  })();

  el.innerHTML = ''; el.appendChild(r.domElement);   /* replaces the CSS fallback */
}
(function load(){
  const s = document.createElement('script');
  s.src = 'https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js';
  s.onload = () => { try { initThree(); } catch(e) { /* keep CSS cube */ } };
  s.onerror = () => { /* offline: CSS cube stays */ };
  document.head.appendChild(s);
})();
</script>
</body></html>
"""


def render_hero_3d(brand: str = "NovaBank", height: int = 250) -> None:
    """3D HERO COMPONENT - animated header (Three.js, with CSS 3D fallback)."""
    html = _HTML.replace("__BRAND__", brand)
    if hasattr(st, "iframe"):  # newer Streamlit: st.components.v1.html is deprecated
        st.iframe(html, height=height)
    else:
        import streamlit.components.v1 as components

        components.html(html, height=height)
