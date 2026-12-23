let THREE = null;
let STLLoader = null;
let OrbitControls = null;

const PIECES = [
  {
    id: '01',
    file: '01_wall_corrugated_iron.stl',
    preview: 'previews/01_wall_corrugated_iron.png',
    title: 'Corrugated Iron Trench Wall',
    styleLabel: 'Corrugated Iron',
    category: 'iron',
    dims: '120 × 82 × 57 mm',
    overhang: '0.54%',
    bed: '98.4 cm²',
    desc: 'Overlapping vertical corrugated panels, 37° corbeled retaining straps with rivets, heavy timber posts with 42° knee braces, planked firestep, and settled double-course sandbags.',
  },
  {
    id: '02',
    file: '02_wall_heavy_timber.stl',
    preview: 'previews/02_wall_heavy_timber.png',
    title: 'Heavy Timber & Pilgrim Cross Wall',
    styleLabel: 'Heavy Timber',
    category: 'timber',
    dims: '120 × 83 × 57 mm',
    overhang: '0.32%',
    bed: '98.4 cm²',
    desc: 'Stacked rough-hewn horizontal timber beams, vertical log retention posts with bolted iron washers, planked firestep, settled sandbags, and a grimdark double-barred Pilgrim Cross on the outer berm.',
  },
  {
    id: '03',
    file: '03_wall_gothic_concrete.stl',
    preview: 'previews/03_wall_gothic_concrete.png',
    title: 'Gothic Ecclesiastic Concrete Wall',
    styleLabel: 'Gothic Concrete',
    category: 'gothic',
    dims: '120 × 83 × 60 mm',
    overhang: '0.55%',
    bed: '98.4 cm²',
    desc: 'Weathered concrete masonry with triple pointed Gothic lancet niches, central Patriarchal reliquary cross, riveted iron pilasters, armored tread-plate firestep, and crenellated stone parapet.',
  },
  {
    id: '04',
    file: '04_corner_90deg_corrugated.stl',
    preview: 'previews/04_corner_90deg_corrugated.png',
    title: '90° Interior Trench Corner',
    styleLabel: 'Corrugated Iron',
    category: 'iron',
    dims: '110 × 110 × 57 mm',
    overhang: '0.43%',
    bed: '111.8 cm²',
    desc: 'True 90° interior elbow matching the exact 34 / 12 / 36 mm straight-wall profile on both connecting faces, with corner timber post, wrapping firestep, and mitered sandbag parapet.',
  },
  {
    id: '05',
    file: '05_bunker_embrasure_wall.stl',
    preview: 'previews/05_bunker_embrasure_wall.png',
    title: 'Fortified Bunker Embrasure Wall',
    styleLabel: 'Gothic & Bunker',
    category: 'gothic',
    dims: '120 × 82 × 64 mm',
    overhang: '0.01%',
    bed: '98.4 cm²',
    desc: 'Raised armored concrete casemate with twin true through-wall firing slits vaulted at 40° (zero flat bridge), riveted steel cheek plates, visor brow, and Trench Cross emblem.',
  },
  {
    id: '06',
    file: '06_wall_breached_damaged.stl',
    preview: 'previews/06_wall_breached_damaged.png',
    title: 'Artillery-Breached Trench Wall',
    styleLabel: 'Corrugated Iron',
    category: 'iron',
    dims: '120 × 82 × 53 mm',
    overhang: '0.10%',
    bed: '98.4 cm²',
    desc: 'Corrugated iron and timber section blown open by a shell impact, featuring intact modular end caps, jagged breach walls, climbable rubble ramp, broken beams, and spilled sandbags.',
  },
  {
    id: '07',
    file: '07_duckboard_floor_tile.stl',
    preview: 'previews/07_duckboard_floor_tile.png',
    title: 'Modular Duckboard Floor Tile',
    styleLabel: 'Floor & Scatter',
    category: 'scatter',
    dims: '120 × 70 × 7 mm',
    overhang: '0.00%',
    bed: '84.0 cm²',
    desc: 'Textured muddy trench floor with longitudinal sleeper rails, 16 weathered duckboard slats (including a cracked plank), nail heads, and half-sunken mud stones.',
  },
  {
    id: '08',
    file: '08_scatter_sandbag_barricade.stl',
    preview: 'previews/08_scatter_sandbag_barricade.png',
    title: 'Sandbag & Iron-Stake Barricade',
    styleLabel: 'No-Man\'s-Land Scatter',
    category: 'scatter',
    dims: '88 × 37 × 30 mm',
    overhang: '0.85%',
    bed: '25.5 cm²',
    desc: 'Curved freestanding 3-course pyramidal burlap sandbag barricade reinforced with three chunky angled iron stakes on a sculpted flat-bottomed mud base.',
  },
  {
    id: '09',
    file: '09_scatter_shell_crater.stl',
    preview: 'previews/09_scatter_shell_crater.png',
    title: 'Artillery Shell Crater & Blast Pit',
    styleLabel: 'No-Man\'s-Land Scatter',
    category: 'scatter',
    dims: '124 × 105 × 24 mm',
    overhang: '0.64%',
    bed: '94.5 cm²',
    desc: 'Asymmetric blown-out WWI shell crater with a flat playable inner mud basin (~58 mm diameter for 25–40 mm bases), jagged blast rim, half-buried broken planks, rubble, and a dud shell tail.',
  },
  {
    id: '10',
    file: '10_scatter_barbed_wire_entanglement.stl',
    preview: 'previews/10_scatter_barbed_wire_entanglement.png',
    title: 'Barbed-Wire Spool Posts & Cheval-de-Frise',
    styleLabel: 'No-Man\'s-Land Scatter',
    category: 'scatter',
    dims: '110 × 45 × 27 mm',
    overhang: '0.63%',
    bed: '39.1 cm²',
    desc: 'Sculpted mud strip with three X-crossed iron knife-rest posts, spiked cheval-de-frise spine, and two upright wire cable spools — print ready as-is or wrap with craft wire.',
  },
  {
    id: '11',
    file: '11_scatter_ammo_crates_supply.stl',
    preview: 'previews/11_scatter_ammo_crates_supply.png',
    title: 'Trench Supply & Ammo Crate Stack',
    styleLabel: 'No-Man\'s-Land Scatter',
    category: 'scatter',
    dims: '76 × 58 × 30 mm',
    overhang: '0.33%',
    bed: '34.2 cm²',
    desc: 'Three stacked wooden ammunition crates with plank grooves, corner battens, and corbeled latch clasps on a mud-caked pallet beside a jerrycan and two standing shells.',
  },
  {
    id: '12',
    file: '12_scatter_grave_crosses_cairn.stl',
    preview: 'previews/12_scatter_grave_crosses_cairn.png',
    title: 'Pilgrim Grave Crosses & Shrine Cairn',
    styleLabel: 'No-Man\'s-Land Scatter',
    category: 'scatter',
    dims: '85 × 57 × 49 mm',
    overhang: '0.11%',
    bed: '37.3 cm²',
    desc: 'Rocky battlefield grave mound crowned by a tall double-barred Patriarchal iron cross, two flanking tilted crosses, a settled sandbag, and a Brodie trench helmet atop a memorial stake.',
  },
  {
    id: '13',
    file: '13_scatter_artillery_shell_pile.stl',
    preview: 'previews/13_scatter_artillery_shell_pile.png',
    title: 'Artillery Shell Stack & Ordnance Dump',
    styleLabel: 'No-Man\'s-Land Scatter',
    category: 'scatter',
    dims: '79 × 59 × 31 mm',
    overhang: '0.35%',
    bed: '36.0 cm²',
    desc: '3-2-1 pyramid stack of six heavy howitzer shells cradled between timber rack chocks on a planked ordnance deck, staged alongside three upright brass shells and a fuse crate.',
  },
  {
    id: '14',
    file: '14_scatter_ruined_shrine_pillar.stl',
    preview: 'previews/14_scatter_ruined_shrine_pillar.png',
    title: 'Shattered Wayside Shrine Pillar',
    styleLabel: 'No-Man\'s-Land Scatter',
    category: 'scatter',
    dims: '70 × 65 × 56 mm',
    overhang: '0.33%',
    bed: '35.6 cm²',
    desc: 'Stepped octagonal Gothic stone plinth supporting a shell-shattered shrine corner pillar with a pointed lancet niche, raised double-barred cross, riveted buttress pier, and fallen masonry.',
  },
];

