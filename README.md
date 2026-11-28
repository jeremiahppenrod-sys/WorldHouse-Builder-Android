# WorldHouse Builder — Android v0.2

A touch-first, **build-only** 2D house-design sandbox, powered by Python and Kivy. This is an original building game inspired by the *type of creative build mode* found in life simulation games, with no copied graphics, music, code, or branded assets.

## 3D building preview (v0.4)

WorldHouse Builder now has a **3D View** control on the bottom toolbar. Tap it to see an original, metre-scaled, low-poly cutaway of the currently selected floor. Drag on the house to **orbit the camera**, use **Zoom + / Zoom -**, optionally toggle the **Roof**, and tap **Edit 2D** to return to precise grid placement. Choosing another editing tool also returns to 2D. Use **Level 1/3** to inspect different floors.

The geometry in `worldhouse_3d.py` is generated from the same floor plan: floor tiles (1 metre per cell), 2.65-metre structural walls, door openings, glass windows, stylized kitchen and bath fixtures, chairs, tables, sofas roughly 1.95m wide, beds about 2.1m long, landscaping and roofs. Front-facing walls are lowered in preview so furniture is visible. All meshes and materials are **original**, using no external model files or copied game art.

**Scope:** This is a low-poly 3D-geometry preview projected through an orbit camera in Kivy's drawing canvas, not photorealistic real-time 3D graphics. It is a first step toward more detailed 3D house-building. 3D mode is a preview; furniture placement and editing occur in the 2D grid. Existing JSON save files remain compatible. Handset launch, performance and touch controls still require testing on an Android phone.

## In-game video guide and hint bar (Android v0.3)

Tap **Video Guide** on the top toolbar to watch a **24.5-second silent, illustrated walkthrough** inside the game. The guide demonstrates choosing a plan, painting floors, drawing walls and openings, placing furniture, decorating outdoors, moving/rotating objects, and saving the design. It uses original diagrams rather than actual screen-recorded gameplay. Controls include **Replay**, **Pause/Play**, **Next tip**, and **Close**. It works entirely offline.

The walkthrough is generated during GitHub Actions with `python tools/create_walkthrough.py` and bundled as `assets/walkthrough.mp4`. If the phone lacks a compatible Kivy video provider, the game automatically switches to its illustrated step-by-step PNG guide; **Next tip** also opens that mode. The **Hints: ON/OFF** button controls the contextual hint bar at the bottom of the game. Hints change when selecting Floor, Wall, Door, Window, Furniture, Yard, Move, Erase, or Pan; status/save messages remain visible. Video generation uses Pillow and ffmpeg **only on the build runner**, not on the phone.

## What is here?

- **Top-down 2D build mode:** Paint floors and landscaping, draw walls, place doors and windows, and drag/drop furniture. All art is built from basic rectangles, circles, and lines.
- **Touch interface:** Tap a palette item to select it, drag over the plan to paint/place; alternatively drag the item from the palette directly onto the plan. Choose **Move** and drag furniture. Choose **Pan** to navigate when zoomed in.
- **Customization:** 24 architecture-inspired regional presets, 12 color palettes, 10 floor materials, 9 wall materials, and 8 roof materials: **207,360 style combinations**. These are mix-and-match combinations, not 207,360 individually authored homes.
- **Plans and floors:** 12 editable starter footprints; up to three levels. Choose a Plan and tap **Build plan** to apply it to the current level. **New** clears all three levels.
- **Editing:** Undo, redo, erase, furniture rotation, roof preview, grid toggle, zoom, pan, center, and level controls.
- **Saving:** Press **Save** and **Load**, or let the app save when backgrounded. The files stay in Android's app-private storage. Press **SVG** to export the current level into that same private storage. These are not automatically visible in the Downloads app.
- **No ads, accounts, internet requests, or extra Android permissions.**

## Status

