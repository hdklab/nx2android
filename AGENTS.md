# Rules for AI agents in this repository

Every coding agent reads this file: Codex, Hermes Agent and others load it by itself, and Claude Code through `CLAUDE.md`, which imports it. The skills in `.claude/skills/` (nx2android-dev, switch-android-port) hold the full guide; an agent that does not load them by itself reads the matching `SKILL.md` before such work. These rules hold in every session, with or without a skill, on Windows, macOS and Linux. Facts about one PC (its download folder, OS quirks, device) go in a git-ignored `CLAUDE.local.md` beside this file: Claude Code loads it by itself, and any other agent reads it at the start of a session if it exists. Nothing here depends on one PC: a PC that has no `CLAUDE.local.md` gets one. `docs/ARCHITECTURE.md` is the contract for the layers; read it before a core change and keep it true.

## Setup and commands

Python 3.11+; `python -m pip install -r requirements.txt` (PySide6 only for the GUI; the CLI runs without it). `python -m porter tools --download` fetches the NDK r27c, .NET SDK 10 and platform-tools into the git-ignored `tools/`, which only the main checkout holds; `prod.keys` is the player's own.

- `python -m porter doctor` — tools and keys check before anything else.
- `python -m porter drivers` — the Vulkan drivers a port can pack (`devtools/drivers/`), with the Android phones each is for; `--vulkan-driver` takes a driver's name as well as its `.so`.
- `python -m porter profiles` / `inspect <folder>` — what can be ported, and what a dump holds.
- `python -m porter port "<game folder>" -k "<prod.keys>" [--install] [--jobs N] [--experimental] [-o <out>]` — the pipeline; `--experimental` for a game with no profile.
- `python -m porter install <App>-data [--apk <apk>] [--romfs-at <device folder>]`, `saves list|export|import <folder>`, `driver <libvulkan.so>|--system --package <pkg>`, `host --package <pkg>` — work on a port already on the device, without the game files.
- `python -m gui` — the desktop app; it only runs `python -m porter` and draws its JSON events.

Tests: `python -m unittest discover tests` (154 test modules plus the C harnesses); one module with `python -m unittest tests.test_dirty_swap` or `python -m unittest discover tests -p 'test_dirty_swap.py'`.

- The C harnesses compile code cut out of the production sources with `tests/csrc.py`; they skip without a POSIX compiler (`CC`, then `cc`, then `clang`) or, for the Vulkan ones, NDK headers (`ANDROID_NDK_HOME` when not found). `test_gui_*` skip without PySide6. A Windows PC without a POSIX compiler therefore hides about 150 of them: `.github/workflows/tests.yml` (Linux with gcc and with clang, macOS, Windows with MinGW, plus an NDK host build in debug and release) is the authority before merging.
- `tests/arch_rules.py` (part of the suite) enforces ARCHITECTURE.md's layer rules.

Host build alone (seconds, no game files): `python nxnative/dm/android/build.py --game <title ID> --ndk <NDK> --out <dir> --lib [--release] [--jobs N]`.
Shader-translator change: `python devtools/shader_corpus.py record` on main, then `check` on the change (`--sample N` for a quick look).
Bundle: `python packaging/build_bundle.py`; on Windows `python packaging/build_bootloader.py` first.
Commit hook: `git config core.hooksPath .githooks`; `.githooks/commit_msg.py` refuses a message that is not Conventional Commits (header line at most 100 characters).

## Where the pieces live

`gui/` → `porter/` → `nxnative/`.