const FILAMENTS = {
  clay: { color: 0xb9af9c, roughness: 0.78, metalness: 0.06 },
  concrete: { color: 0xa2a7ac, roughness: 0.84, metalness: 0.05 },
  iron: { color: 0x6f747a, roughness: 0.45, metalness: 0.55 },
  charcoal: { color: 0x3b3a38, roughness: 0.68, metalness: 0.14 },
};

// State
let activePiece = PIECES[0];
let viewMode = '3d'; // '3d' | 'studio'
let wireframe = false;
let overhangMode = false;
let turntable = false;
let activeFilament = 'clay';
let webglAvailable = false;

// Three.js objects
let renderer, scene, camera, controls, currentMesh, currentGeo, basePlane, stlLoader;
const geoCache = new Map();

// DOM references
const canvasHost = document.getElementById('stl-canvas-host');
const studioFallback = document.getElementById('studio-fallback');
const studioFallbackImg = document.getElementById('studio-fallback-img');
const viewerStatus = document.getElementById('viewer-status');
const viewerStatusText = document.getElementById('viewer-status-text');

const inspCode = document.getElementById('insp-code');
const inspTitle = document.getElementById('insp-title');
const inspDesc = document.getElementById('insp-desc');
const inspDims = document.getElementById('insp-dims');
const inspOv = document.getElementById('insp-ov');
const inspBed = document.getElementById('insp-bed');
const inspDownload = document.getElementById('insp-download');
const inspOpenRender = document.getElementById('insp-open-render');

