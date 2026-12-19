# Showcase captures and provenance

This document records how the visual assets linked from the [README](../README.md) were captured, what is real UI versus demo data, how private fields were handled, and how to regenerate or audit the set.

The showcase assets are **real captures of the running Stark Shell installation**. They are not mockups, recreated panels, synthetic UI chips or digitally redesigned surfaces. Processing is limited to cropping, lossy WebP encoding, palette-optimized GIF conversion and irreversible privacy redactions.

## Capture environment

| Item | Value at capture time |
| --- | --- |
| Date | 19 December 2026 |
| Host | Omarchy **4.6.1-1** |
| Shell process | Omarchy's Quickshell **0.3.2** |
| Compositor | Hyprland **0.57.2** |
| Monitor | `eDP-1`, 1366×768, scale 1 |
| Active bar | Stark island (`stark.bar`) with the shipped components enabled, including the explicit opt-in `stark.notifications` |
| Main theme | Cloud; gallery also captures Tokyo Night, Catppuccin, Nord, Catppuccin Latte and Rose Pine |
| Capture workspace | Empty workspace named `showcase`, focused while recording and kept clear of personal windows |

Prototype components such as the removed `stark.dock` and the old unified control-center design are not shown and are not part of the release. Native Omarchy surfaces shown are identified as host integrations below.

## What is real and what is demo data

**Real running-shell output:**

- The desktop, collapsed island, Apps launcher, panel layouts, panel controls, theme changes, image-picker theme picker, visualizer bar and notification placement all come from the live Quickshell process.
- The Apps launcher lists the applications installed on that desktop; it is not a staged list.
- Each theme gallery image is the island's calendar panel opened after switching the live Omarchy theme, so icon tints, surfaces and wallpaper change together.
- System Monitor is the optional embedded third-party dashboard reading the live host. It is displayed read-only and the upstream privileged fan helper is not enabled.
- The visualizer's five bars are produced by the real `stark.visualizer` pipeline from playback state, not drawn or animated in post.

**Demo data introduced for privacy-safe captures:**

| Surface | Demo input | Why / how |
| --- | --- | --- |
| Weather panel | San Francisco (`37.7749, -122.4194`) | A temporary `weather.json` is written for the capture and restored afterwards, so the personal weather location is never shown. |
| Clipboard manager | 10 fixed demo text entries | Original clipboard content and clipboard history are backed up, then replaced with demo entries seeded through `wl-copy`. The overlay shown is Omarchy's native `omarchy.clipboard` manager. |
| Notifications | Demo alerts from "Demo Player", "Showcase" and "Reminders" sent with `notify-send` | Capture is skipped if live notifications exist or Do Not Disturb is on; the script never clears existing notifications. Demo alerts are dismissed after capture and notification state files are restored. |
| Visualizer audio | Locally generated sine/tremolo WAV played by Chromium | Chromium runs in an isolated workspace with a temporary null sink (`stark_showcase`). No microphone is used, nothing is audible, and the sink, module, browser profile and default-sink preference are removed/restored on exit. |
| Settings theme picker | Native Omarchy image picker opened with its `themes` source | Shown to demonstrate the native host integration that Stark keeps; it is not a Stark replacement. |

The **Wi-Fi QR panel is deliberately not captured**. Its only content is the live connected SSID and a QR code that encodes the network credentials; cropping or pixelating it would defeat the feature, so it is documented in text only. It is the eleventh panel in the plugin set and the one panel omitted from the ten-panel gallery.

## Capture method

### Stills

Raw stills are captured with `grim -o <monitor>` from the real session on the `showcase` workspace. Each overlay is opened and closed through Omarchy IPC:

- Launcher: `omarchy menu toggle apps` / `omarchy menu close`.
- Panels: `omarchy-shell shell toggle <target>` / `omarchy-shell -q shell hide <target>`.
- Clipboard: `omarchy-shell shell toggle omarchy.clipboard` with demo history only.
- Theme picker: `omarchy-shell shell summon omarchy.image-picker '{"source":"themes"}'`.
- Themes: `omarchy-theme-set <theme>` with the normal theme hooks; theme switching shadows `omarchy-restart-opencode` so a running agent session is not restarted, then restores the original theme, background and workspace.
- Notifications: `notify-send` test alerts, optional expand via the notifications IPC, then dismiss and restore.

Candidates are cropped to the documented composition and encoded with ImageMagick 7 to WebP:

- Full-screen overviews, themes and the native picker: 1280×720 WebP, quality 82.
- Notification island stills: 760×180 and 760×265 WebP, quality 86.
- Widget visualizer still: 600×128 WebP, quality 90.
- Panels: 720 px-wide centred crops, WebP quality 86. The published set uses a consistent theme margin below each panel; the current helper can detect the accent bottom border and crop to the panel plus an 18 px margin for new captures.