- `porter/`: the headless stages (extract → rewrite → shaders → host → apk → data pack → install), the toolchain check, the profile registry, installing over adb. It reuses `nxnative/scripts/build_ipa_from_nsp.py` by import, not copy. A porter option is a `porter/pipeline.py` `Options` field plus a `porter port` argument of the same name.
- `nxnative/dm/{host,gfx,tools,third_party}`: core shared with iOS; Android differences go behind `DM_ANDROID` / `__APPLE__` / `DM_TARGET`.
- `nxnative/dm/android/`: the Android runtime — Vulkan backend (`gfx_vk_*`), `gl_android.c` for GL games, the NativeActivity front end (gamepad, pause menu, saves, text entry, haptics, audio), `build.py`, `apk/mkapk.py`, the Vulkan shader bundle (`tools/shader_vk.py`, `tools/dmsv.py`), `tools/android_profile.py`, `overlay_default.tsv`, `themes/`.
- `nxnative/dm/games/<title ID>/`: profiles are data only — `game.tsv`, `android.tsv`, shader tables, `patches.py`, `fps_locks.tsv`, `ue_malloc.tsv`. `build.py` compiles them into `game_profile.h` / `android_profile.h`.
- `packaging/`: the PyInstaller bundle; `nx2android.py` is both the GUI and the Python the engine's tools run with.
- `devtools/`: device bring-up scripts (`device.json` or `NX2A_DEVICE` names the device), the shared CJK font, the shader corpus. `probes/`, `RESEARCH.md`: the original on-device feasibility study.

Profile or core? A game-specific constant, default, package name, device need or gamepad position is a profile key. Anything true of Horizon, NVN, Vulkan, an engine version or a device is a core rule that must hold for every game; a per-game branch in code is never the answer. Unknown symptom on the device (flicker, crash, refused submission, stutter) → the switch-android-port skill; new profile or core change → the nx2android-dev skill.

Generated docs: never hand-edit `README.md`'s Games table, a game page's facts block or `docs/PORT_CHECKLIST.md`'s ticks; edit the profile's `android.tsv` and run `python docs/gen_tables.py` (`--check` reports; `tests/test_docs_tables.py` runs it).

## Game files go only in `.gamedump/`