**Source project prepared and Python model tests passed. No `.apk` binary is included, because the Android SDK/NDK build has not run.** The Python-only house model has unit tests, but device touch controls and packaging are not yet verified on an Android phone.

## Make the Android APK with GitHub Actions (no local computer required)

1. Create a GitHub repository named `WorldHouse-Builder-Android` (or use a repository you own).
2. Upload the **contents of this unzipped directory** to the root of the repository. Keep the `.github/workflows/build-apk.yml` file in that exact location, and keep `assets/icon.png` in its folder.
3. Open the repository's **Actions** tab. Choose **Build WorldHouse Android APK**, then **Run workflow**. (A push to `main` or `master` also starts a build automatically.)
4. After a **successful** build, open its workflow run. Under **Artifacts**, download **WorldHouse-Builder-Android-APK**.
5. Extract the artifact ZIP to obtain the actual `.apk`; transfer it to the Android device and install it. Only install APKs you built yourself or trust. Your phone may ask for permission to install an APK from the app that opens it.

**Important:** Do not simply rename this project ZIP to `.apk`; that will not work. GitHub Actions must finish compiling first. The workflow can fail if upstream Android/Kivy/Buildozer packages change; review the build log if this occurs. No claim of a successful APK build has been made here.

On GitHub's mobile website, you might need the browser's desktop site setting to access some Actions controls. To make the hidden `.github` workflow in the browser, create a file with the exact name `.github/workflows/build-apk.yml` and paste the included YAML if the uploader does not preserve hidden folders.

## Build on Linux locally

Use Ubuntu 24.04 or a Linux virtual machine/WSL 2. Install Buildozer system dependencies according to the [official Buildozer guide](https://buildozer.readthedocs.io/en/latest/installation/), then run:

```sh
python3 -m pip install 'buildozer==1.6.0' setuptools 'cython==0.29.34'
python3 -m unittest discover -s tests -v
buildozer -v android debug
```

The resulting APK is placed in `bin/` if the Android build succeeds. `buildozer.spec` targets an ARM64 debug APK; the game is not currently Play-Store release-signed. Windows builds require WSL 2; macOS/Linux support Kivy.

## Desktop preview of the Android source

You can run the Android interface on a desktop with Kivy installed:

```sh
python3 -m pip install 'kivy==2.3.1'
python3 main.py
```

For pure Python logic tests, **Kivy is not required**:

```sh
python3 -m unittest discover -s tests -v
```

## Project files

| File | Purpose |
|---|---|
| `main.py` | Touch interface, vector drawing, drag/drop and buttons |
| `house_model.py` | Python-only scene/room/furniture model, JSON saves, SVG export, undo |
| `world_styles.py` | Original material lists, color palettes, and regional styles |
| `buildozer.spec` | Android app/package specifications |
| `.github/workflows/build-apk.yml` | GitHub Actions debug APK build pipeline |
| `assets/icon.png` | Original app icon |
| `tests/test_model.py` | Source/model smoke tests |

## Current limitations / development ideas

This is a lightweight prototype rather than an elaborate 3D house simulator. It has one-cell objects, simplified architectural shapes, small landscape-oriented controls, and a 28×18 tile grid per level. Regional labels are **design inspirations**, not architectural documentation or a claim of historical authenticity. Save files from WorldHouse desktop v0.1 use a different format and are not imported automatically. Floor export is SVG, but the Android storage sandbox means a file-sharing/export picker would be a useful future feature. A compiled APK and hands-on Android device test are still needed.


## GitHub Actions workflow updates (v0.2.1)

- Updated checkout, setup-python, setup-java, and upload-artifact actions to maintained Node.js 24-compatible major versions.
- Removed the `yes | buildozer` pipe; Buildozer uses `android.accept_sdk_license = True`, and a closed pipe can otherwise cause a misleading failure.
- Made build dependencies more explicit, added a Python syntax check, and fail fast if the APK is missing.
- The Android binary build must still run in GitHub Actions; these checks do not prove the app installs or launches on a phone.