# Maintaining a Stark compatibility release

## Ownership boundaries

Omarchy supplies the compositor integration, native services, plugin registry, default widgets, OS updater, migrations and package manager. Generated copies keep their Stark IDs and native `omarchy.clonedFrom` relationships. The Stark repository owns the island geometry, panel bridge, UI overrides, optional resources and the approved integration patches. Applications keep their own settings. No service, timer, compositor binding or login entry is installed by the maintenance feature.

The live hook is a small standalone shell file at `~/.config/omarchy/hooks/post-update.d/stark-shell-post-update`. It needs neither the repository nor Python. Under the account's private state directory it creates one directory per wrapper run, or one reusable `manual` marker. Direct OS updates leave the marker pending until the operator confirms the outcome. The integrated path pairs a fresh random run ID with the foreground official process exit status. A reboot before the wrapper returns is an unconfirmed outcome.

## Porting an upstream fix

1. Compare the upstream commit and current Arch package with the lockfile. Use `python3 tools/check_upstream.py` for the installed package. Pass `--omarchy DIRECTORY` for a candidate official source tree. The scheduled workflow also checks the Vyntaris reference files and the third-party monitor's source inventory. A changed public development branch is an early warning. The installed package determines deployment compatibility.
2. Identify functional changes separately from appearance, focus, animation and layout changes. Port functional fixes into the smallest existing patch that needs them. Preserve the established Stark design and update license notices and provenance. Do not deploy an entire upstream visual refresh as a dependency update.
3. Update `packaging/upstreams.lock.json` with the reviewed source inputs and generated file hashes. Update the affected manifest's version independently. Update `packaging/compatibility.json` with that version and the new component content ID. In `stark_compat.py`, `content_id(component_files(component))` hashes the sorted mapping of output paths to SHA-256. `tree_id(path)` fingerprints an entire upstream directory or the bytes of a shared file. Additions and removals affect directory fingerprints.
4. Record a transition for each deployed content ID you have tested. Write the review reference, the functional classification and both decisions about design and contract compatibility. Test rollback on the new host before adding `rollback_verified`. A changed local QML or JS file reached by an incoming change requires its own tested live SHA-256 under `local_design_inputs`. A successful text merge is insufficient evidence of preserved appearance.
5. Keep the same contract number only if all previously supported dependents can run alongside either version. Each panel lists the host contracts it requires. A transition requiring simultaneous incompatible changes across plugin roots is deferred. Omarchy scans independent directories and offers no cross-plugin atomic activation interface.
6. Run the checks below in an isolated environment. Test the official updater separately in a disposable Omarchy system before advertising support for a new host version. Publish versioned, reviewed source. End-user hooks never advance Git branches.

A schematic transition looks like this. Replace the placeholders with real reviewed hashes and a review reference. The repository currently ships only its baseline and deliberately approves no future transitions.

```json
{
  "from": "OLD_COMPONENT_CONTENT_ID",
  "to": "NEW_COMPONENT_CONTENT_ID",
  "classification": "functional",
  "design_verified": true,
  "same_host_contract": true,
  "rollback_verified": true,
  "review": "Reviewed commit or pull request"
}
```

A transition can include `settings`, a list of objects with `key`, `from`, and `to`. Each applies only to an existing option on a uniquely identifiable plugin entry. The manager keeps absent options implicit and leaves already updated values alone. An independently edited value blocks publication. Placement, identity and enablement are outside this mechanism. Lists are atomic. Record only migrations that keep the verified design.

## Publication sequence

The manager locks the Stark receipt and coordinates live writes with Omarchy's update lock. Inside temporary staging it reconstructs and validates the vendor candidate, merges it with the deployed plugin, and validates the result again. A local-only path colliding with a new packaged file blocks that plugin. Ordinary preferences never have to be reconstructed from a template.

Before publishing, Stark records a durable journal, copies previous managed bytes into a private content store and builds a replacement directory on the plugin filesystem. Linux `renameat2(RENAME_EXCHANGE)` switches an existing plugin in one operation. Per-plugin commits keep the host contract stable. A registry or IPC failure rolls the plugin back. An unexpected edit causes a reported conflict and keeps recovery material. A process killed after the exchange leaves a complete plugin directory visible and a pending journal that must be recovered before further changes. There is no recovery daemon.

Run `./install.sh --recover --dry-run` to identify affected journals. Inspect each journal's `target`, `slot` and expected fingerprints. If a conflict is reported, copy the user's later edit to a private location before resolving which generation should stay. Do not delete a transaction directory to bypass recovery. If a newer host cannot load an earlier generation, use Omarchy's native plugin management to select the native bar explicitly after preserving your layout.

## Verification

```bash
python3 -B tools/check.py
python3 -B tools/check_upstream.py
PYTHONDONTWRITEBYTECODE=1 ./tests/run.sh
```

These commands check the release metadata, compare local upstream source and run lifecycle tests. The Qt test uses an offscreen software surface, a private home, unavailable D-Bus addresses and test service bindings. It exercises the shipped shape and island host, including menu, calendar, audio, weather and Bluetooth notice behavior. Hardware-backed services, the complete Quickshell session and boot verification require a disposable Omarchy login. The CI job requires ShellCheck. Locally the runner reports when optional Qt, Node or lint tools are absent.
