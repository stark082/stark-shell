# Qylock on Omarchy

This guide records a local setup checked on 2026-12-19. The desktop selection
drives the wallpaper, shell font, normal session lock and next greetd login.
The separate Qylock launcher can preview or lock with a different theme.

**Scope.** This repository documents the integration. Its installer does not
ship the Qylock scripts, plugin changes, fonts, themes or greeter package.
The commands below assume those files are already present on the workstation.
Neither a fresh checkout nor the individual theme ZIPs recreate this setup.

## Choose a theme

Open **Qylock Desktop Themes** or the Omarchy theme picker. In a terminal,
run `qylock-home` for an interactive list or select a desktop by name.

```bash
qylock-home list
qylock-home pixel-rainy-room
omarchy theme current
qylock current
```

The example applies **Pixel Rainy Room** through `omarchy theme set`. After the
theme hook runs, the standalone selection reads `pixel-rainyroom`. Two names
differ between the desktop and standalone commands.

| Theme | Desktop ID | Standalone ID | Shell font |
| --- | --- | --- | --- |
| Pixel Dusk City | `pixel-dusk-city` | `pixel-dusk-city` | Pixelify Sans Bold |
| Pixel Coffee | `pixel-coffee` | `pixel-coffee` | Pixelify Sans Bold |
| Pixel Rainy Room | `pixel-rainy-room` | `pixel-rainyroom` | Pixelify Sans Bold |
| Pixel Night City | `pixel-night-city` | `pixel-night-city` | Pixelify Sans Bold |
| Pixel Skyscrapers | `pixel-skyscrapers` | `pixel-skyscrapers` | Pixelify Sans Bold |
| Pixel Sakura | `pixel-sakura` | `pixel-sakura` | Pixelify Sans Bold |
| Enfield | `enfield` | `enfield` | Orbitron |
| Winter | `winter` | `winter` | Orbitron |
| The Last of Us | `the-last-of-us` | `last-of-us` | Outfit Black |
| Clockwork Orbital | `clockwork-orbital` | `clockwork-orbital` | Outfit Black |
| Clockwork Tape | `clockwork-tape` | `clockwork-tape` | Outfit Black |
| Clockwork Neo-Orbital | `clockwork-neo-orbital` | `clockwork-neo-orbital` | Outfit Black |

**Home** is a separate static theme with four stills from Dusk City,
Skyscrapers, Night City and Coffee. Use `omarchy theme set home` to select it.
Choose one of the twelve entries above for motion.

## What changes on each screen

| Surface | How it selects a theme | Behavior outside the twelve themes |
| --- | --- | --- |
| Desktop | Omarchy loads the selected palette and background. The Clockwork plugin watches the desktop ID. | The selected Omarchy background appears without a Clockwork overlay. |
| Bar and menus | The local bar loads the matching font and shares it with the shell. | The local bar falls back to Shantell Sans. |
| Shortcut and idle lock | The local `stark.lock` clone reads the active desktop ID directly. | Omarchy's standard lock design appears. |
| Standalone Qylock | A theme hook copies recognized IDs into the standalone preference. | The last standalone choice stays selected. |
| greetd login | The greeter matches Omarchy's saved login colors to a scene. | An unmatched palette shows the stock logo. |

### Desktop animation and fonts

The first nine themes use silent 1080p H.264 loops played by Omarchy Wallpaper
Engine (`owed.service`). The three Clockwork themes draw live local time over
stills. Orbital uses Night City, Tape uses The Last of Us and Neo-Orbital uses
the pastel artwork. The bottom-layer clock ignores pointer and keyboard input
and hides when the shell locks.

The local `stark.bar/Bar.qml` uses QML `FontLoader` for Pixelify Sans Bold,
Orbitron variable and Outfit Black from its own `fonts/` directory. These
private fonts may be absent from `fc-list`. The local `stark.menu/Menu.qml`
respects an explicit font for one opening and resumes the shared menu font
on the next default opening. The terminal keeps JetBrainsMono Nerd Font.