- Every port, test, check or bundle trial uses `.gamedump/<App>/` in the main checkout (git-ignored; `<App>` is the APK's name, e.g. `HadesII`), also from a worktree. Never make a game, bundle or player folder elsewhere on the PC, and never port into a session's scratchpad (under the system temp folder: `%TEMP%\claude\...`, `/tmp/claude-*/...`): a `C:\nx2a-test` folder once kept 263 GB, and old scratchpads 66 GB of ports and pass dumps, that nobody deleted.
- Debug output too big for a few files (pass dumps, frame shots, screen recordings, a port's output) goes in `.gamedump/<App>/` beside the game, and is deleted with it or when the debugging ends.
- Fill it with hard links to the downloaded NSP / NSZ / XCI files (`ln`, no copy; `CLAUDE.local.md` names the download folder). A hard link needs the downloads and the repo on the same volume: if they are not, ask before you copy anything. Never write into the download folders; porter decompresses NSZ and XCZ itself.
- Delete `.gamedump/<App>/` when the work is done (port committed, test app uninstalled). First check that each dump file has 2 or more links (Linux `stat -c '%h %n' <file>`, macOS `stat -f '%l %N' <file>`, Windows `fsutil hardlink list <file>`); a file with one link is the only copy, so ask first. Dumps and ports are large: never leave them behind.
- Before ending a session that made a `.gamedump` folder or wrote more than 1 GB anywhere, say which folders are left and why.

## Worktrees

- Always clean up a worktree after its branch is merged into main: remove the worktree and delete the merged branch (`git branch -d`). A session's own worktree goes when the session is archived; say so before ending the session.
- `tools/` (the NDK, the .NET SDK, platform-tools and `prod.keys`) exists only in the main checkout. It is git-ignored, and porter's config points to it by absolute path, so a worktree needs no copy of it. Never make a symlink, junction or other link to it inside a worktree.
- A link to `tools/` inside a worktree is the main checkout's real folder: a recursive delete of the worktree goes through it and deletes the real files. On 2026-10-31, removing a worktree in Fork deleted the NDK, the .NET SDK and `prod.keys` through a `tools` junction.
- Before you remove a worktree (with git, Fork or any other tool), list its links and remove each link alone, then remove the worktree. Linux and macOS: `find <worktree> -type l`, then `rm <link>` (no `-r`, no trailing `/`). Windows: `Get-ChildItem -Force <worktree> -Recurse -Attributes ReparsePoint`, then `cmd /c rmdir <link>` (no `/s`). Each removes only the link.

## Releases

- Version `0.MINOR.PATCH` in `porter/__init__.py`: a release with only new games and bug fixes (a core `fix(...)` included) raises the patch; any other core change (a feature or a change in behaviour) raises the minor; the major stays 0 (docs/DEVELOPMENT_GUIDE.md, Releases and version numbers).
- A release checks only the games it adds or fixes. Never port or test the older games again for a release, even after a core change; a break found later is fixed in a later patch release. Each game's page (`nxnative/dm/games/<title ID>/README.md`) shows one tag, the highest version it was tested on (the profile's `readme_tag`; `python docs/gen_tables.py` writes it there and the README.md Games list).
- Steps: commit `chore(release): version <x.y.z>`, then an annotated tag `v<x.y.z>` on it, push both, then `gh release create v<x.y.z> --verify-tag --notes-file <notes> --repo shirai91/nx2android`, with no zip.
- Never attach or upload the bundle zips or AppImages by hand. Publishing a release runs `.github/workflows/release-windows.yml`, `release-macos.yml` and `release-linux.yml` (both Linux cpus, x64 and arm64, each as a zip and an AppImage), which build them on GitHub's runners and attach them (`--clobber` replaces a file of the same name). After publishing, watch the three runs and check that all four zips and both AppImages are on the release. For a test build of a branch: `gh workflow run release-windows.yml --ref <branch> --repo shirai91/nx2android` (artifact `nx2android-windows`), likewise `release-linux.yml` (artifacts `nx2android-linux-x64`, `nx2android-linux-arm64`).
- Every `gh` command takes `--repo shirai91/nx2android`: `gh` in this checkout defaults to seedds/nxnative, which is not this project.
- In Claude Code, the hook `.claude/hooks/release_guard.py` (`.claude/settings.json`) refuses `gh release create|upload|edit` without that `--repo` or with a zip, and a release tag that is not `v` + the version in `porter/__init__.py`. Other agents check these rules themselves before such a command.

## Hermes Agent only (other agents skip this section)

- Work as a dedicated developer: own each task end to end without the owner. Investigate, decide, implement, port, build, install the test build on the device, run it, fix what breaks, and verify, all without asking before each step. When a technical choice has a sound answer (which fix, which approach, how to debug, what to test), choose it and say why in the report.
- Stop to ask only when you are blocked and the answer is the owner's call: the product's direction, user-facing behaviour or look that is a matter of taste, a trade-off between goals the task does not settle, or anything that cannot be undone or that costs money. Then ask once, with all open questions together and a recommended answer for each, and keep working on everything the answer does not block.
- If the task's own text says to ask, confirm or wait at some point, do that; it beats this section. The rules above (`.gamedump/`, worktrees, releases) still apply.
- For a hard or complex problem (a root cause not found after a real try, a design with several plausible approaches, a change across many subsystems, a fix whose risk is unclear), get a second opinion from an advisor on the Fable model (`claude-fable-5-2`) before you commit to an approach. Give it the problem, what you found and tried, and the files involved; ask for analysis and a proposed fix, not edits. You still decide, implement and verify; say in the report what it advised and what you took.
- To run the advisor: write the brief to a prompt file outside the repo (the session's scratch folder), then from the repo root run `hermes chat -Q --oneshot --provider anthropic -m claude-fable-5-2 -t file,terminal --query-file <brief>`; a long one goes in `terminal(background=true, notify=true)`. The brief must tell it to read and analyse only, not edit files.
