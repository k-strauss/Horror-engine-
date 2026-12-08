import React, { useEffect, useRef, useState } from "react";
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { TransformControls } from "three/addons/controls/TransformControls.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";
import { EffectComposer } from "three/addons/postprocessing/EffectComposer.js";
import { RenderPass } from "three/addons/postprocessing/RenderPass.js";
import { UnrealBloomPass } from "three/addons/postprocessing/UnrealBloomPass.js";
import { ShaderPass } from "three/addons/postprocessing/ShaderPass.js";
import {
  CameraPreset,
  EditorSettings,
  findObjectById,
  GameObjectData,
  getComponent,
  iterSceneObjects,
  MeshDescriptor,
  ParticleStyle,
  PlaybackMode,
  Quat,
  SceneData,
  TransformData,
  Vec3,
  ViewportViewMode,
} from "../engine/types";
import { PhysicsSystem } from "../engine/physics";
import { FPSHudSnapshot, MonsterAISystem, PlayerFPSRuntime } from "../engine/gameplay";
import { ProceduralAudioEngine } from "../engine/audio";

const VignetteGrainShader = {
  uniforms: {
    tDiffuse: { value: null },
    uTime: { value: 0 },
    uVignette: { value: 0.32 },
    uGrain: { value: 0.035 },
    uEnabled: { value: 1.0 },
  },
  vertexShader: `
    varying vec2 vUv;
    void main() {
      vUv = uv;
      gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
    }
  `,
  fragmentShader: `
    uniform sampler2D tDiffuse;
    uniform float uTime;
    uniform float uVignette;
    uniform float uGrain;
    uniform float uEnabled;
    varying vec2 vUv;

    float rand(vec2 co) {
      return fract(sin(dot(co.xy, vec2(12.9898, 78.233))) * 43758.5453);
    }

    void main() {
      vec4 tex = texture2D(tDiffuse, vUv);
      if (uEnabled < 0.5) {
        gl_FragColor = tex;
        return;
      }
      vec2 centered = vUv - 0.5;
      float dist = dot(centered, centered) * 2.4;
      float vig = clamp(1.0 - dist * uVignette, 0.0, 1.0);
      float noise = (rand(vUv * 420.0 + fract(uTime * 13.7)) - 0.5) * uGrain;
      vec3 col = tex.rgb * vig + noise;
      gl_FragColor = vec4(max(col, vec3(0.0)), tex.a);
    }
  `,
};

function detectSoftwareWebGL(): boolean {
  try {
    const canvas = document.createElement("canvas");
    const gl = canvas.getContext("webgl2") || canvas.getContext("webgl");
    if (!gl) return true;
    const ext = gl.getExtension("WEBGL_debug_renderer_info");
    const param = ext ? ext.UNMASKED_RENDERER_WEBGL : gl.RENDERER;
    const gpu = String(gl.getParameter(param));
    gl.getExtension("WEBGL_lose_context")?.loseContext();
    return /SwiftShader|llvmpipe|softpipe|Software|Basic Render/i.test(gpu);
  } catch {
    return true;
  }
}

function createProceduralEnvTexture(): THREE.CanvasTexture {
  const canvas = document.createElement("canvas");
  canvas.width = 512;
  canvas.height = 256;
  const ctx = canvas.getContext("2d")!;
  const grad = ctx.createLinearGradient(0, 0, 0, 256);
  grad.addColorStop(0.0, "#05070e");
  grad.addColorStop(0.45, "#0d1322");
  grad.addColorStop(0.55, "#151a24");
  grad.addColorStop(1.0, "#040508");
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, 512, 256);

  // Subtle moonlight / eerie horizon glow
  const moon = ctx.createRadialGradient(360, 75, 2, 360, 75, 58);
  moon.addColorStop(0, "rgba(170, 200, 255, 0.5)");
  moon.addColorStop(0.35, "rgba(80, 110, 165, 0.16)");
  moon.addColorStop(1, "rgba(0, 0, 0, 0)");
  ctx.fillStyle = moon;
  ctx.fillRect(0, 0, 512, 256);

  const tex = new THREE.CanvasTexture(canvas);
  tex.mapping = THREE.EquirectangularReflectionMapping;
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function createParticleSprite(): THREE.CanvasTexture {
  const canvas = document.createElement("canvas");
  canvas.width = 64;
  canvas.height = 64;
  const ctx = canvas.getContext("2d")!;
  const grad = ctx.createRadialGradient(32, 32, 2, 32, 32, 30);
  grad.addColorStop(0, "rgba(255,255,255,1)");
  grad.addColorStop(0.4, "rgba(255,255,255,0.6)");
  grad.addColorStop(1, "rgba(255,255,255,0)");
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, 64, 64);
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function createProceduralSurfaceTexture(seedText: string, maxAnisotropy: number): THREE.CanvasTexture {
  const canvas = document.createElement("canvas");
  canvas.width = 256;
  canvas.height = 256;
  const ctx = canvas.getContext("2d")!;
  ctx.fillStyle = "#c8cdd4";
  ctx.fillRect(0, 0, 256, 256);
  let hash = 0;
  for (let i = 0; i < seedText.length; i++) hash = (hash * 31 + seedText.charCodeAt(i)) | 0;
  const lower = seedText.toLowerCase();

  if (lower.includes("bois") || lower.includes("wood") || lower.includes("porte")) {
    ctx.fillStyle = "#9b7252";
    ctx.fillRect(0, 0, 256, 256);
    for (let y = 0; y < 256; y += 6) {
      ctx.fillStyle = y % 12 === 0 ? "rgba(60,35,18,0.28)" : "rgba(180,140,100,0.16)";
      ctx.fillRect(0, y, 256, 3);
    }
  } else {
    // Concrete / industrial lab tiles
    for (let i = 0; i < 600; i++) {
      hash = (hash * 1664525 + 1013904223) | 0;
      const x = Math.abs(hash) % 256;
      const y = Math.abs(hash >> 8) % 256;
      const v = 165 + (Math.abs(hash >> 16) % 55);
      ctx.fillStyle = `rgb(${v},${v},${v})`;
      ctx.fillRect(x, y, 3, 3);
    }
    ctx.strokeStyle = "rgba(70, 78, 90, 0.35)";
    ctx.lineWidth = 2;
    ctx.strokeRect(1, 1, 254, 254);
    ctx.strokeRect(128, 0, 1, 256);
    ctx.strokeRect(0, 128, 256, 1);
  }

  const tex = new THREE.CanvasTexture(canvas);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = maxAnisotropy;
  return tex;
}

