# Per-Engine Architecture, Anti-Patterns & Verification Playbooks

Apply the matching playbook when scaffolding or debugging a project in that stack.

## 1. Godot 4 (GDScript / C# — Windows, macOS, Mobile, Web)

- **Architecture**: Compose scenes as reusable Node trees using **"Signal Up, Call Down"** (children emit signals upward; parents call child methods) and minimal typed Autoloads.
- **Physics & Input**: Run movement/collisions in `_physics_process(delta)` with `CharacterBody2D`/`3D` and `InputMap` actions. Avoid deep `get_node("../../..")` paths (`%UniqueName` or `@export`) and use `call_deferred()` when mutating trees during physics callbacks.
- **CLI Check**: `godot --headless --path . --quit` and headless GUT / GdUnit4 tests.

## 2. Phaser 3 / PixiJS / Three.js (Web & Wrapped Mobile/Desktop)

- **Phaser 3**: Split boot, preload, menu, gameplay, and HUD into `Phaser.Scene` classes; pool bullets/particles via `Phaser.GameObjects.Group`.
- **PixiJS**: Decouple simulation from `PIXI.Sprite` display objects and batch sprites via texture atlases.
- **Three.js**: Cap `renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))`, use fixed-timestep physics (Rapier/Cannon), and dispose geometries/materials/textures on teardown.
- **Verification**: `tsc --noEmit` / `npm run build` plus Playwright headless Chrome checks (`0` console/page errors across desktop and mobile viewports).

## 3. Python (`pygame-ce`, Arcade, Ursina)

- **`pygame-ce`**: Prefer `pygame-ce` over legacy `pygame`. Use `dt = min(clock.tick(60) / 1000.0, 0.05)`, `convert_alpha()`, and `async def main()` with `await asyncio.sleep(0)` if targeting `pygbag` WebAssembly export.
- **Python Arcade**: Subclass `arcade.Window`/`arcade.View` and batch sprites in `arcade.SpriteList` (OpenGL).
- **Ursina**: Keep state in manager classes and scale movement by `time.dt`.
- **Headless Check**: `SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy pytest`.

## 4. Flutter Flame (Mobile iOS/Android & Web)

- **Architecture**: Build on the Flame Component System (`FlameGame`, `PositionComponent`, `HasCollisionDetection`) and render menus/HUD as native Flutter widgets via `GameWidget.overlayBuilderMap`.
- **Verification**: `flutter analyze` and `flutter test` (`flame_test`).

## 5. Unity (C# — Mobile, Windows, macOS, Console)

- **Architecture**: Use **ScriptableObjects** for data-driven stats/events, `UnityEngine.Pool.ObjectPool<T>` for projectiles/VFX, `FixedUpdate` for physics, and avoid `FindObjectOfType`, `GetComponent`, or LINQ allocations inside `Update()`.
- **Verification**: Unity Test Framework CLI (`-batchmode -runTests`).

## 6. Native iOS / macOS (SwiftUI + SpriteKit)

- **Architecture**: Host an `@MainActor` `SKScene` inside SwiftUI `SpriteView(scene:).ignoresSafeArea()`, bridged to an `@MainActor ObservableObject` state model for safe-area HUD bars, menus, and settings.
- **Touch, Haptics & Audio**: Enable `isMultipleTouchEnabled`, pair a floating touch virtual joystick with bottom-right thumb action buttons (radial cooldown/charge rings), and trigger `UIImpactFeedbackGenerator` + `AVAudioEngine` procedural SFX.
- **Build & Simulator Check**: Generate a `.xcodeproj` with `GENERATE_INFOPLIST_FILE = YES` and bundled `Resources/`, compile with `xcodebuild -sdk iphonesimulator CODE_SIGNING_ALLOWED=NO build`, then boot, install, launch, and capture a screenshot via `xcrun simctl`.
