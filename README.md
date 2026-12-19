<div align="center">

<img src="docs/assets/stark-mark.svg" width="76" alt="Stark Shell mark">

# STARK SHELL

**An optional expanding island for Omarchy.**

Quickshell plugins for the shell Omarchy already runs — no second desktop, no second shell.

<p>
  <a href="CHANGELOG.md"><img src="docs/assets/badges/release.svg" alt="Release 0.1.0-rc"></a>&nbsp;
  <a href="docs/INSTALL.md"><img src="docs/assets/badges/target.svg" alt="Target Omarchy 4.6.x"></a>&nbsp;
  <img src="docs/assets/badges/shell.svg" alt="Quickshell 0.3.2">&nbsp;
  <img src="docs/assets/badges/compositor.svg" alt="Hyprland 0.57.x">&nbsp;
  <a href="LICENSE"><img src="docs/assets/badges/license.svg" alt="License GPL-3.0-only"></a>&nbsp;
  <a href="docs/VALIDATION.md"><img src="docs/assets/badges/status.svg" alt="Status: island experimental"></a>
</p>

<p><sub><a href="#overview">Overview</a> · <a href="#visual-tour">Visual tour</a> · <a href="#architecture">Architecture</a> · <a href="#install">Install</a> · <a href="#configuration">Configuration</a> · <a href="#keybindings">Keybindings</a> · <a href="#plugins-and-host-integrations">Plugins</a> · <a href="#troubleshooting">Troubleshooting</a></sub></p>

</div>

<a href="docs/screenshots/overview/launcher.webp">
  <img src="docs/screenshots/overview/launcher.webp" alt="Stark Shell running on Omarchy 4.6.1: the expanding island is open to the keyboard Apps launcher in the Cloud theme" width="100%">
</a>

<p align="center"><sub><strong>Live desktop capture</strong> — Omarchy 4.6.1-1 · Quickshell 0.3.2 · Hyprland 0.57.2 · Cloud theme · Apps launcher open.</sub></p>

> [!IMPORTANT]
> **0.1.0 is a release candidate, pending clean-account graphical acceptance.** Minimal mode adds only the media visualizer to Omarchy's native bar. The island and its integrated panels are explicit opt-ins and remain experimental until runtime acceptance is complete. Static validation and lifecycle evidence are in [docs/VALIDATION.md](docs/VALIDATION.md).

> [!NOTE]
> **About these captures.** Every screenshot and animation on this page is a real capture of the running Stark installation on Omarchy 4.6.1-1. Notifications, clipboard entries, visualizer audio and weather use demo data. Network identifiers (SSID, IP address, gateway, known networks), Bluetooth device names and audio-device names are irreversibly redacted, and raw captures never enter Git. Native Omarchy surfaces — such as the clipboard manager and theme picker — are labeled as native host integrations. The Wi-Fi QR panel is deliberately not shown: it always reads the live connected network and can expose real credentials. Capture method and provenance: [docs/SHOWCASE.md](docs/SHOWCASE.md).

## Contents