function buildGeometry(mesh: MeshDescriptor): THREE.BufferGeometry {
  if (mesh.kind === "sphere") {
    return new THREE.SphereGeometry(mesh.radius ?? 0.5, mesh.segments ?? 24, mesh.rings ?? 16);
  }
  if (mesh.kind === "cylinder") {
    return new THREE.CylinderGeometry(
      mesh.radius ?? 0.5,
      mesh.radius ?? 0.5,
      mesh.height ?? 1.0,
      mesh.segments ?? 24,
    );
  }
  if (mesh.kind === "plane") {
    const s = mesh.size ?? 8.0;
    const geo = new THREE.PlaneGeometry(s, s);
    geo.rotateX(-Math.PI / 2);
    return geo;
  }
  if (mesh.kind === "custom" && mesh.custom && mesh.custom.positions.length >= 3) {
    const geo = new THREE.BufferGeometry();
    const posArr = new Float32Array(mesh.custom.positions.length * 3);
    mesh.custom.positions.forEach((p, idx) => {
      posArr[idx * 3] = p[0];
      posArr[idx * 3 + 1] = p[1];
      posArr[idx * 3 + 2] = p[2];
    });
    geo.setAttribute("position", new THREE.BufferAttribute(posArr, 3));
    if (mesh.custom.indices.length > 0) geo.setIndex(mesh.custom.indices);
    if (mesh.custom.normals.length === mesh.custom.positions.length) {
      const normArr = new Float32Array(mesh.custom.normals.length * 3);
      mesh.custom.normals.forEach((n, idx) => {
        normArr[idx * 3] = n[0];
        normArr[idx * 3 + 1] = n[1];
        normArr[idx * 3 + 2] = n[2];
      });
      geo.setAttribute("normal", new THREE.BufferAttribute(normArr, 3));
    } else {
      geo.computeVertexNormals();
    }
    return geo;
  }
  const s = mesh.size ?? 1.0;
  return new THREE.BoxGeometry(s, s, s);
}

interface Viewport3DProps {
  scene: SceneData;
  sceneRevision: number;
  selectedIds: string[];
  primarySelectedId: string | null;
  settings: EditorSettings;
  playbackMode: PlaybackMode;
  simulationPaused: boolean;
  stepTrigger: number;
  viewMode: ViewportViewMode;
  cameraPreset: CameraPreset;
  cameraPresetTick: number;
  focusTrigger: number;
  physics: PhysicsSystem;
  aiSystem: MonsterAISystem;
  audioEngine: ProceduralAudioEngine;
  customPanoramaUrl: string | null;
  onSelect: (id: string | null, additive: boolean) => void;
  onObjectTransformChanged: (id: string, pos: Vec3, rot: Quat, scale: Vec3) => void;
  onTransformDragCommitted: (id: string, before: TransformData, after: TransformData) => void;
  onSceneTickSync: () => void;
  onHudUpdate: (hud: FPSHudSnapshot) => void;
  onMetricsUpdate?: (metrics: { fps: number; frameMs: number }) => void;
  onExitPlayMode: () => void;
  onDeleteSelected: () => void;
  onChangeMode: (mode: EditorSettings["mode"]) => void;
  onChangeAxis: (axis: EditorSettings["axis"]) => void;
  onFocusRequested?: () => void;
}

