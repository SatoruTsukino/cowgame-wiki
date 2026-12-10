// Cow coat models: rebuilds each coat from the part list captured on a live server
// (meshes.bin = real mesh vertices, atlas.webp = real coat textures, coats.json = parts per coat).
(function () {
  "use strict";
  const THREE_URL = "https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js";
  const ORBIT_URL = "https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/controls/OrbitControls.js";
  const loadScript = (src) => new Promise((ok, fail) => { const s = document.createElement("script"); s.src = src; s.onload = ok; s.onerror = fail; document.head.appendChild(s); });

  let ready = null;
  function boot() {
    if (!ready) ready = (async () => {
      await loadScript(THREE_URL);
      await loadScript(ORBIT_URL);
      const [data, bin] = await Promise.all([
        fetch("coats.json?v=16109b7e").then((r) => r.json()),
        // meshes.txt = base64 of gzip of the binary mesh pack (artifacts don't serve .bin)
        fetch("meshes.txt?v=ad0b8377").then((r) => r.text()).then((t) => {
          const raw = Uint8Array.from(atob(t.trim()), (c) => c.charCodeAt(0));
          return new Response(new Blob([raw]).stream().pipeThrough(new DecompressionStream("gzip"))).arrayBuffer();
        }),
      ]);
      // texture atlas pages (256px tiles); one Texture per page, shared by every overlay on that page
      const load = (name) => new Promise((ok, fail) =>
        new THREE.TextureLoader().load(name, (t) => { t.flipY = false; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearFilter; t.generateMipmaps = false; ok(t); }, undefined, fail));
      const atlas = await Promise.all((data.atlas.pages || ["atlas.webp"]).map(load));
      // extra single-image textures (e.g. art recreated from in-game footage), keyed by name
      const extraPages = [...new Set(Object.values(data.atlas.extra || {}).map((e) => e[0]))];
      const extraTex = Object.fromEntries(await Promise.all(extraPages.map(async (n) => [n, await load(n)])));
      atlas.extra = extraTex;
      return makeBuilder(data, bin, atlas);
    })();
    return ready;
  }

  function makeBuilder(data, bin, atlas) {
    const T = THREE;
    const geoCache = new Map();
    const unitBox = new T.BoxGeometry(1, 1, 1);
    const unitSphere = new T.SphereGeometry(0.5, 24, 16);
    const unitCyl = new T.CylinderGeometry(0.5, 0.5, 1, 24); unitCyl.rotateZ(Math.PI / 2);
    const unitWedge = (() => {
      const a = [-.5,-.5,-.5], b = [.5,-.5,-.5], c = [.5,-.5,.5], d = [-.5,-.5,.5], e = [-.5,.5,.5], f = [.5,.5,.5];
      const tris = [a,b,c, a,c,d, d,f,e, d,c,f, a,f,b, a,e,f, a,d,e, b,f,c];
      const g = new T.BufferGeometry(); g.setAttribute("position", new T.Float32BufferAttribute(tris.flat(), 3)); g.computeVertexNormals();
      return g;
    })();
    [unitBox, unitSphere, unitCyl, unitWedge].forEach((g) => (g.userData.shared = true));

    function meshGeo(id) {
      if (geoCache.has(id)) return geoCache.get(id);
      const m = data.mesh[id];
      if (!m) return unitBox;
      const g = new T.BufferGeometry();
      g.setAttribute("position", new T.BufferAttribute(new Float32Array(bin, m.p, m.n * 3), 3));
      g.setAttribute("uv", new T.BufferAttribute(new Float32Array(bin, m.u, m.n * 2), 2));
      g.setIndex(new T.BufferAttribute(m.w === 4 ? new Uint32Array(bin, m.i, m.c) : new Uint16Array(bin, m.i, m.c), 1));
      g.computeVertexNormals(); g.userData.shared = true;
      geoCache.set(id, g);
      return g;
    }

    const A = data.atlas;
    const FACES = { Front: 0, Back: 1, Right: 2, Left: 3, Top: 4, Bottom: 5 };
    const overlayVS = `varying vec3 vP; varying vec3 vN; varying vec2 vUv; varying vec3 vWN;
      void main(){ vP=position; vN=normal; vUv=uv; vWN=normalize(mat3(modelMatrix)*normal); gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0); }`;
    const overlayFS = `uniform sampler2D map; uniform vec4 tile; uniform int mode; uniform int face; uniform vec3 tint; uniform float alpha; uniform vec2 studs; uniform vec3 size; uniform float inset;
      varying vec3 vP; varying vec3 vN; varying vec2 vUv; varying vec3 vWN;
      void main(){ vec2 uv; vec3 n=normalize(vN);
        if(mode==0){ uv=vUv; } else {
          vec3 ax; float u; float v; float su; float sv;
          if(face==0){ax=vec3(0.,0.,-1.);u=.5-vP.x;v=.5-vP.y;su=size.x;sv=size.y;}
          else if(face==1){ax=vec3(0.,0.,1.);u=vP.x+.5;v=.5-vP.y;su=size.x;sv=size.y;}
          else if(face==2){ax=vec3(1.,0.,0.);u=.5-vP.z;v=.5-vP.y;su=size.z;sv=size.y;}
          else if(face==3){ax=vec3(-1.,0.,0.);u=vP.z+.5;v=.5-vP.y;su=size.z;sv=size.y;}
          else if(face==4){ax=vec3(0.,1.,0.);u=.5-vP.x;v=.5-vP.z;su=size.x;sv=size.z;}
          else {ax=vec3(0.,-1.,0.);u=vP.x+.5;v=.5-vP.z;su=size.x;sv=size.z;}
          vec3 an=abs(n); float mx=max(an.x,max(an.y,an.z));
          if(dot(n,ax)<mx-0.001) discard;
          if(studs.x>0.){u=fract(u*su/studs.x);v=fract(v*sv/studs.y);}
          if(u<0.||u>1.||v<0.||v>1.) discard; uv=vec2(u,v); }
        vec4 c=texture2D(map, tile.xy+clamp(uv,inset,1.-inset)*tile.zw);
        float a=c.a*alpha; if(a<.03) discard;
        vec3 wn=normalize(vWN); float l=.68+.18*max(dot(wn,normalize(vec3(.5,.8,-.4))),0.)+.06*wn.y;
        gl_FragColor=vec4(c.rgb*tint*l,a); }`;

    function overlay(geo, texIndex, opts) {
      let map, tileRect, inset = 0.02;
      if (typeof texIndex === "string") {
        const [img, x, y, w, h] = A.extra[texIndex];
        map = atlas.extra[img]; tileRect = new T.Vector4(x, y, w, h); inset = 0.004;
      } else {
        const perPage = A.cols * A.rows, page = Math.floor(texIndex / perPage), local = texIndex % perPage;
        const col = local % A.cols, row = Math.floor(local / A.cols);
        map = atlas[page] || atlas[0]; tileRect = new T.Vector4(col / A.cols, row / A.rows, 1 / A.cols, 1 / A.rows);
      }
      const layer = opts.layer || 1; // Roblox Decal.ZIndex: higher draws on top
      return new T.ShaderMaterial({
        vertexShader: overlayVS, fragmentShader: overlayFS, transparent: true, depthWrite: false,
        polygonOffset: true, polygonOffsetFactor: -0.5, polygonOffsetUnits: -4 * layer,
        uniforms: {
          map: { value: map }, tile: { value: tileRect }, inset: { value: inset },
          mode: { value: opts.mode }, face: { value: opts.face || 0 }, tint: { value: new T.Color(opts.tint || "#ffffff") },
          alpha: { value: opts.alpha == null ? 1 : opts.alpha }, studs: { value: new T.Vector2(opts.su || 0, opts.sv || 0) },
          size: { value: new T.Vector3(...(opts.size || [1, 1, 1])) },
        },
      });
    }

    function material(hex, transp, mat) {
      const color = new T.Color("#" + hex);
      const m = new T.MeshStandardMaterial({ color, roughness: 0.6, metalness: 0, side: T.DoubleSide });
      if (mat === "Metal" || mat === "DiamondPlate" || mat === "CorrodedMetal" || mat === "Foil") { m.metalness = 0.55; m.roughness = 0.35; }
      else if (mat === "Fabric" || mat === "Leather" || mat === "Grass" || mat === "Sand") m.roughness = 0.95;
      else if (mat === "Wood" || mat === "WoodPlanks" || mat === "Slate") m.roughness = 0.85;
      else if (mat === "Neon") { m.emissive = color.clone(); m.emissiveIntensity = 0.85; }
      else if (mat === "Glass" || mat === "Ice") { m.roughness = 0.1; }
      if (transp > 0) { m.transparent = true; m.opacity = 1 - transp; if (transp > 0.45) m.depthWrite = false; }
      return m;
    }

    function addPart(group, [gi, hex, transp, mat, decals, mtex]) {
      const [shape, size, cf, mt, ms, mid] = data.geo[gi];
      let geo = unitBox;
      if (shape === "MeshPart") geo = meshGeo(mid);
      else if (mt === "Sphere" || shape === "Ball") geo = unitSphere;
      else if (mt === "Wedge" || shape === "WedgePart" || shape === "Wedge" || shape === "CornerWedgePart") geo = unitWedge;
      else if (shape === "Cylinder") geo = unitCyl;
      const holder = new T.Group();
      const [x, y, z, r00, r01, r02, r10, r11, r12, r20, r21, r22] = cf;
      holder.matrixAutoUpdate = false;
      holder.matrix.set(r00, r01, r02, x, r10, r11, r12, y, r20, r21, r22, z, 0, 0, 0, 1);
      const sx = ms ? size[0] * ms[0] : size[0], sy = ms ? size[1] * ms[1] : size[1], sz = ms ? size[2] * ms[2] : size[2];
      const add = (m, order) => {
        const mesh = new T.Mesh(geo, m); mesh.scale.set(sx, sy, sz);
        if (ms) mesh.position.set(ms[3], ms[4], ms[5]);
        if (order) mesh.renderOrder = order;
        holder.add(mesh);
      };
      if (transp < 0.98) {
        const mat0 = material(hex, transp, mat);
        if (mid === "rbxassetid://118307746348495") { mat0.polygonOffset = true; mat0.polygonOffsetFactor = -2; mat0.polygonOffsetUnits = -100; }
        add(mat0, transp > 0 ? 20 : 0);
      }
      if (typeof mtex === "string" || mtex >= 0) add(overlay(geo, mtex, { mode: 0 }), 1);
      if (decals) for (const [face, ti, tint, dt, su, sv, z] of [...decals].sort((a, b) => (a[6] || 1) - (b[6] || 1))) {
        if (typeof ti !== "string" && ti < 0) continue;
        const layer = z || 1;
        add(overlay(geo, ti, { mode: 1, face: FACES[face] || 0, tint: "#" + tint, alpha: 1 - dt, su, sv, size: [sx, sy, sz], layer }), (transp > 0 ? 20 : 2) + layer);
      }
      group.add(holder);
    }

    function build(coatId) {
      const parts = data.coats[coatId];
      if (!parts) return null;
      const group = new T.Group();
      for (const p of parts) addPart(group, p);
      return group;
    }

    const HORN_MIDS = new Set(["rbxassetid://99624357309781", "rbxassetid://88758425187107", "rbxassetid://127809201542600", "rbxassetid://116954804680409"]);
    const HOOF_MID = "rbxassetid://91580075120465";
    let classicSigs = null;
    const partSig = ([gi, hex, transp, mat]) => {
      const [shape, size, cf, mt, ms, mid] = data.geo[gi];
      return JSON.stringify([shape, size, cf, mid, hex, transp, mat]);
    };
    function buildCustom(cfg) {
      const key = cfg.mod ? `mod:${cfg.mod}:${cfg.coat}` : cfg.coat;
      const base = data.coats[key] || data.coats[cfg.coat] || data.coats.ClassicCoat;
      if (!base) return null;
      if (!classicSigs) classicSigs = new Set((data.coats.ClassicCoat || []).map(partSig));
      const group = new T.Group();
      for (const p of base) {
        const mid = data.geo[p[0]][5];
        if (cfg.Horns && HORN_MIDS.has(mid)) continue;
        if (cfg.Hooves && mid === HOOF_MID) continue;
        addPart(group, p);
      }
      for (const slot of ["Headwear", "Horns", "Hooves", "Bell", "CoatDetail"]) {
        const id = cfg[slot];
        if (!id) continue;
        const acc = data.coats["acc:" + id];
        if (!acc) continue;
        for (const p of acc) {
          const mid = data.geo[p[0]][5];
          if (cfg.Horns && slot !== "Horns" && HORN_MIDS.has(mid)) continue;
          if (cfg.Hooves && slot !== "Hooves" && mid === HOOF_MID) continue;
          if (!classicSigs.has(partSig(p))) addPart(group, p);
        }
      }
      return group;
    }

    function dispose(group) {
      group.traverse((o) => {
        if (o.material) o.material.dispose();
        if (o.geometry && !o.geometry.userData.shared) o.geometry.dispose();
      });
    }

    function frame(camera, group, dir) {
      group.updateMatrixWorld(true);
      const box = new T.Box3().setFromObject(group);
      const sphere = box.getBoundingSphere(new T.Sphere());
      const d = sphere.radius / Math.sin((camera.fov * Math.PI) / 360) * 1.02;
      camera.position.copy(sphere.center).addScaledVector(dir.clone().normalize(), d);
      camera.near = d / 50; camera.far = d * 10; camera.updateProjectionMatrix();
      camera.lookAt(sphere.center);
      return sphere.center;
    }

    // soft, bright lighting like the in-game wardrobe preview
    function lights(scene) {
      scene.add(new T.HemisphereLight(0xfffdf6, 0xb9ad98, 0.72));
      const key = new T.DirectionalLight(0xffffff, 0.42); key.position.set(5, 9, -4); scene.add(key);
      const fill = new T.DirectionalLight(0xfff4e0, 0.18); fill.position.set(-6, 3, 5); scene.add(fill);
    }

    // grass pedestal from the in-game Preview screen
    function pedestal(group) {
      group.updateMatrixWorld(true);
      const box = new T.Box3().setFromObject(group);
      const r = Math.max(box.max.x - box.min.x, box.max.z - box.min.z) * 0.62;
      const cx = (box.min.x + box.max.x) / 2, cz = (box.min.z + box.max.z) / 2, y = box.min.y;
      const base = new T.Mesh(new T.CylinderGeometry(r, r * 1.02, 0.35, 48), new T.MeshStandardMaterial({ color: 0x95cf72, roughness: 0.9 }));
      base.position.set(cx, y - 0.175, cz);
      const inner = new T.Mesh(new T.CylinderGeometry(r * 0.62, r * 0.62, 0.02, 48), new T.MeshStandardMaterial({ color: 0x7fb35e, roughness: 0.95 }));
      inner.position.set(cx, y + 0.011, cz);
      const p = new T.Group(); p.add(base, inner); return p;
    }

    return { T, build, buildCustom, dispose, frame, lights, pedestal, has: (id) => !!data.coats[id] };
  }

  // ---------- thumbnails ----------
  const VIEW = [1.25, 0.62, -0.72]; // in-game wardrobe angle: from the cow's right side, head on the right (cows face -Z)
  let thumbR = null, thumbQueue = [], thumbBusy = false;
  async function drainThumbs() {
    if (thumbBusy) return; thumbBusy = true;
    let B;
    try { B = await boot(); } catch (e) { thumbBusy = false; document.documentElement.dataset.models = "failed"; return; }
    const T = B.T;
    if (!thumbR) {
      thumbR = new T.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
      thumbR.setPixelRatio(1); thumbR.setSize(360, 240, false);
    }
    while (thumbQueue.length) {
      const el = thumbQueue.shift();
      const id = el.dataset.coat;
      if (!B.has(id) || el.dataset.done) continue;
      const scene = new T.Scene(); B.lights(scene);
      const g = B.build(id); scene.add(g);
      const cam = new T.PerspectiveCamera(30, 1.5, 0.1, 100); B.frame(cam, g, new T.Vector3(...VIEW));
      thumbR.render(scene, cam);
      const img = new Image(); img.className = "r3d"; img.alt = ""; img.width = 360; img.height = 240; img.src = thumbR.domElement.toDataURL("image/webp", 0.85);
      el.appendChild(img); el.dataset.done = "1";
      B.dispose(g);
      await new Promise((r) => setTimeout(r, 0));
    }
    thumbBusy = false;
  }

  // ---------- interactive viewer ----------
  let viewer = null;
  async function openViewer(id, name, meta) {
    const dlg = document.getElementById("cow-viewer");
    dlg.querySelector("h3").textContent = name;
    dlg.querySelector(".v-meta").textContent = meta || "";
    if (!dlg.open) dlg.showModal();
    let B;
    try { B = await boot(); } catch (e) { dlg.querySelector(".v-status").textContent = "3D models couldn't load. Check your connection and try again."; return; }
    const T = B.T, canvas = dlg.querySelector("canvas");
    if (!viewer) {
      const r = new T.WebGLRenderer({ canvas, antialias: true, alpha: true });
      r.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
      const cam = new T.PerspectiveCamera(32, 1.5, 0.1, 100);
      const ctl = new T.OrbitControls(cam, canvas); ctl.enableDamping = true; ctl.autoRotate = !matchMedia("(prefers-reduced-motion: reduce)").matches; ctl.autoRotateSpeed = 1.4;
      viewer = { r, cam, ctl, scene: null, group: null, raf: 0 };
    }
    const v = viewer;
    if (v.group) { v.scene.remove(v.group); B.dispose(v.group); }
    v.scene = new T.Scene(); B.lights(v.scene);
    v.group = B.build(id); v.group.add(B.pedestal(v.group)); v.scene.add(v.group);
    const size = () => { const w = canvas.clientWidth || 600, h = canvas.clientHeight || 400; v.r.setSize(w, h, false); v.cam.aspect = w / h; v.cam.updateProjectionMatrix(); };
    size();
    v.ctl.target.copy(B.frame(v.cam, v.group, new T.Vector3(...VIEW)));
    dlg.querySelector(".v-status").textContent = "Drag to turn · scroll or pinch to zoom";
    cancelAnimationFrame(v.raf);
    const loop = () => { if (!dlg.open) return; size(); v.ctl.update(); v.r.render(v.scene, v.cam); v.raf = requestAnimationFrame(loop); };
    loop();
  }

  async function mountPreview(canvas, statusEl, initialCfg) {
    let B;
    try { B = await boot(); } catch (e) { if (statusEl) statusEl.textContent = "3D models couldn't load."; return null; }
    const T = B.T;
    const r = new T.WebGLRenderer({ canvas, antialias: true, alpha: true });
    r.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
    const cam = new T.PerspectiveCamera(32, 1.5, 0.1, 100);
    const ctl = new T.OrbitControls(cam, canvas);
    ctl.enableDamping = true;
    ctl.autoRotate = !matchMedia("(prefers-reduced-motion: reduce)").matches;
    ctl.autoRotateSpeed = 1.1;
    const scene = new T.Scene(); B.lights(scene);
    let group = null, framed = false, raf = 0;
    const size = () => { const w = canvas.clientWidth || 420, h = canvas.clientHeight || 300; r.setSize(w, h, false); cam.aspect = w / h; cam.updateProjectionMatrix(); };
    const set = (cfg, resetCam) => {
      if (group) { scene.remove(group); B.dispose(group); }
      group = B.buildCustom(cfg);
      if (!group) return;
      group.add(B.pedestal(group));
      scene.add(group);
      size();
      if (!framed || resetCam) { ctl.target.copy(B.frame(cam, group, new T.Vector3(...VIEW))); framed = true; }
    };
    set(initialCfg, true);
    if (statusEl) statusEl.textContent = "Drag to turn · scroll or pinch to zoom";
    const loop = () => { if (canvas.offsetParent !== null) { size(); ctl.update(); r.render(scene, cam); } raf = requestAnimationFrame(loop); };
    loop();
    return { set, resetCamera: () => group && ctl.target.copy(B.frame(cam, group, new T.Vector3(...VIEW))) };
  }

  window.CowModels = {
    // render the 3D card picture the first time a card is hovered or focused
    render(el) { if (el.dataset.done || el.dataset.queued) return; el.dataset.queued = "1"; thumbQueue.push(el); drainThumbs(); },
    open: openViewer,
    preview: mountPreview,
  };
})();