### Animations

Animations are recorded with `gpu-screen-recorder -w screen -f 30` and converted with `ffmpeg` using a generated palette and centred crop:

- Launcher: 640×480, 12 fps, 57 frames.
- Visualizer: 600×128, 12 fps, 36 frames.
- Notifications: 576×288, 15 fps, 78 frames.

Only the relevant top slice of the screen is kept; no UI is added or retimed to fake behavior.

## Privacy redactions

### Rules

- Raw captures and state backups stay outside Git under the output directory (default gitignored `.build/showcase-captures/`). Cleanup removes work and state-backup directories; raw frames are deleted unless `--keep-raw` is explicitly passed.
- Never commit or publish: live SSIDs or hidden network names, IP addresses, gateways, known-network lists, Bluetooth device names or addresses, paired or input audio-device names, personal clipboard content or history, existing notifications, reminders, emails, usernames, credentials, browsing history or unsaved work.
- Prefer demo data over redacting a live surface where the surface is inherently personal (weather, clipboard, notifications, visualizer audio).
- Never clear a user's clipboard, notification history or weather location permanently. Demo runs back them up first and restore the files in demo mode only; non-demo runs never write these state files.
- Never trigger shutdown, logout, lock, idle or destructive power actions during capture. The showcase did not press power/session controls; the power panel is read from live host state.
- The Wi-Fi QR panel is never captured; its SSID/QR would be directly readable as a credential.

### Published redactions

Three panels contain personal identifiers and are pixelated in the published assets:

| Asset | Redacted regions |
| --- | --- |
| `docs/screenshots/panels/audio.webp` | Output and input device rows (device/port names). Volume, sliders and generic panel structure stay visible; the published capture shows a generic analog output label and redacts paired-device identifiers. |
| `docs/screenshots/panels/network.webp` | Connected-network title (SSID), IP address, gateway and the entire known-networks list below the DNS provider buttons. DNS buttons, throughput/ping and layout stay visible. |
| `docs/screenshots/panels/bluetooth.webp` | All device rows below the Bluetooth header (paired/connected device names and details). The panel state, toggle and header stay visible. |

Redaction is **irreversible pixelation**, not reversible blur:

```text
crop region → scale to 12.5% → nearest-neighbour scale back to 800% → small blur → composite back
```

There is no original text recoverable from the published files. The unredacted raw frames are never committed.

### Automatic redaction scope and manual review

The helper's automatic redaction for audio, network and Bluetooth is intentionally narrow. It runs only when all of these match the validated reference layout:

- Omarchy 4.6.x and active Stark island at monitor scale 1 with a centred 720 px panel.
- Default theme typography and spacing in the active `shell.toml` (`base-size = 12`, `spacing.scale = 1`, no per-token spacing overrides).
- Audio: exactly one output sink, one input source (excluding monitors) and zero active playback streams.
- Network: an active Wi-Fi connection detected through `nmcli`.
- A bottom accent border is detected to size auto-crops and block redactions. If the accent cannot be detected, a fallback height is used with a warning.

When a guard does not match, the helper skips that sensitive panel with a warning instead of guessing redaction coordinates. Capture and redact it manually, or update the helper's measured boxes for the new layout. Even when automatic redaction runs, **every candidate must be inspected at full size before publishing**. Do not publish through `--publish-only` without reviewing the candidate directory.

## Regenerating the showcase

`scripts/capture-showcase.sh` is an optional maintainer helper. It is not a runtime dependency and ordinary users never need it.

### Requirements

Core: `bash`, `python3`, `jq`, ImageMagick 7 (`magick`), `grim`, `omarchy`, `omarchy-shell`, `omarchy-menu`, `hyprctl`, `git`, and a running Omarchy 4.6.x session with `stark.bar` selected as the active bar.

Demo mode additionally needs `notify-send`, `wl-copy`, `wl-paste`, `ffmpeg`, `pactl`, `wpctl`, Chromium (or `chromium-browser`, `google-chrome`, `brave-browser`) and an empty workspace named `showcase` (no windows). Animations also need `gpu-screen-recorder` and `setsid`.

The monitor must be at scale 1 and at least 1280×720. Other scales are refused so crop and redaction geometry cannot drift.

### Common usage

```bash
# Validate dependencies/features and print the plan; writes nothing
scripts/capture-showcase.sh --dry-run

# Full demo-mode capture into .build/showcase-captures/processed/
scripts/capture-showcase.sh --themes "Cloud,Tokyo Night,Catppuccin,Nord,Catppuccin Latte,Rose Pine" --animations

# Review candidates, preview publish destinations, then publish reviewed files
scripts/capture-showcase.sh --publish-only --dry-run
scripts/capture-showcase.sh --publish-only

# Non-demo capture skips demo-only surfaces and cannot use --publish-only
scripts/capture-showcase.sh --no-demo --no-themes --delay 0.6
```