export const Viewport3D: React.FC<Viewport3DProps> = ({
  scene,
  sceneRevision,
  selectedIds,
  primarySelectedId,
  settings,
  playbackMode,
  simulationPaused,
  stepTrigger,
  viewMode,
  cameraPreset,
  cameraPresetTick,
  focusTrigger,
  physics,
  aiSystem,
  audioEngine,
  customPanoramaUrl,
  onSelect,
  onObjectTransformChanged,
  onTransformDragCommitted,
  onSceneTickSync,
  onHudUpdate,
  onMetricsUpdate,
  onExitPlayMode,
  onDeleteSelected,
  onChangeMode,
  onChangeAxis,
  onFocusRequested,
}) => {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const [contextLost, setContextLost] = useState(false);

  // Refs to keep Three.js loop independent of React re-renders
  const sceneRef = useRef(scene);
  sceneRef.current = scene;
  const selectedIdsRef = useRef(selectedIds);
  selectedIdsRef.current = selectedIds;
  const primaryIdRef = useRef(primarySelectedId);
  primaryIdRef.current = primarySelectedId;
  const settingsRef = useRef(settings);
  settingsRef.current = settings;
  const playbackModeRef = useRef<PlaybackMode>(playbackMode);
  playbackModeRef.current = playbackMode;
  const simPausedRef = useRef(simulationPaused);
  simPausedRef.current = simulationPaused;
  const pendingStepRef = useRef(0);
  const viewModeRef = useRef<ViewportViewMode>(viewMode);
  viewModeRef.current = viewMode;

  const callbacksRef = useRef({
    onSelect,
    onObjectTransformChanged,
    onTransformDragCommitted,
    onSceneTickSync,
    onHudUpdate,
    onMetricsUpdate,
    onExitPlayMode,
    onDeleteSelected,
    onChangeMode,
    onChangeAxis,
    onFocusRequested,
  });
  callbacksRef.current = {
    onSelect,
    onObjectTransformChanged,
    onTransformDragCommitted,
    onSceneTickSync,
    onHudUpdate,
    onMetricsUpdate,
    onExitPlayMode,
    onDeleteSelected,
    onChangeMode,
    onChangeAxis,
    onFocusRequested,
  };

  const fpsRuntimeRef = useRef(new PlayerFPSRuntime());
  const keysRef = useRef(new Set<string>());
  const syncTriggerRef = useRef<(() => void) | null>(null);
  const envReloadTriggerRef = useRef<((url: string | null) => void) | null>(null);
  const enterPlayTriggerRef = useRef<((entering: boolean) => void) | null>(null);
  const cameraPresetTriggerRef = useRef<((preset: CameraPreset) => void) | null>(null);
  const focusTriggerRef = useRef<(() => void) | null>(null);

  useEffect(() => {
    const mount = containerRef.current;
    if (!mount) return;

    const isSoftwareGl = detectSoftwareWebGL();
    const renderer = new THREE.WebGLRenderer({
      antialias: !isSoftwareGl,
      powerPreference: "high-performance",
    });
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.1;
    renderer.setPixelRatio(isSoftwareGl ? 1 : Math.min(window.devicePixelRatio, 2));
    renderer.shadowMap.enabled = !isSoftwareGl;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    renderer.setSize(mount.clientWidth || 1280, mount.clientHeight || 720);
    mount.appendChild(renderer.domElement);

    const onContextLost = (ev: Event) => {
      ev.preventDefault();
      setContextLost(true);
    };
    const onContextRestored = () => {
      setContextLost(false);
    };
    renderer.domElement.addEventListener("webglcontextlost", onContextLost);
    renderer.domElement.addEventListener("webglcontextrestored", onContextRestored);

    const threeScene = new THREE.Scene();
    const defaultBg = new THREE.Color(0.035, 0.045, 0.065);
    threeScene.background = defaultBg;

    // Studio / Horror PMREM environment
    const pmremGenerator = new THREE.PMREMGenerator(renderer);
    pmremGenerator.compileEquirectangularShader();
    const roomEnvTexture = pmremGenerator.fromScene(new RoomEnvironment(), 0.04).texture;
    const proceduralEquirect = createProceduralEnvTexture();
    let currentCustomEquirect: THREE.Texture | null = null;
    let currentCustomPmrem: THREE.Texture | null = null;

    threeScene.environment = roomEnvTexture;
    threeScene.environmentIntensity = settingsRef.current.environmentIntensity;

    // Fallback hemisphere light so shadows aren't pitch black
    const hemiFill = new THREE.HemisphereLight(0x4a5d82, 0x101218, 0.35);
    threeScene.add(hemiFill);

    const editorCamera = new THREE.PerspectiveCamera(
      60,
      Math.max(1, mount.clientWidth) / Math.max(1, mount.clientHeight),
      0.1,
      1000,
    );
    editorCamera.position.set(0, 4.5, 10.5);

    const fpsCamera = new THREE.PerspectiveCamera(
      75,
      Math.max(1, mount.clientWidth) / Math.max(1, mount.clientHeight),
      0.1,
      1000,
    );

    const orbit = new OrbitControls(editorCamera, renderer.domElement);
    orbit.enableDamping = !isSoftwareGl;
    orbit.dampingFactor = 0.08;
    orbit.target.set(0, 0.6, 0);
    orbit.mouseButtons = {
      LEFT: null as unknown as THREE.MOUSE,
      MIDDLE: THREE.MOUSE.ROTATE,
      RIGHT: THREE.MOUSE.ROTATE,
    };

    const transformControls = new TransformControls(editorCamera, renderer.domElement);
    const gizmoRoot = transformControls.getHelper();
    threeScene.add(gizmoRoot);

    let dragSnapshot: { id: string; before: TransformData } | null = null;
    transformControls.addEventListener("dragging-changed", (event) => {
      orbit.enabled = !event.value;
      const attached = transformControls.object;
      const id = attached?.userData.gameObjectId as string | undefined;
      if (event.value && id) {
        const found = findObjectById(sceneRef.current, id);
        if (found) {
          dragSnapshot = {
            id,
            before: {
              position: [...found.obj.transform.position],
              rotation: [...found.obj.transform.rotation],
              scale: [...found.obj.transform.scale],
            },
          };
        }
      } else if (!event.value && dragSnapshot && attached) {
        const after: TransformData = {
          position: [attached.position.x, attached.position.y, attached.position.z],
          rotation: [attached.quaternion.x, attached.quaternion.y, attached.quaternion.z, attached.quaternion.w],
          scale: [attached.scale.x, attached.scale.y, attached.scale.z],
        };
        callbacksRef.current.onTransformDragCommitted(dragSnapshot.id, dragSnapshot.before, after);
        dragSnapshot = null;
      }
    });

    const grid = new THREE.GridHelper(40, 40, 0x3b4860, 0x1e2533);
    grid.position.y = -0.795;
    (grid.material as THREE.Material).transparent = true;
    (grid.material as THREE.Material).opacity = 0.65;
    threeScene.add(grid);

    // Post-processing (GPU path)
    let composer: EffectComposer | null = null;
    let bloomPass: UnrealBloomPass | null = null;
    let vignettePass: ShaderPass | null = null;
    let renderPass: RenderPass | null = null;
    if (!isSoftwareGl) {
      composer = new EffectComposer(renderer);
      renderPass = new RenderPass(threeScene, editorCamera);
      composer.addPass(renderPass);
      bloomPass = new UnrealBloomPass(
        new THREE.Vector2(mount.clientWidth || 1280, mount.clientHeight || 720),
        settingsRef.current.bloomIntensity * 0.45,
        0.4,
        0.82,
      );
      composer.addPass(bloomPass);
      vignettePass = new ShaderPass(VignetteGrainShader);
      composer.addPass(vignettePass);
    }

    // Ambient Particle System
    const MAX_PARTICLES = 1000;
    const particleGeo = new THREE.BufferGeometry();
    const particlePositions = new Float32Array(MAX_PARTICLES * 3);
    const particleVelocities = new Float32Array(MAX_PARTICLES * 3);
    const particleAges = new Float32Array(MAX_PARTICLES);
    const particleLifetimes = new Float32Array(MAX_PARTICLES);
    let lastParticleStyle: ParticleStyle = settingsRef.current.particleStyle;

    const respawnParticle = (i: number, camPos: THREE.Vector3, style: ParticleStyle) => {
      particlePositions[i * 3] = camPos.x + (Math.random() - 0.5) * 18;
      particlePositions[i * 3 + 1] = camPos.y + (Math.random() - 0.5) * 9;
      particlePositions[i * 3 + 2] = camPos.z + (Math.random() - 0.5) * 18;
      particleAges[i] = Math.random() * 2;
      if (style === "Fumée") {
        particleVelocities[i * 3] = (Math.random() - 0.5) * 0.24;
        particleVelocities[i * 3 + 1] = 0.18 + Math.random() * 0.37;
        particleVelocities[i * 3 + 2] = (Math.random() - 0.5) * 0.24;
        particleLifetimes[i] = 5 + Math.random() * 5;
      } else if (style === "Braises") {
        particleVelocities[i * 3] = (Math.random() - 0.5) * 0.36;
        particleVelocities[i * 3 + 1] = 0.25 + Math.random() * 0.55;
        particleVelocities[i * 3 + 2] = (Math.random() - 0.5) * 0.36;
        particleLifetimes[i] = 1.5 + Math.random() * 2.5;
      } else {
        particleVelocities[i * 3] = (Math.random() - 0.5) * 0.28;
        particleVelocities[i * 3 + 1] = -0.08 + Math.random() * 0.2;
        particleVelocities[i * 3 + 2] = (Math.random() - 0.5) * 0.28;
        particleLifetimes[i] = 4 + Math.random() * 5;
      }
    };
    for (let i = 0; i < MAX_PARTICLES; i++) {
      respawnParticle(i, editorCamera.position, lastParticleStyle);
    }
    particleGeo.setAttribute("position", new THREE.BufferAttribute(particlePositions, 3));
    const particleSprite = createParticleSprite();
    const particleMat = new THREE.PointsMaterial({
      size: 0.14,
      map: particleSprite,
      transparent: true,
      opacity: 0.55,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
      color: 0xb8c8d8,
    });
    const particlePoints = new THREE.Points(particleGeo, particleMat);
    particlePoints.frustumCulled = false;
    threeScene.add(particlePoints);

    // Map GameObject ID -> Three.Object3D
    const objectMap = new Map<string, THREE.Object3D>();
    const outlineMap = new Map<string, THREE.LineSegments>();
    const textureCache = new Map<string, THREE.Texture>();
    const sceneContentRoot = new THREE.Group();
    threeScene.add(sceneContentRoot);

    const maxAniso = renderer.capabilities.getMaxAnisotropy();

    const syncTransformToData = () => {
      const attached = transformControls.object;
      if (!attached) return;
      const id = attached.userData.gameObjectId as string | undefined;
      if (!id) return;
      callbacksRef.current.onObjectTransformChanged(
        id,
        [attached.position.x, attached.position.y, attached.position.z],
        [attached.quaternion.x, attached.quaternion.y, attached.quaternion.z, attached.quaternion.w],
        [attached.scale.x, attached.scale.y, attached.scale.z],
      );
    };
    transformControls.addEventListener("objectChange", syncTransformToData);

    const rebuildSceneObjects = () => {
      // Detach transform controls before clearing
      transformControls.detach();

      // Dispose old geometries & materials
      sceneContentRoot.traverse((child) => {
        if ((child as THREE.Mesh).isMesh) {
          const m = child as THREE.Mesh;
          m.geometry.dispose();
          if (Array.isArray(m.material)) m.material.forEach((mat) => mat.dispose());
          else m.material.dispose();
        } else if ((child as THREE.LineSegments).isLineSegments) {
          const l = child as THREE.LineSegments;
          l.geometry.dispose();
          if (Array.isArray(l.material)) l.material.forEach((mat) => mat.dispose());
          else l.material.dispose();
        }
      });
      sceneContentRoot.clear();
      objectMap.clear();
      outlineMap.clear();

      let pointShadowCount = 0;

      const buildNode = (data: GameObjectData): THREE.Object3D => {
        const group = new THREE.Group();
        group.name = data.name;
        group.userData.gameObjectId = data.id;
        group.visible = data.active;
        group.position.set(...data.transform.position);
        group.quaternion.set(...data.transform.rotation);
        group.scale.set(...data.transform.scale);

        const meshComp = getComponent(data, "MeshComponent");
        if (meshComp && meshComp.enabled) {
          const geo = buildGeometry(meshComp.mesh);
          const matData = meshComp.material;
          let mapTex: THREE.Texture | null = null;
          if (matData.texturePath) {
            const key = `${matData.texturePath}|${matData.uvTiling[0]}|${matData.uvTiling[1]}`;
            if (!textureCache.has(key)) {
              const t = createProceduralSurfaceTexture(matData.texturePath, maxAniso);
              t.repeat.set(matData.uvTiling[0], matData.uvTiling[1]);
              textureCache.set(key, t);
            }
            mapTex = textureCache.get(key) ?? null;
          }

          const isWire = viewModeRef.current === "wireframe";
          const isUnlit = viewModeRef.current === "unlit";
          const mat = isUnlit
            ? new THREE.MeshBasicMaterial({
                color: new THREE.Color(matData.baseColor[0], matData.baseColor[1], matData.baseColor[2]),
                map: mapTex,
                wireframe: isWire,
                side: meshComp.mesh.kind === "plane" ? THREE.DoubleSide : THREE.FrontSide,
              })
            : new THREE.MeshStandardMaterial({
                color: new THREE.Color(matData.baseColor[0], matData.baseColor[1], matData.baseColor[2]),
                metalness: matData.metallic,
                roughness: matData.roughness,
                emissive: new THREE.Color(matData.emissive[0], matData.emissive[1], matData.emissive[2]),
                map: mapTex,
                wireframe: isWire,
                side: meshComp.mesh.kind === "plane" ? THREE.DoubleSide : THREE.FrontSide,
              });
          const mesh = new THREE.Mesh(geo, mat);
          mesh.userData.gameObjectId = data.id;
          mesh.castShadow = meshComp.mesh.kind !== "plane";
          mesh.receiveShadow = true;
          group.add(mesh);

          // Wireframe selection outline
          const edges = new THREE.EdgesGeometry(geo);
          const lineMat = new THREE.LineBasicMaterial({ color: 0xffc42e, depthTest: true });
          const outline = new THREE.LineSegments(edges, lineMat);
          outline.visible = false;
          outline.scale.setScalar(1.005);
          mesh.add(outline);
          outlineMap.set(data.id, outline);
        }

        // Collider visualization overlay when viewMode === 'colliders'
        const colComp = getComponent(data, "BoxColliderComponent");
        if (colComp && colComp.enabled && viewModeRef.current === "colliders") {
          const boxGeo = new THREE.BoxGeometry(colComp.size[0], colComp.size[1], colComp.size[2]);
          const boxEdges = new THREE.EdgesGeometry(boxGeo);
          boxGeo.dispose();
          const colLine = new THREE.LineSegments(
            boxEdges,
            new THREE.LineBasicMaterial({ color: colComp.isTrigger ? 0x38bdf8 : 0x22c55e }),
          );
          colLine.position.set(...colComp.offset);
          group.add(colLine);
        }

        const dirComp = getComponent(data, "DirectionalLightComponent");
        if (dirComp && dirComp.enabled) {
          const light = new THREE.DirectionalLight(
            new THREE.Color(...dirComp.color),
            dirComp.intensity,
          );
          light.castShadow = !isSoftwareGl && settingsRef.current.shadowsEnabled;
          light.shadow.mapSize.set(2048, 2048);
          light.shadow.camera.near = 0.5;
          light.shadow.camera.far = 60;
          const d = 16;
          light.shadow.camera.left = -d;
          light.shadow.camera.right = d;
          light.shadow.camera.top = d;
          light.shadow.camera.bottom = -d;
          light.shadow.bias = -0.0005;
          light.shadow.normalBias = 0.02;
          const dir = new THREE.Vector3(...dirComp.direction).normalize();
          light.position.copy(dir.clone().multiplyScalar(-18));
          light.target.position.set(0, 0, 0);
          group.add(light);
          group.add(light.target);
        }

        const ptComp = getComponent(data, "PointLightComponent");
        if (ptComp && ptComp.enabled) {
          const light = new THREE.PointLight(
            new THREE.Color(...ptComp.color),
            ptComp.intensity * 2.2,
            ptComp.range,
            1.6,
          );
          if (!isSoftwareGl && settingsRef.current.shadowsEnabled && settingsRef.current.pointShadowsEnabled && pointShadowCount === 0) {
            light.castShadow = true;
            light.shadow.mapSize.set(1024, 1024);
            light.shadow.bias = -0.004;
            pointShadowCount++;
          }
          group.add(light);

          // Small editor bulb indicator if no MeshComponent
          if (!meshComp && data.children.length === 0) {
            const bulb = new THREE.Mesh(
              new THREE.SphereGeometry(0.16, 12, 8),
              new THREE.MeshBasicMaterial({ color: new THREE.Color(...ptComp.color) }),
            );
            bulb.userData.gameObjectId = data.id;
            bulb.userData.isEditorHelper = true;
            group.add(bulb);
          }
        }

        objectMap.set(data.id, group);
        for (const child of data.children) {
          group.add(buildNode(child));
        }
        return group;
      };

      for (const root of sceneRef.current.objects) {
        sceneContentRoot.add(buildNode(root));
      }

      updateSelectionVisuals();
    };

    const updateSelectionVisuals = () => {
      const selSet = new Set(selectedIdsRef.current);
      const primaryId = primaryIdRef.current;
      const isFpsPlay = playbackModeRef.current === "play";

      for (const [id, outline] of outlineMap.entries()) {
        const isDirect = selSet.has(id);
        outline.visible = !isFpsPlay && isDirect;
        if (isDirect) {
          const mat = outline.material as THREE.LineBasicMaterial;
          mat.color.setHex(id === primaryId ? 0xffc42e : 0x38bdf8);
        }
      }

      if (isFpsPlay || !primaryId) {
        transformControls.detach();
      } else {
        const targetObj = objectMap.get(primaryId);
        if (targetObj) {
          transformControls.attach(targetObj);
        } else {
          transformControls.detach();
        }
      }
    };

    const syncTransformsOnly = () => {
      for (const obj of iterSceneObjects(sceneRef.current)) {
        const node = objectMap.get(obj.id);
        if (!node) continue;
        node.visible = obj.active;
        if (transformControls.dragging && transformControls.object === node) continue;
        node.position.set(...obj.transform.position);
        node.quaternion.set(...obj.transform.rotation);
        node.scale.set(...obj.transform.scale);
      }
    };

    syncTriggerRef.current = () => {
      rebuildSceneObjects();
    };

    cameraPresetTriggerRef.current = (preset: CameraPreset) => {
      const target = orbit.target.clone();
      const dist = Math.max(4, editorCamera.position.distanceTo(target));
      if (preset === "top") {
        editorCamera.position.set(target.x, target.y + dist, target.z + 0.01);
      } else if (preset === "front") {
        editorCamera.position.set(target.x, target.y + 0.4, target.z + dist);
      } else if (preset === "right") {
        editorCamera.position.set(target.x + dist, target.y + 0.4, target.z);
      } else {
        editorCamera.position.set(target.x + 0, target.y + 4.5, target.z + 10.5);
      }
      editorCamera.lookAt(target);
      orbit.update();
    };

    focusTriggerRef.current = () => {
      const targetId = primaryIdRef.current;
      const obj3d = targetId ? objectMap.get(targetId) : null;
      if (obj3d) {
        const worldPos = new THREE.Vector3();
        obj3d.getWorldPosition(worldPos);
        const dir = editorCamera.position.clone().sub(orbit.target);
        if (dir.lengthSq() < 1e-4) dir.set(0, 3, 6);
        dir.normalize().multiplyScalar(5.5);
        orbit.target.copy(worldPos);
        editorCamera.position.copy(worldPos).add(dir);
      } else {
        orbit.target.set(0, 0.6, 0);
        editorCamera.position.set(0, 4.5, 10.5);
      }
      orbit.update();
    };

    envReloadTriggerRef.current = (url: string | null) => {
      if (currentCustomEquirect) {
        currentCustomEquirect.dispose();
        currentCustomEquirect = null;
      }
      if (currentCustomPmrem) {
        currentCustomPmrem.dispose();
        currentCustomPmrem = null;
      }
      if (!url) return;
      const loader = new THREE.TextureLoader();
      loader.load(url, (tex) => {
        tex.mapping = THREE.EquirectangularReflectionMapping;
        tex.colorSpace = THREE.SRGBColorSpace;
        currentCustomEquirect = tex;
        currentCustomPmrem = pmremGenerator.fromEquirectangular(tex).texture;
      });
    };

    enterPlayTriggerRef.current = (entering: boolean) => {
      if (entering) {
        const player = iterSceneObjects(sceneRef.current).find(
          (o) => o.active && getComponent(o, "PlayerControllerComponent")?.enabled,
        );
        const pc = player ? getComponent(player, "PlayerControllerComponent") : undefined;
        if (player && pc) {
          fpsRuntimeRef.current.resetFromPlayer(player, pc);
          fpsCamera.fov = pc.fieldOfView;
          fpsCamera.updateProjectionMatrix();
        }
        transformControls.detach();
        if (renderPass) renderPass.camera = fpsCamera;
        renderer.domElement.requestPointerLock?.();
      } else {
        if (document.pointerLockElement === renderer.domElement) {
          document.exitPointerLock?.();
        }
        if (renderPass) renderPass.camera = editorCamera;
        updateSelectionVisuals();
      }
    };

    rebuildSceneObjects();

    // Pointer & Keyboard events
    const raycaster = new THREE.Raycaster();
    const pointer = new THREE.Vector2();
    let pointerDownPos = { x: 0, y: 0 };
    let isDraggingLookFallback = false;

    const onPointerDown = (e: PointerEvent) => {
      if (playbackModeRef.current === "play") {
        if (document.pointerLockElement !== renderer.domElement) {
          renderer.domElement.requestPointerLock?.();
        }
        isDraggingLookFallback = true;
        return;
      }
      pointerDownPos = { x: e.clientX, y: e.clientY };
    };

    const onPointerUp = (e: PointerEvent) => {
      isDraggingLookFallback = false;
      if (playbackModeRef.current === "play" || e.button !== 0) return;
      const dist = Math.hypot(e.clientX - pointerDownPos.x, e.clientY - pointerDownPos.y);
      if (dist > 5 || transformControls.dragging) return;

      const rect = renderer.domElement.getBoundingClientRect();
      pointer.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
      pointer.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
      raycaster.setFromCamera(pointer, editorCamera);
      const hits = raycaster.intersectObjects(sceneContentRoot.children, true);
      const hitMesh = hits.find((h) => h.object.userData?.gameObjectId);
      const pickedId = (hitMesh?.object.userData.gameObjectId as string | undefined) ?? null;
      callbacksRef.current.onSelect(pickedId, e.ctrlKey || e.metaKey);
    };

    const onPointerMove = (e: PointerEvent) => {
      if (playbackModeRef.current !== "play") return;
      const locked = document.pointerLockElement === renderer.domElement;
      if (!locked && !isDraggingLookFallback) return;
      const player = iterSceneObjects(sceneRef.current).find(
        (o) => o.active && getComponent(o, "PlayerControllerComponent")?.enabled,
      );
      const pc = player ? getComponent(player, "PlayerControllerComponent") : undefined;
      const sens = pc ? pc.mouseSensitivity : 0.0025;
      fpsRuntimeRef.current.rotate(e.movementX, e.movementY, sens);
    };

    const onKeyDown = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement | null;
      if (target && (target.tagName === "INPUT" || target.tagName === "TEXTAREA" || target.tagName === "SELECT")) {
        return;
      }
      keysRef.current.add(e.code);

      if (playbackModeRef.current === "play") {
        if (e.code === "Escape") {
          callbacksRef.current.onExitPlayMode();
        } else if (e.code === "Space") {
          e.preventDefault();
          fpsRuntimeRef.current.requestJump();
        } else if (e.code === "KeyE") {
          const player = iterSceneObjects(sceneRef.current).find(
            (o) => o.active && getComponent(o, "PlayerControllerComponent")?.enabled,
          );
          const pc = player ? getComponent(player, "PlayerControllerComponent") : undefined;
          if (player && pc) {
            const res = fpsRuntimeRef.current.interact(sceneRef.current, physics, player, pc);
            if (res.sound !== "none") {
              audioEngine.playSfx(res.sound);
            }
          }
        }
        return;
      }

      if (e.ctrlKey || e.metaKey) return;

      // Editor viewport shortcuts
      if (e.code === "KeyF") {
        e.preventDefault();
        focusTriggerRef.current?.();
        callbacksRef.current.onFocusRequested?.();
        return;
      }
      if (e.code === "Delete" || e.code === "Backspace") {
        callbacksRef.current.onDeleteSelected();
        return;
      }
      if (primaryIdRef.current) {
        if (e.code === "KeyW") callbacksRef.current.onChangeMode("Déplacer");
        else if (e.code === "KeyE") callbacksRef.current.onChangeMode("Tourner");
        else if (e.code === "KeyR") callbacksRef.current.onChangeMode("Échelle");
        else if (e.code === "KeyX") callbacksRef.current.onChangeAxis("X");
        else if (e.code === "KeyY") callbacksRef.current.onChangeAxis("Y");
        else if (e.code === "KeyZ") callbacksRef.current.onChangeAxis("Z");
        else if (e.code === "KeyT") callbacksRef.current.onChangeAxis("XYZ");
      }
    };

    const onKeyUp = (e: KeyboardEvent) => {
      keysRef.current.delete(e.code);
    };

    renderer.domElement.addEventListener("pointerdown", onPointerDown);
    window.addEventListener("pointerup", onPointerUp);
    window.addEventListener("pointermove", onPointerMove);
    window.addEventListener("keydown", onKeyDown);
    window.addEventListener("keyup", onKeyUp);

    const resizeObserver = new ResizeObserver(() => {
      const w = Math.max(1, mount.clientWidth);
      const h = Math.max(1, mount.clientHeight);
      editorCamera.aspect = w / h;
      editorCamera.updateProjectionMatrix();
      fpsCamera.aspect = w / h;
      fpsCamera.updateProjectionMatrix();
      renderer.setSize(w, h);
      if (composer) composer.setSize(w, h);
      if (bloomPass) bloomPass.resolution.set(w, h);
    });
    resizeObserver.observe(mount);

    // Main Render & Simulation Loop
    const clock = new THREE.Clock();
    let frameId = 0;
    let disposed = false;
    let hudAccumulator = 0;
    let tickAccumulator = 0;
    const _fwd = new THREE.Vector3();
    const _right = new THREE.Vector3();

    const afterDraw = (cb: () => void) => {
      const gl = renderer.getContext() as WebGL2RenderingContext;
      if (!gl || typeof gl.fenceSync !== "function") {
        frameId = window.setTimeout(cb, 80);
        return;
      }
      const sync = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0);
      gl.flush();
      const poll = () => {
        if (disposed) return;
        const state = sync && gl.getSyncParameter(sync, gl.SYNC_STATUS);
        if (state === gl.UNSIGNALED) {
          frameId = window.setTimeout(poll, 5);
        } else {
          if (sync) gl.deleteSync(sync);
          frameId = window.setTimeout(cb, 80);
        }
      };
      frameId = window.setTimeout(poll, 5);
    };

    let metricsAccumulator = 0;
    let metricsFrames = 0;

    const tick = () => {
      if (disposed) return;
      const dt = Math.min(clock.getDelta(), 0.1);
      const elapsed = clock.elapsedTime;
      const st = settingsRef.current;
      const isFpsPlay = playbackModeRef.current === "play";
      const isSimulate = playbackModeRef.current === "simulate";

      metricsAccumulator += dt;
      metricsFrames += 1;
      if (metricsAccumulator >= 0.5) {
        const fps = metricsFrames / metricsAccumulator;
        const frameMs = (metricsAccumulator / metricsFrames) * 1000;
        callbacksRef.current.onMetricsUpdate?.({ fps, frameMs });
        metricsAccumulator = 0;
        metricsFrames = 0;
      }

      // Apply environment, skybox, fog, shadows
      renderer.shadowMap.enabled = !isSoftwareGl && st.shadowsEnabled;
      const activeEnvPmrem = currentCustomPmrem ?? roomEnvTexture;
      threeScene.environment = st.environmentEnabled ? activeEnvPmrem : null;
      threeScene.environmentIntensity = st.environmentEnabled ? st.environmentIntensity : 0.0;

      const fogCol = new THREE.Color(st.fogColor[0], st.fogColor[1], st.fogColor[2]);
      if (st.skyboxEnabled) {
        threeScene.background = currentCustomEquirect ?? proceduralEquirect;
        threeScene.backgroundIntensity = Math.max(0.25, st.environmentIntensity * 1.4);
      } else {
        threeScene.background = fogCol;
      }

      if (st.fogEnabled) {
        if (st.volumetricFogEnabled && st.volumetricFogDensity > 0) {
          threeScene.fog = new THREE.FogExp2(fogCol.getHex(), st.volumetricFogDensity * 0.45);
        } else {
          threeScene.fog = new THREE.Fog(fogCol.getHex(), st.fogStart, st.fogEnd);
        }
      } else {
        threeScene.fog = null;
      }

      // Sync TransformControls options
      const modeMap = {
        Déplacer: "translate",
        Tourner: "rotate",
        Échelle: "scale",
      } as const;
      transformControls.setMode(modeMap[st.mode]);
      transformControls.setSpace(st.coordinateSpace === "Local" || st.mode === "Échelle" ? "local" : "world");
      transformControls.showX = st.axis === "X" || st.axis === "XYZ";
      transformControls.showY = st.axis === "Y" || st.axis === "XYZ";
      transformControls.showZ = st.axis === "Z" || st.axis === "XYZ";
      transformControls.setTranslationSnap(st.snapEnabled ? st.snapTranslate : null);
      transformControls.setRotationSnap(st.snapEnabled ? (st.snapRotateDegrees * Math.PI) / 180 : null);
      transformControls.setScaleSnap(st.snapEnabled ? st.snapScale : null);
      gizmoRoot.visible = !isFpsPlay && Boolean(primaryIdRef.current);
      grid.visible = !isFpsPlay;

      // Update Particles
      particlePoints.visible = st.particlesEnabled && st.particleCount > 0;
      if (st.particlesEnabled && st.particleCount > 0) {
        if (st.particleStyle !== lastParticleStyle) {
          lastParticleStyle = st.particleStyle;
          for (let i = 0; i < MAX_PARTICLES; i++) respawnParticle(i, editorCamera.position, lastParticleStyle);
        }
        if (st.particleStyle === "Braises") {
          particleMat.color.setRGB(1.0, 0.35, 0.08);
          particleMat.size = 0.16;
          particleMat.opacity = 0.85;
        } else if (st.particleStyle === "Fumée") {
          particleMat.color.setRGB(0.48, 0.52, 0.58);
          particleMat.size = 0.42;
          particleMat.opacity = 0.25;
        } else {
          particleMat.color.setRGB(0.72, 0.78, 0.84);
          particleMat.size = 0.12;
          particleMat.opacity = 0.48;
        }
        const activeCam = isFpsPlay ? fpsCamera : editorCamera;
        const count = Math.min(MAX_PARTICLES, st.particleCount);
        particleGeo.setDrawRange(0, count);
        for (let i = 0; i < count; i++) {
          particleAges[i] += dt;
          if (particleAges[i] >= particleLifetimes[i]) {
            respawnParticle(i, activeCam.position, lastParticleStyle);
          } else {
            particlePositions[i * 3] += particleVelocities[i * 3] * dt;
            particlePositions[i * 3 + 1] += particleVelocities[i * 3 + 1] * dt;
            particlePositions[i * 3 + 2] += particleVelocities[i * 3 + 2] * dt;
          }
        }
        particleGeo.attributes.position.needsUpdate = true;
      }

      // Simulation update
      const fixedStepDt = pendingStepRef.current > 0 ? 1 / 60 : 0;
      if (pendingStepRef.current > 0) pendingStepRef.current -= 1;
      const shouldStepRuntime = !simPausedRef.current || fixedStepDt > 0;
      const simDt = simPausedRef.current ? fixedStepDt : dt;

      if (isFpsPlay) {
        if (shouldStepRuntime && simDt > 0) {
          const { stepSound } = fpsRuntimeRef.current.update(
            sceneRef.current,
            physics,
            aiSystem,
            keysRef.current,
            simDt,
          );
          if (stepSound) audioEngine.playSfx("step");

          physics.update(sceneRef.current, simDt);
          aiSystem.update(sceneRef.current, physics, simDt, () => {
            audioEngine.playSfx("attack");
          });
          syncTransformsOnly();
        }

        const pos = fpsRuntimeRef.current.cameraPosition;
        const fwd = fpsRuntimeRef.current.getForward();
        fpsCamera.position.set(pos[0], pos[1], pos[2]);
        fpsCamera.lookAt(pos[0] + fwd[0], pos[1] + fwd[1], pos[2] + fwd[2]);

        const right = fpsRuntimeRef.current.getRight();
        audioEngine.updateSpatialSources(sceneRef.current, pos, right, true);

        hudAccumulator += dt;
        if (hudAccumulator >= 0.08) {
          hudAccumulator = 0;
          const player = iterSceneObjects(sceneRef.current).find(
            (o) => getComponent(o, "PlayerControllerComponent") !== undefined,
          );
          const health = player ? getComponent(player, "HealthComponent") : undefined;
          const inv = player ? getComponent(player, "InventoryComponent") : undefined;
          const monster = iterSceneObjects(sceneRef.current).find(
            (o) => o.active && getComponent(o, "MonsterAIComponent")?.enabled,
          );
          const ai = monster ? getComponent(monster, "MonsterAIComponent") : undefined;
          callbacksRef.current.onHudUpdate({
            prompt: fpsRuntimeRef.current.lastPrompt,
            lastInteraction: fpsRuntimeRef.current.lastInteraction,
            healthCurrent: health ? health.current : 100,
            healthMax: health ? health.maximum : 100,
            inventoryItems: inv ? Object.entries(inv.items).sort() : [],
            monsterState: ai ? ai.state : null,
            isDead: Boolean(health && health.current <= 0),
          });
          callbacksRef.current.onSceneTickSync();
        }
      } else {
        audioEngine.updateSpatialSources(sceneRef.current, [0, 0, 0], [1, 0, 0], false);

        // Editor WASD/QE camera movement when nothing is selected
        if (!primaryIdRef.current) {
          const keys = keysRef.current;
          const fwdInput = (keys.has("KeyW") || keys.has("KeyZ") ? 1 : 0) - (keys.has("KeyS") ? 1 : 0);
          const rightInput = (keys.has("KeyD") ? 1 : 0) - (keys.has("KeyA") || keys.has("KeyQ") ? 1 : 0);
          const upInput = (keys.has("KeyE") ? 1 : 0) - (keys.has("KeyQ") ? 1 : 0);
          if (fwdInput || rightInput || upInput) {
            editorCamera.getWorldDirection(_fwd);
            _fwd.y = 0;
            if (_fwd.lengthSq() > 1e-6) _fwd.normalize();
            _right.crossVectors(_fwd, editorCamera.up).normalize();
            const speed = 5.0 * dt;
            const deltaX = (_fwd.x * fwdInput + _right.x * rightInput) * speed;
            const deltaY = upInput * speed;
            const deltaZ = (_fwd.z * fwdInput + _right.z * rightInput) * speed;
            editorCamera.position.x += deltaX;
            editorCamera.position.y += deltaY;
            editorCamera.position.z += deltaZ;
            orbit.target.x += deltaX;
            orbit.target.y += deltaY;
            orbit.target.z += deltaZ;
          }
        }
        orbit.update();

        if (isSimulate && shouldStepRuntime && simDt > 0) {
          physics.update(sceneRef.current, simDt);
          aiSystem.update(sceneRef.current, physics, simDt, () => {
            audioEngine.playSfx("attack");
          });
          syncTransformsOnly();
          tickAccumulator += dt;
          if (tickAccumulator >= 0.15) {
            tickAccumulator = 0;
            callbacksRef.current.onSceneTickSync();
          }
        } else if (physics.enabled) {
          physics.update(sceneRef.current, dt);
          syncTransformsOnly();
          tickAccumulator += dt;
          if (tickAccumulator >= 0.25) {
            tickAccumulator = 0;
            callbacksRef.current.onSceneTickSync();
          }
        }
      }

      // Render frame
      if (composer && !isSoftwareGl) {
        if (bloomPass) {
          bloomPass.enabled = st.bloomEnabled && st.bloomIntensity > 0;
          bloomPass.strength = st.bloomIntensity * 0.45;
        }
        if (vignettePass) {
          vignettePass.uniforms.uTime.value = elapsed;
          vignettePass.uniforms.uVignette.value = st.vignetteIntensity;
          vignettePass.uniforms.uGrain.value = st.filmGrainIntensity;
          vignettePass.uniforms.uEnabled.value = st.postprocessEnabled ? 1.0 : 0.0;
        }
        composer.render();
      } else {
        renderer.render(threeScene, isFpsPlay ? fpsCamera : editorCamera);
      }

      if (isSoftwareGl) {
        afterDraw(tick);
      } else {
        frameId = requestAnimationFrame(tick);
      }
    };

    if (isSoftwareGl) afterDraw(tick);
    else frameId = requestAnimationFrame(tick);

    return () => {
      disposed = true;
      cancelAnimationFrame(frameId);
      clearTimeout(frameId);
      resizeObserver.disconnect();
      renderer.domElement.removeEventListener("webglcontextlost", onContextLost);
      renderer.domElement.removeEventListener("webglcontextrestored", onContextRestored);
      renderer.domElement.removeEventListener("pointerdown", onPointerDown);
      window.removeEventListener("pointerup", onPointerUp);
      window.removeEventListener("pointermove", onPointerMove);
      window.removeEventListener("keydown", onKeyDown);
      window.removeEventListener("keyup", onKeyUp);
      transformControls.dispose();
      orbit.dispose();
      particleGeo.dispose();
      particleMat.dispose();
      particleSprite.dispose();
      proceduralEquirect.dispose();
      roomEnvTexture.dispose();
      if (currentCustomEquirect) currentCustomEquirect.dispose();
      if (currentCustomPmrem) currentCustomPmrem.dispose();
      for (const t of textureCache.values()) t.dispose();
      pmremGenerator.dispose();
      if (composer) composer.dispose();
      renderer.dispose();
      if (renderer.domElement.parentElement === mount) {
        mount.removeChild(renderer.domElement);
      }
    };
  }, [physics, aiSystem, audioEngine]);

  // Trigger scene rebuild when structure/components/viewMode change
  useEffect(() => {
    syncTriggerRef.current?.();
  }, [sceneRevision, selectedIds, primarySelectedId, viewMode]);

  useEffect(() => {
    envReloadTriggerRef.current?.(customPanoramaUrl);
  }, [customPanoramaUrl]);

  useEffect(() => {
    enterPlayTriggerRef.current?.(playbackMode === "play");
  }, [playbackMode]);

  useEffect(() => {
    if (cameraPresetTick > 0) {
      cameraPresetTriggerRef.current?.(cameraPreset);
    }
  }, [cameraPreset, cameraPresetTick]);

  useEffect(() => {
    if (focusTrigger > 0) {
      focusTriggerRef.current?.();
    }
  }, [focusTrigger]);

  useEffect(() => {
    if (stepTrigger > 0) {
      pendingStepRef.current += 1;
    }
  }, [stepTrigger]);

  return (
    <div
      ref={containerRef}
      className="relative w-full h-full overflow-hidden bg-[#0B0E14]"
      onContextMenu={(e) => e.preventDefault()}
    >
      {contextLost && (
        <div className="absolute inset-0 z-30 flex items-center justify-center bg-[#0B0E14]/90 text-sm text-amber-200 border border-[#242D3D]">
          Contexte WebGL suspendu. Restauration du rendu 3D en cours...
        </div>
      )}
    </div>
  );
};