const btnMode3d = document.getElementById('btn-mode-3d');
const btnModeStudio = document.getElementById('btn-mode-studio');
const btnWireframe = document.getElementById('btn-wireframe');
const btnOverhang = document.getElementById('btn-overhang');
const btnTurntable = document.getElementById('btn-turntable');

function showStatus(msg) {
  viewerStatusText.textContent = msg;
  viewerStatus.classList.add('is-visible');
}

function hideStatus() {
  viewerStatus.classList.remove('is-visible');
}

async function initThree() {
  try {
    const [threeMod, stlMod, orbitMod] = await Promise.all([
      import('three'),
      import('three/addons/loaders/STLLoader.js'),
      import('three/addons/controls/OrbitControls.js'),
    ]);
    THREE = threeMod;
    STLLoader = stlMod.STLLoader;
    OrbitControls = orbitMod.OrbitControls;
    stlLoader = new STLLoader();

    renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'high-performance' });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.setSize(canvasHost.clientWidth || 720, canvasHost.clientHeight || 460);
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.08;
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    canvasHost.appendChild(renderer.domElement);
    webglAvailable = true;
  } catch (err) {
    webglAvailable = false;
    setViewMode('studio');
    return;
  }

  scene = new THREE.Scene();

  camera = new THREE.PerspectiveCamera(
    36,
    (canvasHost.clientWidth || 720) / (canvasHost.clientHeight || 460),
    1,
    2000
  );

  controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  controls.dampingFactor = 0.07;
  controls.minDistance = 40;
  controls.maxDistance = 480;
  controls.maxPolarAngle = Math.PI * 0.495;

  // 3-point foundry lighting (warm key, cool fill, crisp rim)
  scene.add(new THREE.HemisphereLight(0xf3ebd9, 0x2a2520, 0.72));

  const keyLight = new THREE.DirectionalLight(0xfff1dc, 1.55);
  keyLight.position.set(140, 210, 160);
  keyLight.castShadow = true;
  keyLight.shadow.mapSize.set(1024, 1024);
  keyLight.shadow.camera.near = 20;
  keyLight.shadow.camera.far = 520;
  const s = 110;
  keyLight.shadow.camera.left = -s;
  keyLight.shadow.camera.right = s;
  keyLight.shadow.camera.top = s;
  keyLight.shadow.camera.bottom = -s;
  keyLight.shadow.bias = -0.0005;
  scene.add(keyLight);

  const fillLight = new THREE.DirectionalLight(0x9ab3c8, 0.55);
  fillLight.position.set(-160, 90, -120);
  scene.add(fillLight);

  const rimLight = new THREE.DirectionalLight(0xd9a861, 0.45);
  rimLight.position.set(40, 120, -180);
  scene.add(rimLight);

  // Build-plate pedestal disc (subtle grounded stage)
  const plateGeo = new THREE.CylinderGeometry(115, 118, 2, 64);
  const plateMat = new THREE.MeshStandardMaterial({
    color: 0x191816,
    roughness: 0.92,
    metalness: 0.08,
  });
  basePlane = new THREE.Mesh(plateGeo, plateMat);
  basePlane.position.y = -1.05;
  basePlane.receiveShadow = true;
  scene.add(basePlane);

  const resizeObserver = new ResizeObserver(() => {
    if (!renderer || !canvasHost) return;
    const w = canvasHost.clientWidth;
    const h = canvasHost.clientHeight;
    if (w > 0 && h > 0) {
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      renderer.setSize(w, h);
    }
  });
  resizeObserver.observe(canvasHost);

  const animate = () => {
    requestAnimationFrame(animate);
    if (turntable && currentMesh && viewMode === '3d') {
      currentMesh.rotation.y += 0.0045;
    }
    controls.update();
    renderer.render(scene, camera);
  };
  animate();
}

