# Real-Time Graphics, WebGL / WebGPU & Game Loops

Load this module whenever building Three.js / WebGL / WebGPU / Canvas 2D scenes, real-time physics simulations, custom shaders, interactive 3D visualizations, or `requestAnimationFrame` loops.

---

## 1. Top Fatal Failure Modes & Anti-Patterns

1. **Variable `dt` Spiral-of-Death Physics Explosion**:
   - Updating simulation physics with unclamped raw frame delta (`pos += vel * dt`) explodes physics bodies through walls when the user switches browser tabs, hits a GC pause, or drags the window (`dt` jumps from `16ms` to `8000ms`), and gives different speeds on 60Hz vs 120Hz/144Hz monitors!
2. **Three.js / WebGL GPU Memory Leaks (`dispose()` Omission)**:
   - Removing meshes from a `THREE.Scene` (`scene.remove(mesh)`) does **NOT** free GPU vertex buffers, shaders, textures, or `WebGLRenderTarget` framebuffers! Unloading/remounting React routes leaks hundreds of megabytes of VRAM until the browser kills the WebGL context.
3. **Draw-Call Explosion**:
   - Rendering 5,000 grass blades, particles, or bars as 5,000 separate `THREE.Mesh` objects issues 5,000 CPU->GPU draw calls per frame, pegging main-thread CPU to 100% and dropping frame rate to 10fps on mobile.
4. **Blurry Or Thermal-Throttled DPR Canvas Sizing**:
   - Setting `canvas.width = canvas.clientWidth` ignores `devicePixelRatio` (blurry on Retina displays); conversely, setting uncapped `window.devicePixelRatio` (`3x`–`4x` on flagship phones) renders 9x–16x as many pixels per frame, rapidly thermal-throttling mobile GPUs!
5. **Unrecoverable `webglcontextlost` Blank Canvas**:
   - Ignoring the `webglcontextlost` event lets the browser permanently kill the canvas after GPU sleep, OS driver reset, or memory pressure without recovery.

---

## 2. Production Code Guardrails & Reference Snippets

### A. Fixed Physics Timestep + Clamped Delta + Render Interpolation (`alpha`)
```ts
const FIXED_DT = 1 / 60; // 60 Hz deterministic simulation step
const MAX_FRAME_TIME = 0.25; // Clamp tab-switch / debugger pauses (never exceed 250ms)

let lastTimeSec = performance.now() / 1000;
let accumulator = 0;
let rafId = 0;

function tick(nowMs: number) {
  const nowSec = nowMs / 1000;
  let frameTime = Math.max(0, nowSec - lastTimeSec);
  lastTimeSec = nowSec;

  if (frameTime > MAX_FRAME_TIME) {
    frameTime = MAX_FRAME_TIME; // Prevents spiral-of-death tunneling
  }

  accumulator += frameTime;
  while (accumulator >= FIXED_DT) {
    savePreviousSimulationState();
    stepPhysics(FIXED_DT);
    accumulator -= FIXED_DT;
  }

  // Smooth visual state between previous & current physics tick on 60/120/144Hz displays
  const alpha = accumulator / FIXED_DT;
  renderInterpolatedScene(alpha);
  rafId = requestAnimationFrame(tick);
}
```

### B. `ResourceTracker` `.dispose()` + `ImageBitmap.close()` + `renderer.info.memory`
```ts
import * as THREE from "three";

export class ResourceTracker {
  private readonly disposables = new Set<{ dispose: () => void }>();

  track<T>(resource: T): T {
    if (resource && typeof resource === "object" && "dispose" in resource && typeof resource.dispose === "function") {
      this.disposables.add(resource as { dispose: () => void });
    }
    if (resource instanceof THREE.Object3D) {
      resource.traverse((obj) => {
        if ("geometry" in obj && obj.geometry) this.track(obj.geometry);
        if ("material" in obj && obj.material) {
          const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
          for (const m of mats) {
            this.track(m);
            for (const val of Object.values(m)) {
              if (val instanceof THREE.Texture) this.track(val);
            }
            if ("uniforms" in m && m.uniforms && typeof m.uniforms === "object") {
              for (const u of Object.values(m.uniforms as Record<string, { value: unknown }>)) {
                if (u?.value instanceof THREE.Texture) this.track(u.value);
              }
            }
          }
        }
      });
    }
    return resource;
  }

  disposeAll() {
    for (const item of this.disposables) item.dispose();
    this.disposables.clear();
  }
}

// Always close ImageBitmaps immediately once uploaded to GPU texture:
// gl.texImage2D(..., bitmap); bitmap.close();
// Assert in dev/tests: renderer.info.memory.geometries & .textures stay flat across mount/unmount!
```

### C. Draw-Call Batching, Capped DPR Resize & `webglcontextlost` Recovery
```ts
// 1. Cap DPR at 2 for crisp visuals without mobile GPU fill-rate meltdown
function resizeCanvas(renderer: THREE.WebGLRenderer, camera: THREE.PerspectiveCamera, container: HTMLElement) {
  const width = Math.max(1, container.clientWidth);
  const height = Math.max(1, container.clientHeight);
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.setSize(width, height, false);
  camera.aspect = width / height;
  camera.updateProjectionMatrix();
}

// 2. Context loss & recovery lifecycle
canvas.addEventListener("webglcontextlost", (event) => {
  event.preventDefault(); // Mandatory so the browser can restore the context!
  cancelAnimationFrame(rafId);
});

canvas.addEventListener("webglcontextrestored", () => {
  rebuildGpuResourcesAndPipelines();
  lastTimeSec = performance.now() / 1000;
  rafId = requestAnimationFrame(tick);
});
```
- **Draw Calls**: Batch repeated meshes using `THREE.InstancedMesh` (1 draw call for 10,000 instances) or merge static geometries (`BufferGeometryUtils.mergeGeometries`) + texture atlases.