### Options

| Option | Effect |
| --- | --- |
| `-n`, `--dry-run` | Check dependencies and enabled features, print the capture plan and skipped surfaces. Writes nothing and changes no desktop state. |
| `--output DIR` | Candidate/output directory, default `.build/showcase-captures` (gitignored). |
| `--monitor NAME` | Monitor to capture; defaults to the focused monitor. |
| `--delay SECONDS` | Settle delay before still captures; default `1.2`. |
| `--themes LIST` | Comma-separated theme gallery; default `Cloud,Tokyo Night,Catppuccin,Nord,Catppuccin Latte,Rose Pine`. |
| `--no-themes` | Skip gallery theme switching. |
| `--animations` | Also record launcher, notifications and visualizer GIFs (needs ffmpeg and gpu-screen-recorder). |
| `--no-demo` | Skip weather, clipboard, notifications, visualizer demo audio and animations that need demo mode. Other surfaces still show the real desktop/panels and cannot be published through `--publish-only`. |
| `--demo-weather Name\|lat\|lon` | Override demo weather location; defaults to San Francisco `San Francisco\|37.7749\|-122.4194`. |
| `--keep-raw` | Keep raw captures under `OUTPUT/raw` for inspection. These contain private system data and must never be committed. |
| `--publish-only` | Copy reviewed candidates from `OUTPUT/processed` into `docs/screenshots/` and `docs/animations/` only when `OUTPUT/.capture-state` records `status=complete` and `demo=1`. Refuses failed, missing or `--no-demo` runs. Never copies raw files. |
| `-h`, `--help` | Print usage. |

### State restoration and failure handling

In demo mode the helper captures and later restores:

- active theme, background wallpaper link and `theme-backgrounds` state;
- active workspace name/id (and focuses it again at exit);
- default audio sink, volume and mute state; temporary null sink and any WirePlumber default-node entry pointing to it;
- weather state file, notification history/live/quiet files, and clipboard content plus `clipboard-history.json`.

The cleanup trap runs on normal exit and on `INT`/`TERM`. It closes spawned panels/pickers, stops the recorder and demo audio, restores the theme first, then stops the shell before restoring clipboard content and state files so the clipboard plugin cannot re-offer a demo entry or flush its in-memory demo history over the restored file. It restarts the shell, restores the workspace, removes temporary work/backup directories, deletes raw captures unless `--keep-raw` was set, and marks `.capture-state` `status=failed` on a failed run (or `status=complete` on success). If the process is force-killed with `SIGKILL`, the trap cannot run; inspect and restore state manually.

Non-demo runs never write clipboard, notification or weather files; they still restore theme/background/workspace and close overlays they opened.

Demo captures restart the shell and briefly switch themes/workspaces, closing transient menus/pickers. Run them on a test session or with the understanding that the desktop will change transiently, and review the restored state afterwards. No normal user windows or unsaved work are closed by the helper.

### Publishing gate

`--publish-only` is a guard, not a substitute for review:

1. It reads `OUTPUT/.capture-state` and refuses unless the last run completed in demo mode (`status=complete` and `demo=1`).
2. It copies only `.webp` and `.gif` files found under `OUTPUT/processed/{screenshots,animations}/`; raw files are never considered.
3. It prints every source → destination mapping before copying; use `--dry-run` to preview.
4. After publishing, inspect `git status --short`, review the actual changed assets and confirm no private data or unintended files are included.

### Before committing a showcase change

- Run `scripts/capture-showcase.sh --dry-run` and a full demo capture; confirm `.capture-state` says `status=complete` and `demo=1`.
- Inspect every candidate and published image at full resolution, including redacted regions and surrounding labels.
- Confirm raw captures and state backups are absent from the repository and from Git history.
- Verify `magick identify` dimensions and total repository asset size.
- Check `git status --short` and `git diff --stat`; only the intended README/docs/asset/script changes should be staged.
- Confirm the session was restored: active theme, wallpaper, workspace, audio sink/volume, clipboard, notification count and weather location.
- Confirm Markdown links, anchors and image paths resolve in both light and dark GitHub rendering and at mobile width.

## Asset inventory

All images are committed under `docs/`; total media size is approximately 1.4 MiB across 34 files.

### Screenshots (`docs/screenshots/`, WebP)

