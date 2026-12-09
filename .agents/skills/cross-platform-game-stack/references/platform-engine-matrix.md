# Cross-Platform Game Engine & Framework Matrix

Choose the leanest engine or framework that cleanly ships to the user's target platform(s) and dimension.

## 1. Web (Browser-First)

| Framework / Engine | Dimension | Language | Best Use Case | Packaging / Mobile Path |
| :--- | :--- | :--- | :--- | :--- |
| **Vanilla HTML5 Canvas + ES6** | 2D | JS / TS | Zero-build instant load, arcade/action/puzzle prototypes, full control | Runs in any browser; wrap with Capacitor or Tauri |
| **Phaser 3** | 2D | TS / JS | Full 2D web games needing built-in Arcade/Matter physics, tilemaps, cameras, audio | Mobile via Capacitor/Cordova; Desktop via Tauri/Electron |
| **PixiJS** | 2D | TS / JS | High-throughput WebGL/WebGPU sprite rendering (thousands of entities) or custom engines | Pair with custom game loop + physics (Rapier/Matter) |
| **Three.js / Babylon.js** | 3D | TS / JS | Browser-native 3D games, WebGL/WebGPU experiences, physics via Rapier/Cannon | Works on desktop & mobile browsers; wrap via Tauri/Capacitor |
| **Godot 4 (Web Export)** | 2D / 3D | GDScript / C# | Multi-platform projects that also want a browser demo (WASM) | Note SharedArrayBuffer/COOP-COEP header requirements for threaded builds |

## 2. Mobile (iOS & Android)

| Engine / Framework | Dimension | Language | Best Use Case | Trade-offs |
| :--- | :--- | :--- | :--- | :--- |
| **Godot 4** | 2D / 3D | GDScript / C# | Lightweight indie 2D/3D mobile games, zero royalties, fast iteration | Smaller third-party ad/analytics SDK ecosystem than Unity |
| **Unity** | 2D / 3D | C# | Commercial mobile games, rich Asset Store, ads/IAP/analytics SDKs | Heavier editor/runtime; review licensing tiers |
| **Flutter + Flame** | 2D | Dart | Mobile-first 2D games needing crisp native UI overlays, menus, and iOS/Android parity | Not aimed at complex 3D |
| **SpriteKit / SceneKit** | 2D / 3D | Swift | Native Apple-only (iOS, iPadOS, macOS, Apple TV) games with tiny binary size | Apple ecosystem only |
| **Phaser / HTML5 + Capacitor** | 2D | TS / JS | Rapid cross-platform casual/hyper-casual games shared with web | Watch touch safe areas and WebView AudioContext unlock |

## 3. Desktop (Windows & macOS)

| Engine / Framework | Dimension | Language | Best Use Case | Notes |
| :--- | :--- | :--- | :--- | :--- |
| **Godot 4** | 2D / 3D | GDScript / C# | Best all-around open-source indie engine for Windows, macOS, and Linux | MIT license; GDScript reads like Python |
| **Unity** | 2D / 3D | C# | Mid-to-large 2D/3D PC & console games, massive plugin ecosystem | Pair with official Unity Antigravity plugin when installed |
| **Unreal Engine 5** | 3D | C++ / Blueprints | High-fidelity AAA-style 3D, Nanite/Lumen lighting, realistic shooters/RPGs | Heavy hardware & build-time footprint |
| **Bevy** | 2D / 3D | Rust | Data-driven ECS games, deterministic simulations, high-performance indie titles | Code-first (no full visual editor yet) |
| **LÖVE (Love2D)** | 2D | Lua | Fast, tiny 2D desktop indie games (roguelikes, card games, platformers) | Minimal boilerplate; very fast iteration |
| **HTML5/WebGL + Tauri** | 2D / 3D | TS / JS | Shipping web games as lightweight native Windows/macOS desktop apps | Much smaller bundles than Electron |

## 4. Python Ecosystem (Windows, macOS, Linux + Web)

| Framework / Engine | Dimension | Language | Best Use Case | Distribution & Web Path |
| :--- | :--- | :--- | :--- | :--- |
| **`pygame-ce` (Community Edition)** | 2D | Python | Classic 2D arcade, retro games, jams, AI/RL game environments | Active fork of Pygame; export to WebAssembly via `pygbag`; desktop via PyInstaller/Nuitka |
| **Python Arcade** | 2D | Python | Modern GPU-accelerated (OpenGL/pyglet) 2D platformers, shooters, sprite-heavy games | Cleaner OOP API & better sprite batching than SDL software blitting |
| **Ursina Engine** | 3D / 2D | Python | Fast Python 3D prototyping built on Panda3D with minimal boilerplate | Great for quick 3D sandboxes and desktop prototypes |
| **Godot 4 (GDScript)** | 2D / 3D | GDScript | When a Python developer wants a full visual editor and seamless Mobile/Web/PC export | GDScript syntax is intentionally Python-like |