### Session lock and fingerprint

**Super + Ctrl + L** and the five-minute idle lock still call
`omarchy-system-lock`, which routes to `omarchy-shell lock lock`. The local
`stark.lock` clone adds a backdrop and clock to `LockView.qml`. Omarchy
retains the input field, fingerprint indicator and authentication service.
The native `Service.qml`, `FingerprintModel.js` and `poster.sh` matched the
installed Omarchy originals at the time of the check.

For the standalone design, open **Qylock Themes** or **Qylock Preview**.
Press Escape to close a preview. It never starts authentication.

```bash
qylock list
qylock preview pixel-coffee
qylock set pixel-coffee
qylock current
```

`qylock set` changes only the standalone preference. The next supported
desktop change overwrites it. **`qylock lock` locks the live Wayland session.**
An explicit ID such as `qylock lock clockwork-tape` applies to that lock only.

The standalone adapter waits for Wayland to confirm a secure session lock
before accepting authentication. It uses Omarchy's `omarchy-lock-password`
and `omarchy-lock-fingerprint` PAM profiles separately. It probes enrollment
with `fprintd-list`, retries scanner errors and cancels the other request
on success. Password entry remains available without a reader. The setup
leaves the system PAM files unchanged. Actual fingerprint unlock requires
a working reader and an enrolled finger and remains unverified here.

### greetd login

This workstation uses **greetd**. Changing SDDM themes has no effect on this
login screen. The installed greeter runs as `greeter` from
`/usr/local/share/qylock-greetd/` with its own media and fonts. It can render
before the user's home directory is available.

The greeter matches background, foreground, accent and error colors from
`/var/lib/omarchy/login/colors` against `ui/scene/Layouts.js`. Editing any
of those colors can break a match. The custom launcher tries the stock QML
greeter if the custom QML process exits with an error. Login keeps the
`omarchy-login` PAM service, password UI and Omarchy's `login-session`
command. This change adds no fingerprint support to the login screen.

Run `qylock-greetd check` as the normal desktop user. On this workstation
it reported `Qylock greeter is installed.` If the check instead verifies the
local package and reports the original greeter, activate it with
`qylock-greetd install`, then run the check again. The helper requests
`sudo` for system operations. Run the helper itself as the normal user.

The helper verifies the package hashes and checks four upstream UI files
against the installed Omarchy version. It stages and verifies the system
copy, saves `/etc/greetd/config.toml.before-qylock` on first install and
changes only the greeter executable in `/etc/greetd/config.toml`. It leaves
the running session alone. Check the visuals at the next normal boot.

## Files to maintain

Paths below describe the local installation. The original download and
exported ZIPs are independent of the runtime files.

| Path | Purpose |
| --- | --- |
| `~/.local/bin/{qylock-home,qylock,qylock-greetd}` | Desktop picker, standalone controller and login helper |
| `~/.local/share/applications/qylock*.desktop` | Three application launchers |
| `~/.config/omarchy/themes/<desktop-id>/` | Each desktop's `colors.toml` and `backgrounds/` |
| `~/.local/state/omarchy/current/theme.name` | Active desktop ID watched by the shell plugins |
| `~/.config/omarchy/plugins/` | Local `stark.bar`, `stark.menu`, `stark.clockwork` and `stark.lock` changes |
| `~/.config/omarchy/hooks/theme-set.d/40-qylock-sync` | One-way desktop-to-standalone mapping, including both aliases |
| `~/.config/qylock/theme` | Saved standalone ID |
| `~/.local/share/quickshell-lockscreen/` | Adapted themes, Qt imports, preview, Wayland launcher and authentication shim |
| `~/.local/share/qylock-login/` | Staged greeter, `files.json`, QML scenes and media for the login helper |
| `~/Downloads/Qylock-selected/` | Individual exports, ZIPs, local gallery and preview images |