| Path | Dimensions | Content and notes |
| --- | --- | --- |
| `overview/desktop.webp` | 1280×720 | Collapsed island over the Cloud desktop with workspaces and tray. Real capture. |
| `overview/launcher.webp` | 1280×720 | Apps launcher open in the island; installed apps shown. Real capture. |
| `overview/clipboard.webp` | 1280×720 | Native Omarchy clipboard manager with demo entries only. Host integration. |
| `island/notifications-collapsed.webp` | 760×180 | One collapsed demo notification in the island. |
| `island/notifications-expanded.webp` | 760×265 | Expanded demo notification stack in the island. |
| `panels/calendar.webp` | 720×459 | Calendar panel inside the notch. Demo date reflects capture date. |
| `panels/weather.webp` | 720×231 | Weather panel, demo San Francisco location. |
| `panels/audio.webp` | 720×414 | Audio panel; device rows pixelated. |
| `panels/network.webp` | 720×362 | Network panel; SSID, IP, gateway and known networks pixelated. |
| `panels/bluetooth.webp` | 720×214 | Bluetooth panel; device rows pixelated. |
| `panels/display.webp` | 720×370 | Display brightness, text size and scale controls. |
| `panels/power.webp` | 720×457 | Battery history, charge limit and power profiles. Read-only capture. |
| `panels/world-clock.webp` | 720×551 | World clock panel for configured demo cities. |
| `panels/agents.webp` | 720×365 | Agents usage panel and creation-flow shortcuts. |
| `panels/system-monitor.webp` | 720×634 | Optional embedded third-party dashboard, read-only. |
| `settings/theme-switcher.webp` | 1280×720 | Native Omarchy image-picker theme picker. Host integration, not a Stark replacement. |
| `themes/cloud.webp` | 1280×720 | Calendar open in Cloud. |
| `themes/tokyo-night.webp` | 1280×720 | Calendar open in Tokyo Night. |
| `themes/catppuccin.webp` | 1280×720 | Calendar open in Catppuccin. |
| `themes/nord.webp` | 1280×720 | Calendar open in Nord. |
| `themes/catppuccin-latte.webp` | 1280×720 | Calendar open in light Catppuccin Latte. |
| `themes/rose-pine.webp` | 1280×720 | Calendar open in light Rose Pine. |
| `widgets/visualizer-notch.webp` | 600×128 | Top-bar close-up with five visualizer bars, clock and weather icon. |

### Animations (`docs/animations/`, GIF)

| Path | Dimensions | Frames / fps | Content |
| --- | --- | --- | --- |
| `visualizer.gif` | 600×128 | 36 / 12 | Visualizer bars moving with locally generated demo audio. |
| `launcher.gif` | 640×480 | 57 / 12 | Apps launcher opening from the notch and closing. |
| `notifications.gif` | 576×288 | 78 / 15 | Three demo notifications arriving and expanding in the island deck. |

### Brand and repository assets (`docs/assets/`)

| Path | Dimensions | Purpose |
| --- | --- | --- |
| `stark-mark.svg` | vector | Stark notch/five-bar mark used in the README. Original project artwork, not a screenshot. |
| `social-preview.png` | 1280×640 | Project social-preview graphic composited over the real Cloud desktop capture with the brand mark and feature text. |
| `badges/release.svg` | 141×26 (static) | Release badge: `0.1.0-rc`. |
| `badges/target.svg` | 169×26 (static) | Target badge: Omarchy 4.6.x. |
| `badges/shell.svg` | 183×26 (static) | Quickshell 0.3.2. |
| `badges/compositor.svg` | 134×26 (static) | Hyprland 0.57.x. |
| `badges/license.svg` | 169×26 (static) | GPL-3.0-only. |
| `badges/status.svg` | 211×26 (static) | Status: island experimental. |

Badges are static project SVGs describing the validated release candidate status honestly; they are not live download or CI counters.

## Provenance and license notes

- All shell captures were made from the project's own Stark installation on Omarchy 4.6.1-1; Omarchy is MIT-licensed and its theme wallpapers/fonts remain subject to their upstream terms. Stark's integration code is GPL-3.0-only; see [`THIRD_PARTY_NOTICES.md`](../THIRD_PARTY_NOTICES.md) and [`licenses/`](../licenses/).
- The third-party System Monitor panel retains its MIT notice; see [`packaging/upstreams.lock.json`](../packaging/upstreams.lock.json).
- Native Omarchy interfaces (clipboard manager, theme picker, calendar/panels services, wallpaper/theme artwork) are shown as host integrations. They are not presented as Stark-originated UI.
- The showcase does not prove runtime acceptance on every hardware/desktop configuration. The status remains **0.1.0 release candidate, pending clean-account graphical acceptance**; validation details live in [`VALIDATION.md`](VALIDATION.md) and [`TESTING.md`](TESTING.md).