[Overview](#overview) · [Visual tour](#visual-tour) · [Architecture](#architecture) · [Requirements](#requirements) · [Install](#install) · [Configuration](#configuration) · [Keybindings](#keybindings) · [Plugins and host integrations](#plugins-and-host-integrations) · [Updating](#updating) · [Uninstall](#uninstall) · [Troubleshooting](#troubleshooting) · [Contributing](#contributing) · [Credits](#credits) · [License](#license)

## Overview

Stark Shell is a portable, reversible set of [Omarchy](https://github.com/omacom/omarchy) Quattro plugins built on Omarchy's existing Quickshell process, services, widgets and shortcuts. It does not install another desktop, replace the compositor or launch a second shell.

- **Minimal by default.** The first installation adds only the five-bar media visualizer to the native Omarchy bar. It hides when media is paused or the screen is locked.
- **An island when you want one.** Selecting `island` replaces the bar with an optional expanding notch that hosts the launcher, panels and an opt-in notification deck. Native widget placement, drag-and-drop, bar modes and service routing are preserved.
- **Native underneath.** Calendar, audio, network, Bluetooth, display, power, weather, world clock, agents, Wi-Fi QR and notifications adapt Omarchy's own services and plugins. System Monitor is an embedded third-party dashboard. Stark installs no replacement keybindings.
- **Reversible by construction.** Dry runs, version/source gates, managed copies, transactions, receipts, rollback and conflict-aware uninstall are part of the installer. Unrelated settings stay yours.

The removed prototype control center and dock redesign are **not shipped**. Omarchy's native dock remains the dock.

## Visual tour

### Desktop and native clipboard

The collapsed island sits in Omarchy's top bar beside workspaces, media and status indicators and the tray. The clipboard manager is Omarchy's own native overlay, shown here with a temporary demo history to confirm it stays available alongside Stark.

<table>
<tr>
<td width="50%" valign="top">
<a href="docs/screenshots/overview/desktop.webp"><img src="docs/screenshots/overview/desktop.webp" alt="Stark Shell desktop at rest: collapsed central island, workspaces on the left, status icons and clock on the right over a Cloud-theme wallpaper" width="100%"></a><br>
<sub><strong>Desktop at rest.</strong> The island stays collapsed in the notch; workspaces, tray and status widgets keep their native placement.</sub>
</td>
<td width="50%" valign="top">
<a href="docs/screenshots/overview/clipboard.webp"><img src="docs/screenshots/overview/clipboard.webp" alt="Omarchy's native clipboard manager open over the desktop, listing only demo clipboard entries" width="100%"></a><br>
<sub><strong>Native clipboard manager.</strong> Omarchy's own <code>SUPER + CTRL + V</code> overlay is not replaced by Stark. Demo entries only.</sub>
</td>
</tr>
</table>

### Island and launcher

With the island selected, the top bar becomes a full-width bar with a sloped central notch. Calling the Apps menu expands that notch into a keyboard-driven launcher; `Escape` or dismissing it collapses the bar again. Panels share the same host surface, while non-top bars fall back to normal popups.

<table>
<tr>
<td width="50%" valign="top">
<a href="docs/animations/launcher.gif"><img src="docs/animations/launcher.gif" alt="Animation of the Stark island opening into the Apps launcher and collapsing again" width="100%"></a><br>
<sub><strong>Launcher open and close.</strong> The island expands from the notch; the Apps list is keyboard-selectable. Installed apps shown.</sub>
</td>
<td width="50%" valign="top">
<a href="docs/animations/notifications.gif"><img src="docs/animations/notifications.gif" alt="Animation of demo notifications arriving in the Stark island and expanding into a stacked deck" width="100%"></a><br>
<sub><strong>Notification deck.</strong> Opt-in <code>stark.notifications</code> turns Omarchy's source-grouped notifications into notch cards. Demo alerts shown.</sub>
</td>
</tr>
</table>

<table>
<tr>
<td width="50%" valign="top">
<a href="docs/screenshots/island/notifications-collapsed.webp"><img src="docs/screenshots/island/notifications-collapsed.webp" alt="The Stark island showing a single collapsed notification toast about playback resuming" width="100%"></a><br>
<sub><strong>Collapsed toast.</strong> A new alert sits inside the notch, leaving the rest of the desktop untouched.</sub>
</td>
<td width="50%" valign="top">
<a href="docs/screenshots/island/notifications-expanded.webp"><img src="docs/screenshots/island/notifications-expanded.webp" alt="The Stark island expanded into a stack of three demo notifications" width="100%"></a><br>
<sub><strong>Expanded stack.</strong> Hovering or keyboard control fans the stack open for reading, actions and dismissal.</sub>
</td>
</tr>
</table>

### Visualizer

The visualizer is the one component installed by Minimal mode. It reads a 32-value audio stream into five theme-colored bars beside the clock, uses CAVA when available, and falls back to PipeWire output peaks when CAVA is absent. It appears only while an MPRIS player reports playback and the screen is unlocked; silent output can produce only minimal bars.

<p align="center">
<a href="docs/animations/visualizer.gif"><img src="docs/animations/visualizer.gif" alt="Animated close-up of the Stark bar: the clock, weather icon and five theme-colored visualizer bars moving with audio" width="720"></a><br>
<sub><strong>Live visualizer capture.</strong> A locally generated demo track played through a temporary, silent null sink. No real audio output or private media is shown.</sub>
</p>

<table>
<tr>
<td width="50%" valign="top">
<a href="docs/screenshots/widgets/visualizer-notch.webp"><img src="docs/screenshots/widgets/visualizer-notch.webp" alt="Still close-up of the collapsed Stark bar with clock, weather icon and five theme-colored visualizer bars" width="100%"></a><br>
<sub><strong>The collapsed bar.</strong> Visualizer, clock and weather share the notch while workspaces and status icons stay at the edges.</sub>
</td>
<td width="50%" valign="top">

**How it behaves**

- Five bars from a 32-value stream; CAVA for spectrum, PipeWire output peaks as fallback.
- No microphone capture, external telemetry or network streaming.
- Clicking focuses a uniquely matching media window, including dedicated web apps. Browser tab selection is not implemented; ambiguous matches are not guessed.
- `omarchy-shell stark.visualizer status` reports playback and backend state.

</td>
</tr>
</table>

### Panels

With the island selected, Stark can host eleven integrated panels. Each keeps its native controller, keyboard controls and lifecycle, but is reparented into the shared notch surface while the top bar is hosting it. Ten are shown below. The eleventh, Wi-Fi QR, is omitted from screenshots because it always encodes the live connected network.

<table>
<tr>
<td width="50%" valign="top">
<a href="docs/screenshots/panels/calendar.webp"><img src="docs/screenshots/panels/calendar.webp" alt="Stark calendar panel showing December 2026 inside the expanded notch" width="100%"></a><br>
<sub><strong>Calendar</strong> — native clock and month view, revealed at a stable width with week numbers and year progress.</sub>
</td>
<td width="50%" valign="top">
<a href="docs/screenshots/panels/weather.webp"><img src="docs/screenshots/panels/weather.webp" alt="Stark weather panel showing 47 degrees Fahrenheit and a three-day forecast for San Francisco" width="100%"></a><br>
<sub><strong>Weather</strong> — current conditions and forecast from Omarchy's weather provider. Captured with a temporary demo location (San Francisco).</sub>
</td>
</tr>
<tr>
<td width="50%" valign="top">
<a href="docs/screenshots/panels/audio.webp"><img src="docs/screenshots/panels/audio.webp" alt="Stark audio panel with output and input volume sliders and audio device rows; device identifiers are pixelated" width="100%"></a><br>
<sub><strong>Audio</strong> — output/input levels, device pickers and port state from Omarchy's audio service. Device names are redacted.</sub>
</td>
<td width="50%" valign="top">
<a href="docs/screenshots/panels/network.webp"><img src="docs/screenshots/panels/network.webp" alt="Stark network panel with Wi-Fi metrics, DNS provider choices and known networks; SSID, IP and gateway are pixelated" width="100%"></a><br>
<sub><strong>Network</strong> — connection state, throughput, DNS provider and known networks. SSID, IP address and gateway are redacted.</sub>
</td>
</tr>
<tr>
<td width="50%" valign="top">
<a href="docs/screenshots/panels/bluetooth.webp"><img src="docs/screenshots/panels/bluetooth.webp" alt="Stark Bluetooth panel showing one connected device at 70 percent battery; the device name is pixelated" width="100%"></a><br>
<sub><strong>Bluetooth</strong> — paired and connected devices with battery level; also powers connection notices in the notch. Device name is redacted.</sub>
</td>
<td width="50%" valign="top">
<a href="docs/screenshots/panels/display.webp"><img src="docs/screenshots/panels/display.webp" alt="Stark display panel showing built-in display brightness, text size and scale controls" width="100%"></a><br>
<sub><strong>Display</strong> — brightness, text size and scale for the built-in display.</sub>
</td>
</tr>
<tr>
<td width="50%" valign="top">
<a href="docs/screenshots/panels/power.webp"><img src="docs/screenshots/panels/power.webp" alt="Stark battery and power panel showing charge level, battery history, charge limit and power profiles" width="100%"></a><br>
<sub><strong>Battery and power</strong> — charge state, health and history, charge limit, and power profiles.</sub>
</td>
<td width="50%" valign="top">
<a href="docs/screenshots/panels/world-clock.webp"><img src="docs/screenshots/panels/world-clock.webp" alt="Stark world clock panel listing Kolkata, Tokyo, Los Angeles, New York and London with times and offsets" width="100%"></a><br>
<sub><strong>World clock</strong> — configured cities with local times, day offsets and a shared timeline.</sub>
</td>
</tr>
<tr>
<td width="50%" valign="top">
<a href="docs/screenshots/panels/agents.webp"><img src="docs/screenshots/panels/agents.webp" alt="Stark agents panel showing AI provider usage limits and shortcuts to create themes, plugins, apps and games" width="100%"></a><br>
<sub><strong>Agents</strong> — AI provider usage, limits and pace, plus quick links into Omarchy creation flows.</sub>
</td>
<td width="50%" valign="top">
<a href="docs/screenshots/panels/system-monitor.webp"><img src="docs/screenshots/panels/system-monitor.webp" alt="Stark system monitor panel showing CPU, memory, load, network and disk graphs" width="100%"></a><br>
<sub><strong>System monitor</strong> — optional third-party dashboard embedded in the notch; read-only, with the upstream privileged fan helper disabled.</sub>
</td>
</tr>
</table>

### Themes

Stark hard-codes no palette. Colors, icon tints, typography and wallpaper follow the active Omarchy theme live. Each theme below is captured with the calendar open to show the same island surface reacting to the selected theme.

<table>
<tr>
<td width="50%" valign="top">
<a href="docs/screenshots/themes/cloud.webp"><img src="docs/screenshots/themes/cloud.webp" alt="Stark calendar open in the Cloud theme: warm orange and cream palette over a sunset cloud wallpaper" width="100%"></a><br>
<sub><strong>Cloud</strong> — the theme used for the main captures: warm cream accents over dark cloud tops.</sub>
</td>
<td width="50%" valign="top">
<a href="docs/screenshots/themes/tokyo-night.webp"><img src="docs/screenshots/themes/tokyo-night.webp" alt="Stark calendar open in the Tokyo Night theme: blue-violet accents over a pink mountain and deer wallpaper" width="100%"></a><br>
<sub><strong>Tokyo Night</strong> — cool periwinkle accents over a vivid dusk wallpaper.</sub>
</td>
</tr>
<tr>
<td width="50%" valign="top">
<a href="docs/screenshots/themes/catppuccin.webp"><img src="docs/screenshots/themes/catppuccin.webp" alt="Stark calendar open in the Catppuccin theme: lavender accents over a dark Totoro wallpaper" width="100%"></a><br>
<sub><strong>Catppuccin</strong> — soft lavender accents and deep blue-black surfaces.</sub>
</td>
<td width="50%" valign="top">
<a href="docs/screenshots/themes/nord.webp"><img src="docs/screenshots/themes/nord.webp" alt="Stark calendar open in the Nord theme: pale blue accents over an illustrated snowy city window wallpaper" width="100%"></a><br>
<sub><strong>Nord</strong> — snow-blue accents matched to a cold illustrated wallpaper.</sub>
</td>
</tr>
<tr>
<td width="50%" valign="top">
<a href="docs/screenshots/themes/catppuccin-latte.webp"><img src="docs/screenshots/themes/catppuccin-latte.webp" alt="Stark calendar open in the light Catppuccin Latte theme: pale cream panel over a pastel wavy wallpaper" width="100%"></a><br>
<sub><strong>Catppuccin Latte</strong> — a light theme: the island turns pale and keeps contrast high.</sub>
</td>
<td width="50%" valign="top">
<a href="docs/screenshots/themes/rose-pine.webp"><img src="docs/screenshots/themes/rose-pine.webp" alt="Stark calendar open in the Rose Pine theme: light paper-colored panel over a dark car interior wallpaper" width="100%"></a><br>
<sub><strong>Rose Pine</strong> — a light island surface paired with a dark background.</sub>
</td>
</tr>
</table>

<p align="center">
<a href="docs/screenshots/settings/theme-switcher.webp"><img src="docs/screenshots/settings/theme-switcher.webp" alt="Omarchy's native theme picker showing a carousel of installed themes with Cloud selected" width="820"></a><br>
<sub><strong>Native Omarchy theme picker</strong> — switching themes retints every Stark surface. This picker is part of Omarchy, not a Stark replacement.</sub>
</p>

## Architecture

Omarchy owns the long-lived Quickshell process. Stark supplies normal plugin manifests and QML entry points; the island is a deliberate optional replacement bar derived from the verified 4.6.1-1 native bar.

```text
Omarchy shell / services / default keybindings
  ├─ Native bar (default) ── Stark visualizer
  └─ Optional Stark bar (stark.bar)
       ├─ Native modular widget, drag and layout architecture
       ├─ BarShape + native theme tokens
       └─ NotchHost + per-monitor Bridge
            ├─ Launcher (stark.menu)
            ├─ Calendar / weather / audio / network / Bluetooth / ...
            └─ Shared extra surface for independent panel integrations
```

- **One host process.** No additional Quickshell instance, daemon or compositor binding is installed.
- **Shared notch host.** The bridge targets the focused monitor's top bar. A panel keeps its native controller and open state, reparents its content into the notch surface and hides the original popup while embedded. Non-top bars keep normal popups. Shared sizing, clipping, focus, `Escape` and dismissal belong to the host.
- **Native services stay native.** Clone activation uses Omarchy's own mechanisms and preserves widget placement and per-widget settings. IDs remain stable through `omarchy.clonedFrom` routing.
- **Managed copies and transactions.** Complete plugins are materialized from installed Omarchy sources with exact source/output hashes (`--fuzz=0`), validated with `omarchy plugin validate`, then published as complete directories. The Python manager journals intended writes, keeps private before-images, locks operations and stops on conflicts instead of overwriting your edits.
- **Repository layout.** `overlays/` and `patches/` hold original and adapted QML; `packaging/upstreams.lock.json` is the machine-readable source of truth for all 15 components; `tools/stark_manager.py` handles lifecycle; `hypr/` and `fonts/` are isolated opt-ins; `tests/` holds isolated lifecycle and regression tests.

More detail: [Architecture](docs/ARCHITECTURE.md) · [Upstream tracking](docs/UPSTREAMS.md) · [Maintenance](docs/MAINTENANCE.md).

## Requirements

| Requirement | Supported in 0.1.0 |
| --- | --- |
| Omarchy Quattro | **4.6.x**, built and validated against package **4.6.1-1** |
| Quickshell | **0.3.2** (Omarchy's distributed build) |
| Hyprland | **0.57.x**, Lua configuration for optional animation overrides |
| Core utilities | Python **3.10+**, Bash, `jq`, `patch`, `omarchy`, `omarchy-shell`, `quickshell`, `hyprctl` |
| Optional visualizer backend | CAVA; without it the visualizer falls back to PipeWire peak data |
| Optional font | Shantell Sans, or fontconfig (`fc-cache` / `fc-match`) to install the bundled OFL files |
| Optional Bluetooth power observer | Python GObject introspection bindings (`python-gobject`); falls back to Quickshell's adapter reading |

Compatibility bounds are intentionally narrow: a changed upstream source hash is a review signal, not a file to patch blindly. `omarchy version` is authoritative. See [Requirements and install details](docs/INSTALL.md).

## Install

Run from a local checkout as your normal desktop user. **Never run the installer with `sudo`.**

```bash
git clone https://github.com/stark082/stark-shell.git
cd stark-shell

# Preview, then add only the visualizer to the native bar
./install.sh --mode minimal --dry-run
./install.sh --mode minimal

# Island, launcher, calendar and visualizer, with Shantell Sans
./install.sh --mode standard --fonts --dry-run
./install.sh --mode standard --fonts

# Or open the guided wizard in a terminal
./install.sh --interactive
```

| Mode | Selection |
| --- | --- |
| `minimal` | `visualizer` only; Omarchy's native bar remains |
| `standard` | `island`, `launcher`, `calendar`, `visualizer` |
| `complete` | All 14 standard components in the lock file; `notifications` stays opt-in |
| `custom` | Explicit `--components` list; dependencies are added and shown in the preview |

Examples:

```bash
./install.sh --mode custom --components island,launcher,calendar,audio,visualizer --fonts
./install.sh --components notifications          # explicit opt-in, adds island dependency
./install.sh --mode standard --fonts --install-deps --yes
./install.sh --reactivate                         # re-enable managed components explicitly
```

- **Packages need separate consent.** `--install-deps` displays the exact `omarchy pkg add` command and asks first; `--yes` approves for automation. Dry runs never install packages and report an incomplete preview if prerequisites are missing. Packages added this way are system changes and are not removed by Stark uninstall.
- **No verified remote one-liner yet.** `bootstrap.sh` exists for reviewed release pins once a tagged release is published, but there is no advertised `curl | bash` command for 0.1.0.
- **Unmanaged prototype folders are never adopted or overwritten.** Installation stops safely if unmanaged `stark.*` directories exist. Use a clean Omarchy account/VM, or follow the reviewed [adoption and enrollment flow](docs/UPDATING.md) before installing.
- **Fonts and animations are explicit.** `--fonts` installs/reuses Shantell Sans and applies it to the island. `--animations` adds an isolated Lua module for workspace slide and window-close motion; it changes no keybindings. `--no-reload` defers restarts.

Verify what changed:

```bash
omarchy plugin list
omarchy-shell shell ping
fc-match -f '%{family}\n' 'Shantell Sans'
omarchy-shell stark.visualizer status
```

The installer verifies enabled state before and after restart but cannot prove rendering. Start media to see the visualizer; open the launcher and panels to exercise the island. Full component list: [docs/INSTALL.md](docs/INSTALL.md).

## Configuration

Stark keeps Omarchy's `~/.config/omarchy/shell.json`. It never replaces it with a template.

**Rearrange widgets.** Use Omarchy's bar editor or drag-and-drop. The installer places the visualizer in `centerEnd` so the clock stays centered; move it into the notch with:

```bash
omarchy bar move stark.visualizer --section center
omarchy plugin list
```

**Island styling.** The island reads `bar.stark` from the existing `shell.json`. This is a fragment to merge, not a replacement file:

```json
{
  "bar": {
    "stark": {
      "fontFamily": "Shantell Sans",
      "minimumWidth": 186,
      "notchDepth": 11
    }
  }
}
```

- Colors follow Omarchy's active palette and shell theme tokens. There are no bundled network, weather, audio or monitor identities.
- `--fonts` detects or installs the exact `Shantell Sans` family through fontconfig and merges `fontFamily` with a reversible backup. Omit it to inherit Omarchy's normal font.
- Expanded panels follow the saved bar background mode: `none` is transparent, `glassy` uses the bar's translucent background and blur, and `opaque` uses the theme background.
- The notch uses 180 ms entrance and 120 ms exit transitions through `Style.duration`, respecting Omarchy's animations-off setting.
- With the bar hidden, opening the menu temporarily reveals only the central island at the screen edge; closing it retracts the island and preserves the hidden-bar state.

**Diagnostics.**

```bash
omarchy-shell stark.visualizer status
omarchy-shell stark.visualizer target
omarchy-shell stark.visualizer focus
omarchy-shell omarchy.bluetooth connectionStatus
omarchy-shell stark.integrations previewBluetooth 'Bluetooth notification preview'
omarchy-shell notifications probe
```

**Notifications.** Enabling `stark.notifications` uses Omarchy's clone mechanism to switch the notification service owner. Restart the shell after switching owners and check `omarchy-shell notifications ping`. Grouped cards, quiet policy, history retention, actions and keyboard control remain Omarchy service behavior; Stark only changes where they are presented.

Full details and conflict behavior: [docs/CONFIGURATION.md](docs/CONFIGURATION.md).

## Keybindings

Stark installs **no replacement keybindings**. All shortcuts below come from Omarchy 4.6.x defaults or the showcase system's own `~/.config/hypr/bindings.lua`; native panel bindings automatically reach the Stark-hosted clones.

> On stock Omarchy 4.6.x, `SUPER + SPACE` opens the root menu and `SUPER + ALT + SPACE` opens Apps. The showcase installation overrides those two chords so `SUPER + SPACE` runs `omarchy-menu toggle apps` and opens the Stark Apps launcher shown above. Treat that row as a local override, not a Stark default.

| Binding | Action | Binding | Action |
| --- | --- | --- | --- |
| `SUPER + SPACE` | Apps launcher *(showcase override; stock Apps is `SUPER + ALT + SPACE`)* | `SUPER + SHIFT + SPACE` | Toggle top bar |
| `SUPER + CTRL + A` | Audio panel | `SUPER + CTRL + B` | Bluetooth panel |
| `SUPER + CTRL + D` | Display panel | `SUPER + CTRL + N` | Network panel |
| `SUPER + CTRL + P` | Power / battery panel | `SUPER + CTRL + X` | Agents panel |
| `SUPER + CTRL + ALT + D` | Calendar panel | `SUPER + CTRL + ALT + E` | World clock panel |
| `SUPER + CTRL + T` | Theme menu | `SUPER + CTRL + SPACE` | Background switcher |
| `SUPER + CTRL + V` | Clipboard manager *(native host)* | `SUPER + CTRL + R` | Set reminder *(native host)* |
| `SUPER + comma` | Dismiss, invoke or focus last notification | `SUPER + SHIFT + comma` | Dismiss all notifications |
| `SUPER + CTRL + comma` | Control notifications with the keyboard | `SUPER + SHIFT + ALT + comma` | Open notification history |
| `SUPER + CTRL + ALT + comma` | Toggle Do Not Disturb | `SUPER + CTRL + 1…9` | Bar panels 1–9 on the right |

In notification keyboard mode, `Up`/`Down` select a card, `Return` activates it, a number invokes an action, `Delete` dismisses it and `Escape` leaves keyboard mode. Run `omarchy menu keybindings --print` to see live bindings.

## Plugins and host integrations

Each component is a normal Omarchy plugin with a `stark.*` ID. Dependencies are resolved and displayed automatically; selecting any integrated panel also selects the island.

| Component | Plugin ID | Role |
| --- | --- | --- |
| `visualizer` | `stark.visualizer` | Five-bar media visualizer for the native bar or island; CAVA / PipeWire fallback; media-window focus |
| `island` | `stark.bar` | Optional expanding bar replacement, notch host and shared panel bridge |
| `launcher` | `stark.menu` | Keyboard command menu with island layout and list-based Apps provider |
| `calendar` | `stark.clock` | Date/time label and calendar inside the notch |
| `audio` | `stark.audio` | Output/input volume and device panel |
| `network` | `stark.network` | Wi-Fi status, DNS provider and known networks |
| `bluetooth` | `stark.bluetooth` | Bluetooth devices plus notch connection notices with startup suppression and queued delivery |
| `display` | `stark.monitor` | Brightness, text size and display scale controls |
| `battery` | `stark.power` | Battery health/history, charge limit and power profiles |
| `weather` | `stark.weather` | Forecast panel using the device's existing weather location configuration |
| `world-clock` | `stark.elsewhen` | World clock and globe for configured cities |
| `agents` | `stark.agents` | AI provider usage, limits, pace and prepaid balances |
| `wifiqr` | `stark.wifiqr` | Standalone Wi-Fi QR panel for the connected network *(not shown in captures)* |
| `system-monitor` | `stark.system-monitor` | Optional Harshith 1.5.3 system dashboard, embedded read-only |
| `notifications` | `stark.notifications` | **Opt-in** notification service ownership and grouped notification cards in the notch |

**Native host integrations stay native.** Stark keeps Omarchy's clipboard manager (`SUPER + CTRL + V`), reminders, system tray, idle/lock, media keys, theme menu, background switcher and default shortcuts. The clipboard overlay in the [desktop and native clipboard captures](#desktop-and-native-clipboard) and the theme picker above are Omarchy's own interfaces shown to demonstrate that they keep working; they are not Stark replacements.

**Not shipped:** `stark.dock` and the prototype unified control center are not part of the release. The showcase installation enables the opt-in `stark.notifications` service for the captures above; installs leave it off unless explicitly selected.

## Updating

Updates apply the current reviewed checkout; they do not silently fetch GitHub. Backups, receipts, generations and journals live under `${XDG_STATE_HOME:-~/.local/state}/stark-shell/`.

```bash
./update.sh --dry-run
./update.sh

# Roll back one plugin or recover an interrupted transaction
./update.sh --rollback visualizer --dry-run
./update.sh --rollback visualizer
./install.sh --recover --dry-run
./install.sh --recover

# Compare and explicitly enroll an existing prototype before managing it
./update.sh --adoption-report | less
./update.sh --adopt REVIEW_TOKEN --components island,launcher --dry-run
./update.sh --enroll-hook --dry-run
```

Adoption reports can contain local code, city settings and preferences: keep them private. Per-plugin compatibility decisions, merged settings, generations and the optional pre-OS-update checkpoint are covered in [docs/UPDATING.md](docs/UPDATING.md).

## Uninstall

```bash
./uninstall.sh --dry-run
./uninstall.sh
```

Removal deletes only receipt-owned files and reverses unchanged recorded edits: it restores the prior bar and widget layout, removes only hash-matching font files installed by Stark, and strips the exact optional animation include while keeping unrelated Lua edits. Personal plugins and unrelated settings are preserved.

If any owned file or managed setting was edited, removal stops before deleting anything. Resolve the conflict — or remove all references to Stark IDs yourself and use `./uninstall.sh --keep-config --dry-run` then `./uninstall.sh --keep-config`. Never delete the receipt to force removal. Details: [docs/UNINSTALL.md](docs/UNINSTALL.md).

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Unsupported version or source hash | `python3 tools/stark_manager.py doctor`. Do not force an old patch onto changed shell APIs; see [Updating](docs/UPDATING.md). |
| Installation refuses existing unmanaged plugins | Unmanaged `stark.*` folders are never adopted or overwritten. Use a clean account/VM, or follow the reviewed adoption flow. |
| Visualizer is missing | It only shows during MPRIS playback while unlocked. Play media, then run `omarchy-shell stark.visualizer status`. |
| Clicking the visualizer does not focus the player | Run `omarchy-shell stark.visualizer target`. A uniquely matching MPRIS app and window are required; browser tab selection is not supported. |
| Omarchy is not responding | `omarchy-shell shell ping`, then inspect `quickshell log -p /usr/share/omarchy/shell -t 50 --no-color`; restart if needed with `omarchy restart shell`. |
| Blender or Hyprland animation errors | `hyprctl configerrors`, then `hyprctl reload`. Optional animations require Lua configuration and do not convert legacy `.conf` files. |
| Bluetooth shows off while a device is connected | `omarchy-shell omarchy.bluetooth connectionStatus` shows power source and tracker state. The observer needs `python-gobject`; the widget falls back to Quickshell's adapter. |
| Shantell Sans is absent from Omarchy's font picker | The picker lists monospace fonts; Shantell Sans is proportional. Run `fc-match 'Shantell Sans'`; `--fonts` makes it available and applies it to the island only. |

More: [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md).

## Contributing

Develop in a clean user account or disposable Omarchy VM, and never edit `/usr/share/omarchy`. Preserve native services, clone routing and default keybindings; treat file and IPC text as untrusted; use `Style.duration` for custom motion; keep credentials, device names and personal settings out of the repository.

```bash
./tests/run.sh
python3 tools/check.py
python3 tools/stark_manager.py build --components island,launcher,calendar,visualizer --output .build/review
```

Full review requirements and patch refresh workflow: [docs/CONTRIBUTING.md](docs/CONTRIBUTING.md). Test coverage and the graphical acceptance matrix are in [docs/TESTING.md](docs/TESTING.md) and [docs/VALIDATION.md](docs/VALIDATION.md).

**Regenerate the showcase.** `scripts/capture-showcase.sh` is an optional maintainer helper — never required at runtime. It verifies dependencies and enabled plugins, focuses the empty `showcase` workspace, captures the real session with demo weather, clipboard entries, notifications and locally generated audio, applies irreversible redaction for the reference layout, writes optimized candidates to `.build/showcase-captures/processed/` (gitignored), then restores theme, background, workspace, audio, weather, clipboard and notification state and deletes raw captures unless `--keep-raw` is given. `--no-demo` skips the demo-only surfaces with warnings.

```bash
# Preview dependencies, planned surfaces and skipped items
scripts/capture-showcase.sh --dry-run

# Capture candidates; default output: .build/showcase-captures/processed/
scripts/capture-showcase.sh --themes "Cloud,Tokyo Night,Catppuccin" --animations

# Review candidates, then publish through the completed-demo gate
scripts/capture-showcase.sh --publish-only --dry-run
scripts/capture-showcase.sh --publish-only
```

`--publish-only` copies only completed demo-mode candidates (recorded in `.capture-state`); failed or `--no-demo` runs are refused. Automatic redaction is limited to the validated 4.6.1 layout and default typography/spacing — sensitive panels are skipped with a warning when the layout differs, so review every candidate. See [docs/SHOWCASE.md](docs/SHOWCASE.md) for methodology, privacy rules and the asset inventory.

## Credits

- **[Omarchy](https://github.com/omacom/omarchy)** — desktop, shell, services, native plugins and upstream sources. MIT, © David Heinemeier Hansson. Retained in [licenses/Omarchy-MIT.txt](licenses/Omarchy-MIT.txt).
- **[Vyntaris](https://github.com/vyntaris/vyntaris)** — visualizer, bar-shape and slant reference at verified commit `967cdee5436b85e5a7ce8c6b300dddfddc820e03`. GPL-3.0; provenance in [packaging/vyntaris-provenance.json](packaging/vyntaris-provenance.json).
- **[Omarchy System Monitor](https://github.com/Harshith292002/omarchy-system-monitor)** by Harshith Chennupati — v1.5.3, MIT; adapted by embedding in the notch.
- **[Shantell Sans](https://github.com/google/fonts/tree/main/ofl/shantellsans)** — v1.011, SIL Open Font License 1.1; optional bundled font, unmodified.

Exact component versions, licenses, modified files and hashes: [packaging/upstreams.lock.json](packaging/upstreams.lock.json) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## License

Stark Shell's original distribution and integration code is **GPL-3.0-only**; see [LICENSE](LICENSE). Omarchy-derived portions retain their MIT notices; Vyntaris adaptations retain GPL-3.0 attribution; System Monitor retains its MIT notice; the optional Shantell Sans font is OFL-1.1. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) and [licenses/](licenses/).