The local `shell.json` enables `stark.clockwork` and `stark.lock`. The latter
declares `omarchy.lock` as its clone source. Omarchy tracks the disabled
source in `disabledPlugins` and the clone in `cloneSourceRestores`. Use
Omarchy's plugin commands to preserve this relationship.

Before updating Stark Shell, compare local bar and menu changes with the
[maintenance workflow](MAINTENANCE.md). Preserve the font files and edits
when reconciling the plugins. After Omarchy updates, compare the lock clone
with the current upstream service and rerun `qylock-greetd check`. If the
helper reports changed upstream files or a different destination, review
the differences and rebuild the local package before reinstalling.

## Compatibility and checks

The local setup used Omarchy 4.6.1, Hyprland 0.57.2 on Wayland, Quickshell
0.3.2, Qt 6.12.1, Qt Multimedia with FFmpeg and `fzf` for the pickers.
The downloaded themes imported `Qt5Compat.GraphicalEffects`, which was
unavailable here. The installed copies use Qt 6 `MultiEffect` shadows and
`Canvas` gradients. Replacing those files with a raw export can bring back
the import error.

These checks leave the active theme, lock and display manager unchanged.

```bash
omarchy theme current
qylock current
qylock-greetd check
systemctl --user is-active owed.service
for id in stark.bar stark.menu stark.clockwork stark.lock; do
  omarchy plugin validate "$HOME/.config/omarchy/plugins/$id"
done
fprintd-list "$(id -un)"
```

| Check | Result on this workstation |
| --- | --- |
| Theme exports and desktop assets | Twelve ZIPs checked. The nine videos had distinct sampled frames and the three QML clocks advanced. |
| Fonts and input | Offscreen checks covered the twelve font choices, fallback font, standalone password masking and native input focus. |
| Lock and login scenes | All twelve designs rendered offscreen on both surfaces. Playback timers advanced, but the software renderer did not display decoded video frames. Fallback posters were added. |
| Authentication and installation | Mock authentication exercised success, failure and competing requests. The installed greeter passed the package check. The saved login colors matched the active Pixel Skyscrapers desktop. |
| Still to verify live | Video output under Wayland, password unlock, reader enrollment, fingerprint unlock and a complete login after boot. RAM use for the selected themes has not been measured in a live session. |

For a live check, try a video theme and a Clockwork theme, then return to
the preferred desktop. Check the shortcut lock with a known working password
before testing a fingerprint. A standalone preview cannot verify the native
lock or greetd. If a desktop still is visible but the clock is missing,
check `stark.clockwork`. For a motionless video theme, check `owed.service`
and Qt Multimedia playback.

## Roll back individual changes

1. **Login.** Run `qylock-greetd restore` as the normal user, then
   `qylock-greetd check`. The original greeter command returns for the next
   boot. The package stays on disk. If graphical login fails, use a text
   console and run `~/.local/bin/qylock-greetd restore` from the same account.
2. **Session lock.** Run `omarchy plugin disable stark.lock` and confirm
   `omarchy.lock` is enabled with `omarchy plugin list` before relying on
   the lock. This leaves the standalone launcher available.
3. **Desktop.** Select Home or another ordinary theme. To disable the
   live clock overlay independently, run `omarchy plugin disable stark.clockwork`.
4. **Standalone sync.** Move `40-qylock-sync` outside `theme-set.d/` to stop
   future desktop changes from updating the standalone preference.
5. **Fonts and settings.** Compare the bar and menu with the copies under
   `~/.config/omarchy/qylock-fonts-backup-*/`. The earlier shell settings
   and standalone choice are under `~/.config/omarchy/qylock-before-sync-*/`.
   Restore only the relevant changes to preserve later edits.

## Credits

The designs come from [Darkkal44/Qylock](https://github.com/Darkkal44/qylock).
See the local `LICENSE`, each theme's `SOURCE.txt` and the Clockwork
`CREDITS.txt` for code and artwork provenance. Check the individual media
and font licenses before redistributing any assets.
