# Validation evidence

These results distinguish static/package checks from actual graphical runtime
acceptance.

## Omarchy 4.6.1 merge — 2026-12-19

| Check | Result |
| --- | --- |
| JSON/package consistency | 22 JSON documents, 15 plugin blueprints, source/output references, overlay hashes and font hashes checked |
| Upstream inventory checks | All 15 components matched installed `/usr/share/omarchy` and extracted Omarchy 4.6.1-1 package sources |
| Isolated lifecycle and bootstrap tests | 88 Python unittest cases passed using temporary HOME/state paths and mocked native commands |
| Media focus regressions | 6 cases passed using Node.js |
| Bluetooth event regressions | 16 cases passed using Node.js |
| Bash syntax | Entry, test and post-update hook scripts passed `bash -n` |
| ShellCheck | Not installed in this local environment; CI still requires it |
| Lua/Python syntax | Optional animation module passed `luac -p`; 17 Python tool/test files compiled |
| Native Omarchy validator | All 15 materialized plugins (14 standard plus opt-in notifications) passed `omarchy plugin validate` through `stark_manager.py build` |
| QML syntax | Qt's `qmlformat` parser accepted all 61 materialized QML files without editing them |

## Historical validation — 2026-11-17

### Completed

| Check | Result |
| --- | --- |
| Isolated lifecycle tests | 33 passed, using temporary HOME/config/state and mocked native commands |
| Media focus regressions | 6 cases passed using Node.js |
| Bash syntax | install, update, uninstall and test runner passed |
| ShellCheck | 0.11.0, entry/test scripts and the bundled sensor-discovery helper passed |
| Lua syntax | Optional animation module passed `luac -p` |
| JSON/package consistency | 19 JSON documents, 14 blueprints, source/output references and font hashes checked |
| Native Omarchy validator | All 14 complete materialized plugins passed `omarchy plugin validate` |
| QML syntax | Qt's `qmlformat` parser accepted all 53 materialized QML files, without editing them |
| Real environment detection | Omarchy 4.5.0-3; Quickshell 0.3.2, revision 2b4501a282689792b62e94f3fb30d8f512324fe6; Hyprland 0.56.2 |
| Existing prototype protection | Real-account dry run refused the unmanaged `stark.visualizer` folder, as intended |
| Prototype preservation | All recorded prototype file hashes were unchanged after development |
| Vyntaris provenance | Original visualizer, bars, shape and slant files matched the recorded upstream commit |

Lifecycle tests cover fresh/repeated/selective install, missing optional CAVA,
unsupported versions/interfaces, existing configuration preservation, unmanaged
collisions, upgrades/removal of obsolete owned files, activation/reload failures,
rollback/recovery, safe uninstall, manual file/list/include conflicts, symlinks,
font integrity, absent initial config, original configuration modes, and invalid initial JSON rejection.

ShellCheck was run from a temporary downloaded official release, not installed as
a system package. Tests invoke mock Omarchy/Hyprland/font-cache commands; they do
not restart the development desktop. Build/manifest/QML checks read the real
installed Omarchy sources but do not activate the generated plugins.

## Not yet verified for this packaged release

- A real fresh-account installation, reboot, upgrade and uninstall cycle.
- Graphical keyboard navigation, focus, popout switching, drag/rearrangement,
  transparency modes and service-backed widgets under the packaged island.
- Multiple monitors, mixed scaling, panel placement on non-top bars, or ARM hardware.
- Runtime CAVA failure/recovery, lock/unlock, multiple simultaneous MPRIS players,
  and title matching across browser profiles/languages in a clean account.
- Font rendering/fallback on devices without the prototype's Nerd Font setup.
- Automatic compatibility with later Omarchy, Quickshell or Hyprland releases.

The historical prototype was exercised interactively during development; that is
not substituted for a clean-account test of this packaging. QML parsing and native
manifest validation do not prove service behavior or graphical runtime correctness.

## Clean-account acceptance checklist

1. Snapshot a disposable Omarchy 4.6.1-1 VM or use a separate test account.
2. Verify default keybindings and baseline clipboard/reminders before installation.
3. Preview and install only `visualizer`; confirm the native bar, tray, service
   widgets and existing layout/settings remain operational.
4. Test CAVA, fallback without CAVA, pause/resume and lock/unlock.
5. Install `island,launcher,calendar,audio,network,bluetooth,display,battery`.
6. Exercise keyboard navigation, Escape, click-outside dismissal, panel switching,
   dragging widgets, all bar background modes and both native/custom service widgets.
7. Test mixed monitor scaling and move the bar away from the top to check fallback.
8. Change unrelated configuration; update twice and confirm no duplicate entries.
9. Introduce a managed-file edit and verify conflict retention; resolve it.
10. Preview/uninstall and verify restoration of the prior bar, layout and shortcuts.
11. Record versions, logs and release screenshots before promoting the island default.

## Targeted follow-up — 2026-11-18

With `bar-off` enabled, the live prototype's menu was summoned into a temporary
top-center island. The bar widgets remained hidden; closing the menu reduced the
island's target depth to zero and preserved the hidden-bar flag. The corresponding
packaged island and launcher rebuilt and passed native validation and QML parsing.
This targeted check does not replace the full clean-account release acceptance
matrix above.

The menu-height follow-up was measured in both states: 380 px width and 544 px
expanded depth with the bar enabled and disabled. The initial enabled-bar state
was restored after testing. The menu uses the same layout height budget while
the hidden-bar island still draws from the screen edge.

## Shared background follow-up — 2026-11-26

The live menu was visually checked in transparent mode. The live calendar was
checked in glassy and opaque modes. All used the shared island host; the original
`none` background was restored and test panels were closed. The packaged host
uses the saved bar mode directly, avoiding delayed transparency initialization.

## Bluetooth connection notices — 2026-11-27

Preview events were verified on the live shell: 320 x 74 px notice, 3.5-second
auto-dismiss, delivery after an open menu closes, and operation with the bar hidden.
The original bar state was restored. Startup did not announce existing devices.
The tracker was checked through its read-only IPC status. No radio toggle or
manual device disconnection was used for testing; a real disconnect/reconnect
cycle remains unverified.

Thirteen Node regression cases cover startup suppression, new/repeated/reconnected
devices, simultaneous connections, renames, QML array-like collections, malformed
objects, deduplication, bounded names, markup-shaped input and plain-text sinks.
The affected island and Bluetooth plugins pass native validation and five changed
QML files pass Qt syntax parsing.
