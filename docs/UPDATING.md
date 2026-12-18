# Updating Stark Shell

Omarchy maintains the OS, package dependencies, shell services and migrations. Stark maintains enrolled user plugins from the local, reviewed checkout. Run these commands as your desktop user in the repository. There is no background worker.

## Choose what to enroll

For a new account, use the existing `./install.sh` profiles. An existing prototype needs an adoption report first. Keep this report private. It can contain local code, city settings and other preferences.

```bash
./update.sh --adoption-report | less
./update.sh --adoption-report --components island,launcher | less
```

The first command compares every release plugin. The second compares the chosen components and their dependencies. The diff runs from the generated package to the live plugin. The report lists manifest changes, code differences, personal files, actual placement and corresponding native defaults. The JSON form, `./update.sh --adoption-report --json`, includes the complete file inventory.

Read the report and copy its 64-character review token. Use the same component selection throughout. For example, to enroll the island and launcher, replace REVIEW_TOKEN below with the token from the second report.

```bash
./update.sh --adopt REVIEW_TOKEN --components island,launcher --dry-run
./update.sh --adopt REVIEW_TOKEN --components island,launcher
./update.sh --enroll-hook --dry-run
./update.sh --enroll-hook
./update.sh --status
```

The preview checks the running environment and validates both the release output and the live manifest. Adoption records a private receipt, pristine merge bases and the original live bytes and modes. It leaves the plugin directories, activation state and settings in place. A changed selection, file or relevant setting requires a new report. Local-only paths stay yours. The dock has no release entry and cannot be enrolled. Omit `--components island,launcher` on both adoption commands to use an all-plugin token. Hook enrollment is separate and refuses a filename collision.

## Run an update

```bash
./update.sh --dry-run
./update.sh
./update.sh --components visualizer
./update.sh --with-omarchy
```

The first command stages and validates enrolled components without publishing them. The second applies eligible updates from the current checkout. The third limits the work to the visualizer. A selected panel also checks its island dependency. A deferred plugin produces a nonzero exit status and names the reason. Independent eligible plugins can still complete.

The last command takes a private, pre-OS backup and invokes the official interactive `omarchy update`. It requires the enrolled hook. For this invocation, Stark needs the official process to exit successfully and the hook to have recorded its unique run identifier. A cancelled prompt, a missing hook, a reboot before the wrapper returns, or a later failure leaves the run unconfirmed. Complete or inspect the official update before continuing. Omarchy owns reboots and system recovery.

You can also update from Omarchy's menu or use `omarchy update` directly. The user hook only creates a pending marker, even if it fires twice. It runs before the AUR and boot checks. A direct run gets no Stark pre-OS checkpoint. After checking the official outcome, use:

```bash
./update.sh --status
./update.sh --dry-run
./update.sh --confirm-system
```

The final command records **your confirmation** and performs the compatibility check. It does not verify boot files or repair a failed OS transaction. Re-running the integrated command is an alternative when the outcome is uncertain. Keep a separate regular backup of your home directory.

## Release compatibility and design

The compatibility catalog records a per-plugin version, exact output identity, native source directory inventory and required host contracts. Shared shell, service and UI changes trigger review. Unchanged files are reconstructed from the installed Omarchy package. A reviewed transition must specify the exact old and new output IDs, identify its functional purpose, verify the Stark design and retain the same host contract. Visual-only, mixed/unreviewed and cross-contract changes are deferred. Maintainers port only the functional portion of mixed upstream changes and test it before releasing a new catalog.

The public checkout is updated separately. Check `git status` first and obtain a reviewed release. Use `git pull --ff-only` only on a clean tracking branch you intend to update. The hook never downloads code. A weekly read-only GitHub Actions job compares upstream sources. A failed job is a review signal. It cannot publish code or update a desktop.

## Local changes, generations and recovery

Each publication stages a complete plugin and preserves its local-only files. JSON dictionaries merge field by field. Lists are indivisible, and text files use Git's three-way merge. Binary collisions, competing edits to one setting, new files colliding with a local file, missing merge bases, or incompatible host interfaces defer the plugin. The candidate must pass native manifest validation. Publication uses Linux atomic directory exchange. Afterward Stark checks registry discovery, enabled/disabled state and shell IPC. Ordinary updates never re-enable or reposition widgets. Only an explicitly reviewed migration may change an existing, uniquely identified plugin option.

```bash
./update.sh --rollback visualizer --dry-run
./update.sh --rollback visualizer
./install.sh --recover --dry-run
./install.sh --recover
```

The first pair previews and restores the previous generation of that plugin. It checks host compatibility and retains later user edits on conflict. The second pair inspects and recovers an interrupted transaction. Inspect retained conflicts before retrying. A generation containing the other side of a swap stays available during recovery. Each plugin publishes independently, and transitions requiring simultaneous changes across multiple plugins are deferred.

Backups live in `$XDG_STATE_HOME/stark-shell`, normally `~/.local/state/stark-shell`. The receipt is `state.json`. The `transactions` directory contains journals and pre-update checkpoint manifests, `objects` holds private content indexed by SHA-256, and `generations` holds per-plugin rollback records. The checkpoint maps each original path to its mode and object hash. For manual recovery, inspect the object under `objects/<hash>` alongside the current file. Restore only the affected Stark file after reviewing later edits. Restoring an entire old `shell.json` may undo a valid Omarchy migration.

## Leaving the lifecycle

```bash
./update.sh --remove-hook
./uninstall.sh --dry-run
./uninstall.sh
```

The first command opts out of notifications about OS updates. The uninstaller removes receipt-owned additions and restores pre-adoption files where safe. Unknown files survive. A changed owned file or competing settings edit is reported. Keep backups until you have verified recovery.

## Limits

- Tested against Omarchy 4.5.0-3. The manager also checks Quickshell and Hyprland versions and specific host interfaces. A new version in the same family can still require review.
- Stark cannot freeze the rendering of an updated system Qt or Omarchy theme. Shared interface fingerprints defer Stark updates for review, and the existing live plugins continue using the installed host.
- Plugin publication requires a Linux filesystem supporting atomic directory exchange on the same mount as the plugin directory. Symlinked or Git-managed prototype roots need manual review. Three-way text merging requires Git. The hook has no network or runtime dependency on the checkout.
- The hook runs for the account that performs the official update. Another account or a package operation outside the Omarchy updater does not trigger it. A later explicit Stark check still compares the actual installed files.
- Manifests, IPC and offscreen visual tests do not certify every compositor and device interaction. Before releasing a new host contract, use a disposable full Omarchy session with the relevant hardware or services.