function buildOverhangColors(geometry, baseHex) {
  // STL is oriented Z-up in file; we rotate -90 deg around X so +Z becomes +Y in Three.js!
  // After applying geometry rotation, vertical up is +Y, so overhang faces have normal.y < -sin(52 deg) (-0.788) above y = 1.2mm!
  const pos = geometry.attributes.position;
  const nrm = geometry.attributes.normal;
  const count = pos.count;
  const colors = new Float32Array(count * 3);

  const baseColor = new THREE.Color(baseHex);
  const warnColor = new THREE.Color(0xd94834);

  for (let i = 0; i < count; i += 3) {
    const cy = (pos.getY(i) + pos.getY(i + 1) + pos.getY(i + 2)) / 3;
    const ny = (nrm.getY(i) + nrm.getY(i + 1) + nrm.getY(i + 2)) / 3;
    const isOverhang = cy > 1.2 && ny < -0.788;
    const c = isOverhang ? warnColor : baseColor;
    for (let k = 0; k < 3; k++) {
      colors[(i + k) * 3] = c.r;
      colors[(i + k) * 3 + 1] = c.g;
      colors[(i + k) * 3 + 2] = c.b;
    }
  }
  return new THREE.BufferAttribute(colors, 3);
}

function makeMaterial(geometry) {
  const preset = FILAMENTS[activeFilament];
  if (overhangMode) {
    geometry.setAttribute('color', buildOverhangColors(geometry, preset.color));
    return new THREE.MeshStandardMaterial({
      vertexColors: true,
      roughness: 0.75,
      metalness: 0.08,
      wireframe,
      flatShading: true,
    });
  }
  return new THREE.MeshStandardMaterial({
    color: preset.color,
    roughness: preset.roughness,
    metalness: preset.metalness,
    wireframe,
    flatShading: true,
  });
}

function setCameraPreset(preset) {
  if (!camera || !controls || !currentGeo) return;
  const box = currentGeo.boundingBox;
  const size = new THREE.Vector3();
  box.getSize(size);
  const maxDim = Math.max(size.x, size.y, size.z, 60);
  const dist = maxDim * 1.55;
  const targetY = size.y * 0.42;

  controls.target.set(0, targetY, 0);
  if (currentMesh) currentMesh.rotation.y = 0;

  if (preset === 'front') {
    // Trench interior faces +Z after -90 deg X rotation (wait: STL -Y maps to +Z? Let's check!)
    // Rotation -90 deg around X: (x, y, z) -> (x, z, -y).
    // So STL -Y (trench interior) maps to +Z! STL +Y (mud berm) maps to -Z!
    camera.position.set(-dist * 0.58, dist * 0.52, dist * 0.88);
  } else if (preset === 'rear') {
    camera.position.set(dist * 0.62, dist * 0.54, -dist * 0.86);
  } else if (preset === 'top') {
    camera.position.set(0, dist * 1.35, 16);
  }
  controls.update();
}