### D. Interactive WebGL & Pure-Time Scene Choreography
Standard patterns for flagship **Next.js + TypeScript + GSAP + WebGL** builds and procedural motion scenes:
- **3D Voxel / Tile-Grid Intro with `Skip intro` Escape Hatch**: Extrude/assemble beveled tiles into a brand mark with directional rim lighting before fading into the hero. Always include an unobtrusive bottom-right **`Skip intro`** button so returning or impatient visitors are never locked out.
- **Interactive Cursor Reveal / X-Ray Mask Over Photography**: Frame a foreground portrait between oversized split display typography and reveal an alternate stylized/metallic/wireframe layer inside a soft organic cursor-following mask. Keep a clean static portrait fallback on touch devices and under `prefers-reduced-motion: reduce`.
- **Deterministic Pure-Time Scene Controller (`setT(t)`)**: Express procedural SVG/CSS/Canvas cinematic beats (camera pan/push transform, `clip-path` signature/ink write-on synchronized with a pen tip position, stamp bounce, soft drifting dust particles) purely as a function of normalized time `t` (`0..D`) using `ease(x)` and `seg(t, a, b)`. That guarantees identical playback live in the browser *and* during deterministic frame-by-frame MP4 rendering (e.g., HyperFrames / Playwright).
- **Liquid / Melt Displacement Hover Shader**: Apply bounded UV/displacement distortion on pointer hover over editorial photography, damping smoothly back to crisp stillness on pointer leave (static crisp image on touch and reduced motion).
- **3D Point-Cloud & Halftone Dot-Matrix Transforms**: Sample photography or silhouettes into instanced points or monochrome halftone dot grids with subtle cursor-depth parallax and clean static image fallback for low-end devices.
- **Radial Particle Ring Dispersion**: Render dense circular particle halos (GPU `Points` / `InstancedMesh`) that scatter organically on pointer proximity and settle back via damped springs.
- **Single-Subject Camera-Rig Scene Reuse**: For multi-chapter narrative decks, mount **one compressed WebGL canvas and shared GLB/rig**, interpolating camera position, target, FOV, and pose/morph tracks across chapters (`01..N`) instead of mounting multiple contexts or downloading separate per-section assets. Cuts VRAM, draw calls, and load time while keeping visual identity consistent.
- **Iridescent Fresnel / Thin-Film Rim Shader**: On pitch-black canvases (`#000`), separate dark foreground 3D forms using a lightweight view-dependent Fresnel rim shader rather than expensive multi-pass bloom or cluttered background geometry.

---

## 3. Pre-Merge Audit Gate Checklist

- [ ] **Deterministic Loop**: Fixed simulation `FIXED_DT`, clamped frame delta (`<=0.25s`), and render interpolation `alpha` (`0..1`); `cancelAnimationFrame` runs on unmount.
- [ ] **Zero GPU Leaks**: `ResourceTracker` disposes all geometries, materials, textures, and `WebGLRenderTarget`s on unmount; `ImageBitmap.close()` called post-upload; `renderer.info.memory` verified flat across route navigation.
- [ ] **Draw Calls & Fill Rate**: Repeated instances use `InstancedMesh`/atlases; DPR capped at `<=2` (`Math.min(dpr, 2)`).
- [ ] **Context Recovery**: Both `webglcontextlost` (`event.preventDefault()`) and `webglcontextrestored` (full shader/buffer/texture rebuild) wired and tested.
- [ ] **Interactive Intro & Pure-Time Fallbacks**: Any 3D/WebGL intro includes a `Skip intro` escape hatch; cursor-mask reveals fall back cleanly on touch and `prefers-reduced-motion: reduce`; procedural `setT(t)` scenes are deterministic.
- [ ] **Single-Context Chapter Reuse**: Multi-chapter 3D sites share one WebGL context and compressed rig/asset across chapters (no per-section duplicate contexts or heavy reloads).

---

## 4. Verification & Ecosystem Tools

- **WebGL / WebGPU Inspection**: Spector.js (draw call & state capture), Chrome DevTools Performance + GPU memory monitor, `renderer.info.memory` & `renderer.info.render.calls` assertions in Playwright tests.
- **Context-Loss Testing**: `WEBGL_lose_context` extension (`gl.getExtension("WEBGL_lose_context").loseContext()` -> `.restoreContext()`) in automated browser tests!
- **Three.js Skills & Component Catalogs**: `cloudai-x/threejs-skills` (`threejs-fundamentals`, `threejs-geometry`, `threejs-materials`, `threejs-textures`, `threejs-lighting`, `threejs-animation`, `threejs-shaders`, `threejs-postprocessing`, `threejs-interaction`, `threejs-labels`, `threejs-loaders`, `threejs-asset-pipeline`, `threejs-exporters`, `threejs-performance`, `threejs-physics`, `threejs-audio`, `threejs-react-three-fiber`, `threejs-webxr`) and `threeui.com` (copy-ready Three.js/WebGL components & interactive GLSL shaders).
- **Reference Standards**: Glenn Fiedler (*Fix Your Timestep!*), Three.js *How to dispose of objects*, Khronos WebGL Context Handling Spec.