function displayGeometry(geometry) {
  if (currentMesh) {
    scene.remove(currentMesh);
    currentMesh.material.dispose();
  }
  currentGeo = geometry;
  const mat = makeMaterial(geometry);
  currentMesh = new THREE.Mesh(geometry, mat);
  currentMesh.castShadow = true;
  currentMesh.receiveShadow = true;
  scene.add(currentMesh);
  setCameraPreset('front');
  hideStatus();
}

function loadPieceSTL(piece) {
  studioFallbackImg.src = piece.preview;
  studioFallbackImg.alt = `${piece.title} dual-angle studio preview`;

  if (!webglAvailable || viewMode === 'studio') {
    hideStatus();
    return;
  }

  const url = `stl/${piece.file}`;
  if (geoCache.has(url)) {
    displayGeometry(geoCache.get(url));
    return;
  }

  showStatus(`Loading ${piece.file}…`);
  stlLoader.load(
    url,
    (rawGeo) => {
      // Convert Z-up STL to Y-up Three.js: rotate -90 deg around X
      rawGeo.rotateX(-Math.PI / 2);
      rawGeo.computeBoundingBox();
      const box = rawGeo.boundingBox;
      const cx = (box.min.x + box.max.x) * 0.5;
      const cz = (box.min.z + box.max.z) * 0.5;
      const minY = box.min.y;
      rawGeo.translate(-cx, -minY, -cz);
      rawGeo.computeBoundingBox();
      rawGeo.computeVertexNormals();
      geoCache.set(url, rawGeo);
      if (activePiece.id === piece.id) {
        displayGeometry(rawGeo);
      }
    },
    undefined,
    () => {
      showStatus('Live 3D unavailable — showing studio render');
      setTimeout(() => setViewMode('studio'), 600);
    }
  );
}

function updateInspectorUI(piece) {
  inspCode.textContent = `${piece.id} · ${piece.styleLabel.toUpperCase()}`;
  inspTitle.textContent = piece.title;
  inspDesc.textContent = piece.desc;
  inspDims.textContent = piece.dims;
  inspOv.textContent = piece.overhang;
  inspBed.textContent = piece.bed;
  inspDownload.href = `stl/${piece.file}`;
  inspDownload.setAttribute('download', piece.file);
  inspOpenRender.href = piece.preview;

  document.querySelectorAll('.piece-list-btn').forEach((btn) => {
    btn.classList.toggle('is-active', btn.dataset.id === piece.id);
    btn.setAttribute('aria-selected', btn.dataset.id === piece.id ? 'true' : 'false');
  });
}

function selectPiece(piece, scrollToWorkbench = false) {
  activePiece = piece;
  updateInspectorUI(piece);
  loadPieceSTL(piece);
  if (scrollToWorkbench) {
    document.getElementById('workbench').scrollIntoView({ behavior: 'smooth', block: 'start' });
  }
}

function setViewMode(mode) {
  viewMode = webglAvailable ? mode : 'studio';
  btnMode3d.classList.toggle('is-active', viewMode === '3d');
  btnModeStudio.classList.toggle('is-active', viewMode === 'studio');
  studioFallback.classList.toggle('is-visible', viewMode === 'studio');
  if (viewMode === '3d') {
    loadPieceSTL(activePiece);
  } else {
    hideStatus();
  }
}

function refreshMaterial() {
  if (!currentMesh || !currentGeo) return;
  currentMesh.material.dispose();
  currentMesh.material = makeMaterial(currentGeo);
}

function renderSidebarList() {
  const ul = document.getElementById('piece-list');
  ul.innerHTML = '';
  PIECES.forEach((p) => {
    const li = document.createElement('li');
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'piece-list-btn';
    btn.dataset.id = p.id;
    btn.setAttribute('role', 'option');
    btn.innerHTML = `
      <span><span class="piece-num">${p.id}</span>${p.title}</span>
      <span class="piece-dim-mini">${p.overhang}</span>
    `;
    btn.addEventListener('click', () => selectPiece(p, false));
    li.appendChild(btn);
    ul.appendChild(li);
  });
}

function renderGallery(filter = 'all') {
  const grid = document.getElementById('gallery-grid');
  grid.innerHTML = '';
  const list = filter === 'all' ? PIECES : PIECES.filter((p) => p.category === filter);

  list.forEach((p) => {
    const card = document.createElement('article');
    card.className = 'plate-card';
    card.innerHTML = `
      <div class="plate-media">
        <img src="${p.preview}" alt="${p.title} — trench interior and exterior preview" loading="lazy" />
        <div class="plate-angle-tags">
          <span>${p.category === 'scatter' ? 'Front 3/4 View' : 'Trench Interior'}</span>
          <span>${p.category === 'scatter' ? 'Rear 3/4 View' : "No-Man's-Land Exterior"}</span>
        </div>
      </div>
      <div class="plate-body">
        <div class="plate-top">
          <h3 class="plate-title">${p.id}. ${p.title}</h3>
          <span class="plate-style">${p.styleLabel}</span>
        </div>
        <p class="plate-desc">${p.desc}</p>
        <div class="plate-meta-row">
          <span>Size: <strong>${p.dims}</strong></span>
          <span>Bed: <strong>${p.bed}</strong></span>
          <span>&gt;52° Overhang: <strong>${p.overhang}</strong></span>
        </div>
        <div class="plate-actions">
          <button type="button" class="btn btn-secondary btn-sm btn-inspect-3d">Inspect in 3D</button>
          <a class="btn btn-primary btn-sm" href="stl/${p.file}" download="${p.file}">Download .STL</a>
        </div>
      </div>
    `;
    card.querySelector('.btn-inspect-3d').addEventListener('click', () => {
      setViewMode('3d');
      selectPiece(p, true);
    });
    grid.appendChild(card);
  });
}

function bindEvents() {
  btnMode3d.addEventListener('click', () => setViewMode('3d'));
  btnModeStudio.addEventListener('click', () => setViewMode('studio'));

  btnWireframe.addEventListener('click', () => {
    wireframe = !wireframe;
    btnWireframe.classList.toggle('is-active', wireframe);
    refreshMaterial();
  });

  btnOverhang.addEventListener('click', () => {
    overhangMode = !overhangMode;
    btnOverhang.classList.toggle('is-active', overhangMode);
    if (viewMode !== '3d') setViewMode('3d');
    refreshMaterial();
  });

  btnTurntable.addEventListener('click', () => {
    turntable = !turntable;
    btnTurntable.classList.toggle('is-active', turntable);
  });

  document.getElementById('btn-cam-front').addEventListener('click', () => setCameraPreset('front'));
  document.getElementById('btn-cam-rear').addEventListener('click', () => setCameraPreset('rear'));
  document.getElementById('btn-cam-top').addEventListener('click', () => setCameraPreset('top'));

  document.querySelectorAll('.swatch').forEach((sw) => {
    sw.addEventListener('click', () => {
      activeFilament = sw.dataset.mat;
      document.querySelectorAll('.swatch').forEach((s) => s.classList.toggle('is-active', s === sw));
      refreshMaterial();
    });
  });

  document.querySelectorAll('#filter-bar .chip-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('#filter-bar .chip-btn').forEach((b) => b.classList.toggle('is-active', b === btn));
      renderGallery(btn.dataset.filter);
    });
  });
}

// Boot
renderSidebarList();
renderGallery('all');
bindEvents();
updateInspectorUI(PIECES[0]);
studioFallbackImg.src = PIECES[0].preview;
initThree().then(() => {
  if (webglAvailable) {
    loadPieceSTL(activePiece);
  }
});
