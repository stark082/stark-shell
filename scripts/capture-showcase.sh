#!/usr/bin/env bash
# Stark Shell showcase capture helper.
#
# Optional maintainer tool: never required at runtime by Stark Shell or its
# plugins. Captures the running Omarchy session into a gitignored work area,
# applies the documented privacy-safe demo data and irreversible redactions,
# optimizes WebP/GIF assets, and restores the session state on exit.
set -euo pipefail

REPO_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
OUTPUT="$REPO_ROOT/.build/showcase-captures"
DRY_RUN=0
PUBLISH_ONLY=0
KEEP_RAW=0
ANIMATIONS=0
DEMO=1
DEMO_WEATHER_NAME="San Francisco"
DEMO_WEATHER_LAT="37.7749"
DEMO_WEATHER_LON="-122.4194"
DELAY="1.2"
MONITOR=""
CAPTURE_THEMES=1
THEMES_CSV="Cloud,Tokyo Night,Catppuccin,Nord,Catppuccin Latte,Rose Pine"
HERO_THEME="" # defaults to the theme active when the script starts

usage() {
  cat <<'EOF'
Usage: scripts/capture-showcase.sh [options]

Capture real Stark Shell surfaces from the running Omarchy session, process
them into README-ready WebP/GIF assets, and restore the session on exit.
Raw captures stay under the output directory (gitignored by default) and are
deleted after a successful run unless --keep-raw is given.

Capture options:
  -n, --dry-run           Check tools/features and print the capture plan only.
  --output DIR            Work/candidate directory (default: .build/showcase-captures).
  --monitor NAME          Monitor to capture (default: focused monitor).
  --delay SECONDS         Settle delay before still captures (default: 1.2).
  --themes LIST           Comma-separated gallery themes; default:
                          Cloud,Tokyo Night,Catppuccin,Nord,Catppuccin Latte,Rose Pine
  --no-themes             Skip the theme gallery and theme switching.
  --animations            Also record launcher, notification and visualizer GIFs
                          (needs ffmpeg + gpu-screen-recorder).
  --no-demo               Do not write demo weather, clipboard or notifications,
                          and do not play visualizer demo audio. Weather, clipboard,
                          notification and visualizer captures are then skipped;
                          other candidates still show your real desktop/panels and
                          cannot be published through --publish-only. Review manually.
  --demo-weather SPEC     Demo weather location as Name|lat|lon
                          (default: San Francisco|37.7749|-122.4194).
  --keep-raw              Keep raw captures under OUTPUT/raw after the run.
                          Raw captures contain private system data: never commit them.

Publishing:
  --publish-only          Copy reviewed, already-processed candidates from
                          OUTPUT/processed into docs/screenshots and
                          docs/animations. Refuses unless OUTPUT records a
                          completed demo-mode capture (OUTPUT/.capture-state).
                          Never captures or copies raw files; it also refuses
                          candidates left by a failed run or --no-demo run.
  -h, --help              Show this help.

Validated layout: Omarchy 4.6.x, Quickshell 0.3.2, scale 1, island (stark.bar)
active, 720 px centred panels. Wallpaper/theme markup is captured live.
Demo mode briefly restarts the shell, then restores the original theme,
wallpaper, workspace, audio, weather, clipboard and notification state and
deletes its state backups on exit.
Requires: bash, python3, jq, ImageMagick 7 (magick), grim, omarchy,
omarchy-shell, omarchy-menu, hyprctl, git. Demo captures also need notify-send,
wl-copy and wl-paste; the visualizer demo needs ffmpeg, pactl, wpctl and
Chromium; animations need ffmpeg and gpu-screen-recorder.
EOF
}

log()  { printf '[showcase] %s\n' "$*"; }
warn() { printf '[showcase] warning: %s\n' "$*" >&2; }
die()  { printf '[showcase] error: %s\n' "$*" >&2; exit 1; }

while (($#)); do
  case "$1" in
    -h|--help) usage; exit 0 ;;
    -n|--dry-run) DRY_RUN=1; shift ;;
    --publish-only) PUBLISH_ONLY=1; shift ;;
    --keep-raw) KEEP_RAW=1; shift ;;
    --animations) ANIMATIONS=1; shift ;;
    --no-demo) DEMO=0; shift ;;
    --no-themes) CAPTURE_THEMES=0; THEMES_CSV=""; shift ;;
    --themes)
      [[ $# -ge 2 ]] || die "--themes needs a comma-separated value"
      CAPTURE_THEMES=1; THEMES_CSV="$2"; shift 2 ;;
    --themes=*) CAPTURE_THEMES=1; THEMES_CSV="${1#*=}"; shift ;;
    --demo-weather)
      [[ $# -ge 2 ]] || die "--demo-weather needs Name|lat|lon"
      IFS='|' read -r DEMO_WEATHER_NAME DEMO_WEATHER_LAT DEMO_WEATHER_LON <<<"$2"; shift 2 ;;
    --demo-weather=*)
      IFS='|' read -r DEMO_WEATHER_NAME DEMO_WEATHER_LAT DEMO_WEATHER_LON <<<"${1#*=}"; shift ;;
    --output)
      [[ $# -ge 2 ]] || die "--output needs a directory"
      OUTPUT="$2"; shift 2 ;;
    --output=*) OUTPUT="${1#*=}"; shift ;;
    --monitor)
      [[ $# -ge 2 ]] || die "--monitor needs a name"
      MONITOR="$2"; shift 2 ;;
    --monitor=*) MONITOR="${1#*=}"; shift ;;
    --delay)
      [[ $# -ge 2 ]] || die "--delay needs a number of seconds"
      DELAY="$2"; shift 2 ;;
    --delay=*) DELAY="${1#*=}"; shift ;;
    *) die "unknown option: $1 (try --help)" ;;
  esac
done

[[ $DELAY =~ ^[0-9]+([.][0-9]+)?$ ]] || die "--delay must be a non-negative number"
[[ -n $DEMO_WEATHER_NAME ]] || die "demo weather name cannot be empty"
[[ $DEMO_WEATHER_LAT =~ ^-?[0-9]+([.][0-9]+)?$ && $DEMO_WEATHER_LON =~ ^-?[0-9]+([.][0-9]+)?$ ]] \
  || die "demo weather latitude/longitude must be numbers"
if (( PUBLISH_ONLY && ! DEMO )); then
  die "--publish-only conflicts with --no-demo"
fi

# Resolve output to an absolute, non-dangerous path without creating it.
[[ -n $OUTPUT && $OUTPUT != "/" && $OUTPUT != "$HOME" ]] || die "unsafe output path"
if [[ $OUTPUT != /* ]]; then
  OUTPUT="$PWD/$OUTPUT"
fi
if [[ $OUTPUT == *"/../"* || $OUTPUT == *"/.." ]]; then
  die "output path must not contain .."
fi

STATE_MARKER="$OUTPUT/.capture-state"

if (( PUBLISH_ONLY )); then
  SOURCE="$OUTPUT/processed"
  # Only publish candidates from a capture that completed in demo mode. This
  # keeps non-demo or failed runs, which may contain live personal data, from
  # being copied into docs/ by automation.
  if [[ ! -f $STATE_MARKER ]] \
      || ! grep -qx 'status=complete' "$STATE_MARKER" 2>/dev/null \
      || ! grep -qx 'demo=1' "$STATE_MARKER" 2>/dev/null; then
    die "refusing to publish: $OUTPUT is not a completed demo-mode capture (see .capture-state); review manually or rerun without --no-demo"
  fi
  if [[ ! -d $SOURCE ]]; then
    die "no processed candidates found at $SOURCE; run a capture first"
  fi
  mapfile -d '' files < <(find "$SOURCE" -type f \( -name '*.webp' -o -name '*.gif' \) -print0 | sort -z)
  ((${#files[@]})) || die "no processed WebP/GIF candidates found at $SOURCE"
  published=0
  for file in "${files[@]}"; do
    rel="${file#"$SOURCE"/}"
    case "$rel" in
      screenshots/*|animations/*) ;;
      *) warn "skipping unexpected candidate $rel"; continue ;;
    esac
    printf '%s -> docs/%s\n' "$rel" "$rel"
    if (( ! DRY_RUN )); then
      mkdir -p "$REPO_ROOT/docs/$(dirname "$rel")"
      cp -f -- "$file" "$REPO_ROOT/docs/$rel"
    fi
    published=$((published + 1))
  done
  if (( DRY_RUN )); then
    log "dry run: nothing copied ($published candidate file(s) would be published)"
  else
    log "published $published candidate file(s) into docs/ — inspect git diff before committing"
  fi
  exit 0
fi

need_cmd() {
  command -v "$1" >/dev/null 2>&1 || die "missing required command: $1"
}

# ---------------------------------------------------------------------------
# Dependency and feature discovery (read-only; safe for --dry-run)
# ---------------------------------------------------------------------------
for cmd in python3 jq magick grim omarchy omarchy-shell omarchy-menu hyprctl git; do
  need_cmd "$cmd"
done
[[ $(magick -version 2>/dev/null | head -1) == *"ImageMagick 7"* ]] \
  || die "ImageMagick 7 is required (the 'magick' command with -scale/-blur support)"

OMARCHY_VERSION="$(omarchy version 2>/dev/null || true)"
[[ $OMARCHY_VERSION == 4.6.* ]] \
  || die "unsupported Omarchy version '$OMARCHY_VERSION'; this helper is validated for 4.6.x"

[[ $(omarchy-shell shell ping 2>/dev/null || true) == ok ]] \
  || die "the Omarchy shell is not answering; run inside a running Omarchy session"

PLUGINS_JSON="$(omarchy-shell shell listPlugins 2>/dev/null || true)"
[[ -n $PLUGINS_JSON ]] || die "could not list Omarchy shell plugins"
plugin_enabled() {
  jq -e --arg id "$1" '.[] | select(.id == $id) | .enabled == true' >/dev/null 2>&1 <<<"$PLUGINS_JSON"
}
plugin_exists() {
  jq -e --arg id "$1" '.[] | select(.id == $id)' >/dev/null 2>&1 <<<"$PLUGINS_JSON"
}

BAR_ID="$(omarchy-shell shell listShellConfig 2>/dev/null | jq -r '.bar.id // empty' 2>/dev/null || true)"
[[ $BAR_ID == stark.bar && $(jq -r '.[] | select(.id == "stark.bar") | .active' <<<"$PLUGINS_JSON" 2>/dev/null) == true ]] \
  || die "Stark island (stark.bar) is not the active bar; install with --mode standard or select it first"

# Monitor geometry. Redaction boxes and crops are validated for scale 1 and a
# centred 720px island panel. Refuse other scales so privacy boxes never drift.
MON_INFO="$(hyprctl monitors -j | jq -c --arg m "$MONITOR" '
  (if $m == "" then (map(select(.focused))[0] // .[0]) else (map(select(.name == $m))[0] // empty) end)
  | if . == null then empty else {name, width, height, scale} end')"
[[ -n $MON_INFO ]] || die "could not find capture monitor${MONITOR:+ '$MONITOR'}"
MONITOR="$(jq -r '.name' <<<"$MON_INFO")"
MON_W="$(jq -r '.width' <<<"$MON_INFO")"
MON_H="$(jq -r '.height' <<<"$MON_INFO")"
MON_SCALE="$(jq -r '.scale' <<<"$MON_INFO")"
awk -v s="$MON_SCALE" 'BEGIN { exit !(s == 1) }' \
  || die "monitor scale is $MON_SCALE; the validated capture geometry requires scale 1"
(( MON_W >= 1280 && MON_H >= 720 )) \
  || die "monitor ${MON_W}x${MON_H} is smaller than the supported 1280x720 capture area"
PANEL_X=$(( (MON_W - 720) / 2 ))

# The capture workspace must exist without personal windows.
SHOWCASE_WS="showcase"
ws_client_count="$(hyprctl clients -j | jq --arg ws "$SHOWCASE_WS" '[.[] | select(.workspace.name == $ws)] | length')"
if (( ws_client_count > 0 )); then
  die "Hyprland workspace '$SHOWCASE_WS' already has windows; close or move them before capturing"
fi

THEME_NAMES=()
if (( CAPTURE_THEMES )) && [[ -n $THEMES_CSV ]]; then
  AVAILABLE_THEMES="$(omarchy-theme-list 2>/dev/null || true)"
  while IFS= read -r raw_theme; do
    theme="$(sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//' <<<"$raw_theme")"
    [[ -n $theme ]] || continue
    if grep -Fxq -- "$theme" <<<"$AVAILABLE_THEMES"; then
      THEME_NAMES+=("$theme")
    else
      warn "theme not installed, skipping: $theme"
    fi
  done < <(tr ',' '\n' <<<"$THEMES_CSV")
fi

ORIG_THEME_NOW="$(omarchy-theme-current 2>/dev/null || true)"
if [[ -n $HERO_THEME ]]; then
  HERO_THEME="$(sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//' <<<"$HERO_THEME")"
else
  HERO_THEME="$ORIG_THEME_NOW"
fi
if [[ -n $HERO_THEME ]] && ! omarchy-theme-list 2>/dev/null | grep -Fxq -- "$HERO_THEME"; then
  warn "hero/current theme '$HERO_THEME' is not listed as installed; using current theme"
  HERO_THEME="$ORIG_THEME_NOW"
fi

HAS_VISUALIZER=0
plugin_enabled stark.visualizer && HAS_VISUALIZER=1
HAS_NOTIF=0
if plugin_enabled stark.notifications && [[ $(omarchy-shell notifications ping 2>/dev/null || true) == ok ]]; then
  HAS_NOTIF=1
fi

need_demo_cmds=(notify-send wl-copy wl-paste)
DEMO_CMDS_OK=1
if (( DEMO )); then
  for cmd in "${need_demo_cmds[@]}"; do
    command -v "$cmd" >/dev/null 2>&1 || { warn "missing $cmd; demo clipboard/notification captures will be skipped"; DEMO_CMDS_OK=0; }
  done
fi

# Visualizer demo dependencies: Chromium (for MPRIS + demo audio), ffmpeg,
# pactl and wpctl. Without them the visualizer capture is skipped.
VISUALIZER_DEMO_OK=0
CHROMIUM_BIN=""
if (( DEMO && HAS_VISUALIZER )); then
  for candidate in chromium chromium-browser google-chrome google-chrome-stable brave-browser; do
    if command -v "$candidate" >/dev/null 2>&1; then CHROMIUM_BIN="$(command -v "$candidate")"; break; fi
  done
  if [[ -n $CHROMIUM_BIN ]] && command -v ffmpeg >/dev/null 2>&1 \
      && command -v pactl >/dev/null 2>&1 && command -v wpctl >/dev/null 2>&1; then
    VISUALIZER_DEMO_OK=1
  else
    warn "visualizer demo needs chromium, ffmpeg, pactl and wpctl; skipping visualizer capture"
  fi
fi

ANIMATION_OK=0
if (( ANIMATIONS && DEMO )); then
  if command -v ffmpeg >/dev/null 2>&1 && command -v gpu-screen-recorder >/dev/null 2>&1 && command -v setsid >/dev/null 2>&1; then
    ANIMATION_OK=1
  else
    warn "animations need ffmpeg, gpu-screen-recorder and setsid; animation capture skipped"
  fi
elif (( ANIMATIONS )); then
  warn "animations are skipped in --no-demo mode"
fi

# Existing notifications must never be permanently cleared. If any are present
# (or Do Not Disturb is on), demo notification captures are skipped.
NOTIF_BASELINE=0
NOTIF_DND="off"
NOTIF_CAPTURE=0
if (( HAS_NOTIF )); then
  NOTIF_DND="$(omarchy-shell notifications isDnd 2>/dev/null || printf 'off')"
  NOTIF_BASELINE="$(omarchy-shell notifications count 2>/dev/null || printf '0')"
  [[ $NOTIF_BASELINE =~ ^[0-9]+$ ]] || NOTIF_BASELINE=0
  if (( DEMO )); then
    if (( NOTIF_BASELINE > 0 )); then
      warn "existing notifications are on screen; skipping notification capture so they are never cleared"
    elif [[ $NOTIF_DND == on ]]; then
      warn "Do Not Disturb is on; skipping notification capture rather than changing your quiet state"
    else
      NOTIF_CAPTURE=1
    fi
  fi
fi

# Output directory must not leak raw captures into Git.
if [[ $OUTPUT == "$REPO_ROOT"/* ]]; then
  if ! git -C "$REPO_ROOT" check-ignore -q -- "$OUTPUT" 2>/dev/null; then
    die "output directory inside the repository is not gitignored: $OUTPUT"
  fi
fi

if (( DRY_RUN )); then
  clip_plan=""
  if (( DEMO && DEMO_CMDS_OK )); then clip_plan=", overview/clipboard"; fi
  weather_plan=""
  if (( DEMO )) && plugin_enabled stark.weather; then weather_plan=", weather"; fi
  switcher_plan="skipped (omarchy.image-picker unavailable)"
  if plugin_enabled omarchy.image-picker; then switcher_plan="native Omarchy image picker (host integration)"; fi
  if (( DEMO && VISUALIZER_DEMO_OK )); then
    viz_plan="widgets/visualizer-notch"
    if (( ANIMATION_OK )); then viz_plan+=", animations/visualizer.gif"; fi
  else
    viz_plan="skipped (needs demo mode + chromium/ffmpeg/pactl/wpctl)"
  fi
  notif_plan="skipped (needs opt-in service, demo mode, no live notifications and DND off)"
  if (( NOTIF_CAPTURE )); then
    notif_plan="island notifications (collapsed + expanded)"
    if (( ANIMATION_OK )); then notif_plan+=", animations/notifications.gif"; fi
  fi
  if (( ANIMATION_OK )); then launcher_anim="animations/launcher.gif"; else launcher_anim="skipped"; fi
  cat <<EOF
Stark Shell showcase capture — dry run
  Omarchy:           $OMARCHY_VERSION
  Monitor:           $MONITOR (${MON_W}x${MON_H}, scale $MON_SCALE), panel x=$PANEL_X
  Capture workspace: $SHOWCASE_WS (empty)
  Hero theme:        ${HERO_THEME:-<current>}
  Output directory:  $OUTPUT
  Demo mode:         $([[ $DEMO == 1 ]] && echo on || echo off)
  Demo weather:      $([[ $DEMO == 1 ]] && echo "$DEMO_WEATHER_NAME ($DEMO_WEATHER_LAT, $DEMO_WEATHER_LON)" || echo "disabled")
  Demo clipboard:    $([[ $DEMO == 1 && $DEMO_CMDS_OK == 1 ]] && echo yes || echo no)
  Notifications:     $([[ $NOTIF_CAPTURE == 1 ]] && echo "demo capture (baseline count $NOTIF_BASELINE)" || echo "skipped")
  Visualizer:        $([[ $VISUALIZER_DEMO_OK == 1 ]] && echo "demo audio via $CHROMIUM_BIN" || echo "skipped")
  Animations:        $([[ $ANIMATION_OK == 1 ]] && echo "enabled" || echo "skipped")
  Themes:            ${THEME_NAMES[*]:-<none>}
  Keep raw:          $([[ $KEEP_RAW == 1 ]] && echo yes || echo no)
  Publish gate:      --publish-only accepts only completed demo-mode captures

Planned surfaces:
  overview/desktop, overview/launcher${clip_plan}
  panels: calendar${weather_plan}$(plugin_enabled stark.audio && echo ', audio')$(plugin_enabled stark.network && echo ', network')$(plugin_enabled stark.bluetooth && echo ', bluetooth')$(plugin_enabled stark.monitor && echo ', display')$(plugin_enabled stark.power && echo ', power')$(plugin_enabled stark.elsewhen && echo ', world-clock')$(plugin_enabled stark.agents && echo ', agents')$(plugin_enabled stark.system-monitor && echo ', system-monitor')
  (audio, network and bluetooth are auto-redacted only when the reference layout and default typography/spacing are detected; otherwise skipped for manual capture)
  wifiqr: never captured (live SSID/QR would be exposed)
  settings/theme-switcher: $switcher_plan
  visualizer: $viz_plan
  notifications: $notif_plan
  launcher animation: $launcher_anim

No files were written and no desktop state was changed.
EOF
  exit 0
fi

# ---------------------------------------------------------------------------
# Working directories, state backup and cleanup
# ---------------------------------------------------------------------------
rm -rf -- "$OUTPUT/raw" "$OUTPUT/work" "$OUTPUT/media" "$OUTPUT/state-backup" "$OUTPUT/processed"
rm -f -- "$STATE_MARKER"
mkdir -p "$OUTPUT"/{raw,work,media,state-backup} \
  "$OUTPUT/processed/screenshots"/{overview,island,panels,widgets,themes,settings} \
  "$OUTPUT/processed/animations"
printf 'status=running\ndemo=%s\nstarted=%s\nomarchy=%s\n' \
  "$DEMO" "$(date -Iseconds 2>/dev/null || date)" "$OMARCHY_VERSION" >"$STATE_MARKER"

RAW="$OUTPUT/raw"
PROCESSED="$OUTPUT/processed/screenshots"
ANIM_OUT="$OUTPUT/processed/animations"
WORK="$OUTPUT/work"
MEDIA="$OUTPUT/media"
BACKUP="$OUTPUT/state-backup"
GUARD_DIR="$WORK/guard"

# Guard the running agent's opencode session so theme switches do not restart
# it mid-capture. Omarchy's normal theme hooks still run for other apps.
mkdir -p "$GUARD_DIR"
printf '#!/usr/bin/env bash\nexit 0\n' >"$GUARD_DIR/omarchy-restart-opencode"
chmod +x "$GUARD_DIR/omarchy-restart-opencode"

STATE_READY=0
CLEANUP_DONE=0
SHELL_STATE_DIRTY=0
SHELL_STOPPED_FOR_RESTORE=0
THEME_CHANGED=0
BG_CHANGED=0
CLIPBOARD_TOUCHED=0
CLIPBOARD_OPENED=0
NOTIF_DEMO_ACTIVE=0
NULL_SINK_MODULE=""
CHROMIUM_PGID=""
MEDIA_PROFILE=""
SINK_DIRTY=0
GSR_PID=""
OPEN_PANEL_TARGET=""
MEDIA_WS=""
THEME_TOUCHED=0
ORIG_THEME=""
ORIG_BG=""
ORIG_SINK=""
ORIG_VOLUME=""
ORIG_MUTED=0
ORIG_CLIP_TYPE=""
HAS_ORIG_CLIP=0

backup_file() { # src tag
  local src="$1" tag="$2"
  if [[ -e $src ]]; then
    cp -a -- "$src" "$BACKUP/$tag"
    printf 'present\n' >"$BACKUP/$tag.presence"
  else
    printf 'absent\n' >"$BACKUP/$tag.presence"
  fi
}

restore_file() { # src tag
  local src="$1" tag="$2"
  if [[ -f $BACKUP/$tag.presence ]]; then
    if [[ $(cat "$BACKUP/$tag.presence") == present ]]; then
      mkdir -p "$(dirname -- "$src")"
      cp -a -- "$BACKUP/$tag" "$src"
    else
      rm -f -- "$src"
    fi
  fi
}

backup_tree() { # src tag
  local src="$1" tag="$2"
  if [[ -d $src ]]; then
    cp -a -- "$src" "$BACKUP/$tag"
    printf 'present\n' >"$BACKUP/$tag.presence"
  else
    printf 'absent\n' >"$BACKUP/$tag.presence"
  fi
}

restore_tree() { # src tag
  local src="$1" tag="$2"
  [[ -f $BACKUP/$tag.presence ]] || return 0
  if [[ $(cat "$BACKUP/$tag.presence") == present ]]; then
    rm -rf -- "$src"
    cp -a -- "$BACKUP/$tag" "$src"
  else
    rm -rf -- "$src"
  fi
}

wait_shell() {
  local i
  for i in {1..80}; do
    if [[ $(omarchy-shell shell ping 2>/dev/null || true) == ok ]]; then
      sleep 1.0
      return 0
    fi
    sleep 0.25
  done
  return 1
}

stop_shell() {
  local i config_dir
  config_dir="$(quickshell list -a -j 2>/dev/null \
    | jq -r '.[]? | select((.config_path // "") | endswith("/shell/shell.qml")) | .config_path' 2>/dev/null \
    | head -1 || true)"
  [[ -n $config_dir ]] || config_dir="/usr/share/omarchy/shell/shell.qml"
  config_dir="${config_dir%/shell.qml}"
  timeout 20 quickshell kill -p "$config_dir" --any-display >/dev/null 2>&1 || true
  for ((i = 0; i < 100; i++)); do
    omarchy-shell shell ping >/dev/null 2>&1 || break
    sleep 0.1
  done
  # The clipboard watchers use pdeathsig; wait for them to disappear so
  # persist.sh cannot re-offer the demo clip when the clipboard is restored.
  for ((i = 0; i < 100; i++)); do
    pgrep -f 'wl-paste .*--watch .*/shell/plugins/clipboard/capture\.sh' >/dev/null 2>&1 || break
    sleep 0.05
  done
}

restart_shell() {
  omarchy restart shell >/dev/null 2>&1 || true
  if ! wait_shell; then
    warn "Omarchy shell did not answer ping after restart"
  fi
}

run_theme_set() {
  THEME_TOUCHED=1
  PATH="$GUARD_DIR:$PATH" omarchy-theme-set "$1"
}

run_theme_bg_set() {
  PATH="$GUARD_DIR:$PATH" omarchy-theme-bg-set "$1"
}

lua_ws_target() { # name id
  local name="$1" id="$2"
  if [[ $name =~ ^-?[0-9]+$ ]]; then
    printf '%s' "$name"
  elif [[ $name == special:* || $name == name:* ]]; then
    printf '%s' "$name"
  elif [[ $id =~ ^-?[0-9]+$ ]]; then
    printf '%s' "$id"
  else
    printf 'name:%s' "$name"
  fi
}

focus_ws() {
  local target="$1" escaped
  escaped="$(printf '%s' "$target" | sed -e 's/\\/\\\\/g' -e 's/"/\\"/g')"
  hyprctl dispatch "hl.dsp.focus({ workspace = \"$escaped\" })" >/dev/null
}

assert_showcase() {
  local ws
  ws="$(hyprctl activeworkspace -j | jq -r '.name // empty')"
  [[ $ws == "$SHOWCASE_WS" ]] \
    || die "active workspace is '$ws', expected '$SHOWCASE_WS'; refusing to capture"
}

is_placeholder_ws() {
  local ws="$1"
  [[ $ws == *"showcase-media"* ]]
}

stop_recorder() {
  if [[ -n ${GSR_PID:-} ]]; then
    kill -INT "$GSR_PID" 2>/dev/null || true
    local i
    for i in {1..50}; do
      kill -0 "$GSR_PID" 2>/dev/null || break
      sleep 0.1
    done
    kill -TERM "$GSR_PID" 2>/dev/null || true
    wait "$GSR_PID" 2>/dev/null || true
    GSR_PID=""
  fi
}

strip_demo_default_sink() {
  local wpf="$HOME/.local/state/wireplumber/default-nodes"
  [[ -f $wpf ]] || return 0
  grep -q 'stark_showcase' "$wpf" 2>/dev/null || return 0
  local tmpfile="$WORK/default-nodes.tmp"
  if grep -v 'stark_showcase' "$wpf" >"$tmpfile"; then
    cp -- "$tmpfile" "$wpf"
  fi
  rm -f -- "$tmpfile"
}

stop_demo_audio() {
  if [[ -n ${CHROMIUM_PGID:-} ]]; then
    kill -TERM -- "-$CHROMIUM_PGID" 2>/dev/null || kill -TERM "$CHROMIUM_PGID" 2>/dev/null || true
    local i
    for i in {1..30}; do
      kill -0 "$CHROMIUM_PGID" 2>/dev/null || break
      sleep 0.1
    done
    kill -KILL -- "-$CHROMIUM_PGID" 2>/dev/null || true
    wait "$CHROMIUM_PGID" 2>/dev/null || true
    CHROMIUM_PGID=""
  fi
  if [[ -n ${MEDIA_PROFILE:-} ]]; then
    pkill -TERM -f -- "--user-data-dir=$MEDIA_PROFILE" 2>/dev/null || true
    sleep 0.2
    pkill -KILL -f -- "--user-data-dir=$MEDIA_PROFILE" 2>/dev/null || true
    rm -rf -- "$MEDIA_PROFILE"
    MEDIA_PROFILE=""
  fi
  if [[ -n ${NULL_SINK_MODULE:-} ]]; then
    pactl unload-module "$NULL_SINK_MODULE" >/dev/null 2>&1 || true
    NULL_SINK_MODULE=""
    SINK_DIRTY=1
  fi
  if (( SINK_DIRTY )); then
    if [[ -n $ORIG_SINK ]] && pactl list short sinks 2>/dev/null | awk '{print $2}' | grep -Fxq -- "$ORIG_SINK"; then
      pactl set-default-sink "$ORIG_SINK" >/dev/null 2>&1 || true
    fi
    if [[ -n $ORIG_VOLUME ]]; then
      wpctl set-volume @DEFAULT_AUDIO_SINK@ "$ORIG_VOLUME" >/dev/null 2>&1 || true
    fi
    if (( ORIG_MUTED )); then
      wpctl set-mute @DEFAULT_AUDIO_SINK@ 1 >/dev/null 2>&1 || true
    else
      wpctl set-mute @DEFAULT_AUDIO_SINK@ 0 >/dev/null 2>&1 || true
    fi
    # WirePlumber may flush the temporary default asynchronously after the
    # sink disappears; retry briefly so no stale stark_showcase entry remains.
    sleep 0.6
    strip_demo_default_sink
    sleep 0.4
    strip_demo_default_sink
    SINK_DIRTY=0
  fi
}

restore_clipboard_content() {
  (( CLIPBOARD_TOUCHED )) || return 0
  if (( HAS_ORIG_CLIP )) && [[ -s $BACKUP/clipboard-content ]]; then
    wl-copy --type "$ORIG_CLIP_TYPE" <"$BACKUP/clipboard-content" >/dev/null 2>&1 || true
  else
    printf '' | wl-copy --clear >/dev/null 2>&1 || true
  fi
  CLIPBOARD_TOUCHED=0
}

restore_theme_now() {
  if [[ -n $ORIG_THEME && $(omarchy-theme-current 2>/dev/null || true) != "$ORIG_THEME" ]]; then
    run_theme_set "$ORIG_THEME" >/dev/null 2>&1 || warn "could not restore theme '$ORIG_THEME'"
    THEME_CHANGED=0
    sleep 1.0
  fi
  if [[ -n $ORIG_BG && -f $ORIG_BG ]]; then
    local current_bg
    current_bg="$(readlink -f "$HOME/.local/state/omarchy/current/background" 2>/dev/null || true)"
    if [[ $current_bg != "$ORIG_BG" ]]; then
      run_theme_bg_set "$ORIG_BG" >/dev/null 2>&1 || warn "could not restore background '$ORIG_BG'"
      BG_CHANGED=0
    fi
  fi
}

cleanup() {
  local code=$?
  trap - EXIT INT TERM
  set +e
  (( CLEANUP_DONE )) && exit "$code"
  CLEANUP_DONE=1

  stop_recorder
  stop_demo_audio

  if (( STATE_READY )); then
    # Close/stop anything this run may have opened. Never act if the tool was
    # interrupted before its own captures began.
    if [[ -n $OPEN_PANEL_TARGET ]]; then
      omarchy-shell -q shell hide "$OPEN_PANEL_TARGET" >/dev/null 2>&1
      OPEN_PANEL_TARGET=""
    fi
    omarchy menu close >/dev/null 2>&1
    omarchy-shell -q shell hide omarchy.image-picker >/dev/null 2>&1
    if (( CLIPBOARD_OPENED )); then
      omarchy-shell -q shell hide omarchy.clipboard >/dev/null 2>&1
      CLIPBOARD_OPENED=0
    fi
    if (( NOTIF_DEMO_ACTIVE )); then
      omarchy-shell -q notifications dismissAll >/dev/null 2>&1
      NOTIF_DEMO_ACTIVE=0
    fi

    # Restore the theme while the shell is still up so Omarchy's theme hooks
    # run normally. Demo runs then stop the shell before restoring clipboard
    # content and state files: an active clipboard plugin could otherwise
    # re-offer the last demo entry on clear or flush its in-memory demo history
    # over the restored file. Non-demo runs never write these state files.
    if (( THEME_TOUCHED )); then
      restore_tree "$HOME/.local/state/omarchy/theme-backgrounds" "theme-backgrounds"
    fi
    restore_theme_now

    if (( DEMO )); then
      stop_shell
      restore_clipboard_content
      sleep 0.2
      restore_file "$HOME/.local/state/omarchy/weather/weather.json" "weather.json"
      restore_file "$HOME/.local/state/omarchy/notifications/history.json" "notif-history.json"
      restore_file "$HOME/.local/state/omarchy/notifications/live.json" "notif-live.json"
      restore_file "$HOME/.local/state/omarchy/notifications/quiet.json" "notif-quiet.json"
      restore_file "$HOME/.local/state/omarchy/clipboard-history.json" "clipboard-history.json"
      SHELL_STOPPED_FOR_RESTORE=1
    fi

    if (( SHELL_STATE_DIRTY || SHELL_STOPPED_FOR_RESTORE )); then
      restart_shell
    fi

    if [[ -n ${ORIG_WS_NAME:-} ]]; then
      local target
      target="$(lua_ws_target "$ORIG_WS_NAME" "${ORIG_WS_ID:-}")"
      [[ -n $target ]] && focus_ws "$target" >/dev/null 2>&1 || true
      sleep 0.3
    fi
  fi

  rm -rf -- "$WORK" "$BACKUP" "$MEDIA"
  if (( ! KEEP_RAW )); then
    rm -rf -- "$RAW"
  else
    warn "raw captures kept at $RAW (private system data; never commit them)"
  fi
  if [[ -f $STATE_MARKER ]]; then
    if (( code == 0 )); then
      sed -i 's/^status=.*/status=complete/' "$STATE_MARKER"
    else
      sed -i 's/^status=.*/status=failed/' "$STATE_MARKER"
    fi
  fi
  if (( code != 0 )); then
    warn "capture failed (exit $code); session state was restored and processed candidates remain in $OUTPUT/processed"
  else
    log "processed candidates are in $OUTPUT/processed"
    if (( KEEP_RAW == 0 )); then
      log "raw captures were removed"
    fi
    log "review the candidates, then run: scripts/capture-showcase.sh --output \"$OUTPUT\" --publish-only"
  fi
  exit "$code"
}

stage_begin() {
  # Back up every piece of session state this capture can touch.
  ORIG_THEME="$(omarchy-theme-current 2>/dev/null || true)"
  ORIG_BG="$(readlink -f "$HOME/.local/state/omarchy/current/background" 2>/dev/null || true)"

  local ws_json
  ws_json="$(hyprctl activeworkspace -j)"
  ORIG_WS_NAME="$(jq -r '.name // empty' <<<"$ws_json")"
  ORIG_WS_ID="$(jq -r 'if .id == null then "" else (.id | tostring) end' <<<"$ws_json")"

  backup_tree "$HOME/.local/state/omarchy/theme-backgrounds" "theme-backgrounds"

  if (( DEMO )); then
    backup_file "$HOME/.local/state/omarchy/weather/weather.json" "weather.json"
    backup_file "$HOME/.local/state/omarchy/notifications/history.json" "notif-history.json"
    backup_file "$HOME/.local/state/omarchy/notifications/live.json" "notif-live.json"
    backup_file "$HOME/.local/state/omarchy/notifications/quiet.json" "notif-quiet.json"
    backup_file "$HOME/.local/state/omarchy/clipboard-history.json" "clipboard-history.json"

    # Clipboard content and first MIME type, without printing it.
    ORIG_CLIP_TYPE="$(wl-paste --list-types 2>/dev/null | head -1 || true)"
    if [[ -n $ORIG_CLIP_TYPE ]]; then
      if [[ $ORIG_CLIP_TYPE == text/* ]]; then
        wl-paste --type "$ORIG_CLIP_TYPE" --no-newline >"$BACKUP/clipboard-content" 2>/dev/null && HAS_ORIG_CLIP=1
      else
        wl-paste --type "$ORIG_CLIP_TYPE" >"$BACKUP/clipboard-content" 2>/dev/null && HAS_ORIG_CLIP=1
      fi
    fi
    if (( ! HAS_ORIG_CLIP )); then
      rm -f -- "$BACKUP/clipboard-content"
    fi
  fi

  ORIG_SINK="$(pactl get-default-sink 2>/dev/null || true)"
  local vol_line
  vol_line="$(wpctl get-volume @DEFAULT_AUDIO_SINK@ 2>/dev/null || true)"
  ORIG_VOLUME="$(awk '{print $2}' <<<"$vol_line" || true)"
  if grep -q '\[MUTED\]' <<<"$vol_line"; then ORIG_MUTED=1; else ORIG_MUTED=0; fi
  STATE_READY=1
}

trap cleanup EXIT
trap 'exit 130' INT TERM

# ---------------------------------------------------------------------------
# Image / GIF helpers
# ---------------------------------------------------------------------------
to_webp() { # in out quality [resize]
  local in="$1" out="$2" quality="$3" resize="${4:-}"
  if [[ -n $resize ]]; then
    magick "$in" -resize "$resize" -strip -quality "$quality" -define webp:method=6 "$out"
  else
    magick "$in" -strip -quality "$quality" -define webp:method=6 "$out"
  fi
}

crop_panel() { # raw x height out
  local raw="$1" x="$2" height="$3" out="$4"
  magick "$raw" -crop "720x${height}+${x}+0" +repage "$out"
}

redact_boxes() { # in out box...
  local in="$1" out="$2"; shift 2
  local args=("$in") box w h x y
  for box in "$@"; do
    [[ $box =~ ^([0-9]+)x([0-9]+)\+([0-9]+)\+([0-9]+)$ ]] || die "invalid redaction box: $box"
    h="${BASH_REMATCH[2]}"; w="${BASH_REMATCH[1]}"
    x="${BASH_REMATCH[3]}"; y="${BASH_REMATCH[4]}"
    # Irreversible pixelation: downscale to 1/8, upscale with nearest-neighbour
    # and apply a small blur, then composite the block back at the exact spot.
    args+=( \( +clone -crop "${w}x${h}+${x}+${y}" +repage -scale 12.5% -filter point -scale 800% -blur 0x1.2 \) \
            -geometry "+${x}+${y}" -composite )
  done
  magick "${args[@]}" "$out"
}

capture_still() { # dest
  assert_showcase
  grim -o "$MONITOR" "$1"
}

gsr_start() { # out
  local out="$1"
  ( ulimit -c 0; exec gpu-screen-recorder -w screen -f 30 -o "$out" ) >"$WORK/gsr.log" 2>&1 &
  GSR_PID=$!
  local i
  for i in {1..40}; do
    [[ -s $out ]] && break
    kill -0 "$GSR_PID" 2>/dev/null || break
    sleep 0.1
  done
  sleep 0.4
}

gsr_stop() {
  [[ -n ${GSR_PID:-} ]] || return 0
  kill -INT "$GSR_PID" 2>/dev/null || true
  local i
  for i in {1..60}; do
    kill -0 "$GSR_PID" 2>/dev/null || break
    sleep 0.1
  done
  kill -TERM "$GSR_PID" 2>/dev/null || true
  wait "$GSR_PID" 2>/dev/null || true
  GSR_PID=""
  sleep 0.3
}

record_gif() { # mp4 gif width height fps
  local mp4="$1" gif="$2" cw="$3" ch="$4" fps="$5"
  [[ -s $mp4 ]] || { warn "recording $mp4 is empty; skipping $(basename "$gif")"; return 1; }
  ffmpeg -hide_banner -loglevel error -y -i "$mp4" \
    -vf "fps=${fps},crop=${cw}:${ch}:(iw-${cw})/2:0,split[s0][s1];[s0]palettegen=stats_mode=diff[p];[s1][p]paletteuse=dither=bayer:bayer_scale=5" \
    -loop 0 "$gif" || { warn "ffmpeg could not encode $gif"; return 1; }
}

# ---------------------------------------------------------------------------
# Demo data helpers
# ---------------------------------------------------------------------------
write_demo_weather() {
  local path="$HOME/.local/state/omarchy/weather/weather.json"
  mkdir -p "$(dirname -- "$path")"
  python3 - "$path" "$DEMO_WEATHER_NAME" "$DEMO_WEATHER_LAT" "$DEMO_WEATHER_LON" <<'PY'
import json, sys
path, name, lat, lon = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
with open(path, "w", encoding="utf-8") as handle:
    json.dump({"name": name, "latitude": lat, "longitude": lon}, handle, ensure_ascii=False, indent=2)
    handle.write("\n")
PY
}

send_demo_notification() { # app summary body icon
  notify-send --app-name="$1" --icon="$4" --urgency=normal --expire-time=12000 -- "$2" "$3" >/dev/null 2>&1 || true
}

demo_clipboard_entries() {
  cat <<EOF
Visualizer: CAVA online
Bluetooth notice: connected
Island panel: calendar open
Focused workspace: showcase
Stark Shell — keyboard-first desktop shell
Stark Shell - docs/screenshots
Omarchy ${OMARCHY_VERSION} | Quickshell | Hyprland
omarchy-shell shell ping
https://github.com/stark082/stark-shell
Theme: Cloud / Tokyo Night / Catppuccin
EOF
}

seed_demo_clipboard_history() { # prime | populate
  local mode="$1" entry i
  local -a entries=()
  mapfile -t entries < <(demo_clipboard_entries)
  ((${#entries[@]})) || return 1
  case "$mode" in
    prime)
      # Never restart the shell while personal clipboard content is live: the
      # startup snapshot would record it into the freshly cleared history.
      entry="${entries[${#entries[@]}-1]}"
      printf '%s' "$entry" | wl-copy --type text/plain >/dev/null 2>&1 || true
      sleep 0.4
      printf '[]\n' >"$HOME/.local/state/omarchy/clipboard-history.json"
      CLIPBOARD_TOUCHED=1
      ;;
    populate)
      # Copy oldest → newest so the newest demo entry sits at the top.
      for ((i=${#entries[@]}-1; i>=0; i--)); do
        entry="${entries[$i]}"
        printf '%s' "$entry" | wl-copy --type text/plain >/dev/null 2>&1 || true
        sleep 0.22
      done
      sleep 0.4
      ;;
    *) die "unknown clipboard seed mode: $mode" ;;
  esac
}

notif_state_expanded() {
  [[ $(omarchy-shell notifications probe 2>/dev/null | jq -r '.expanded' 2>/dev/null || printf 'false') == true ]]
}

set_notif_expanded() { # desired: 1 expanded, 0 collapsed
  local want="$1" now=0
  notif_state_expanded && now=1
  if (( now != want )); then
    omarchy-shell notifications expand >/dev/null 2>&1 || true
    sleep 0.35
  fi
}

start_demo_audio() {
  (( VISUALIZER_DEMO_OK )) || return 1
  local media="$MEDIA"
  if pactl list short sinks 2>/dev/null | awk '{print $2}' | grep -Fxq stark_showcase; then
    warn "temporary sink stark_showcase already exists; skipping visualizer demo"
    return 1
  fi

  # Generate a short local chord/tremolo bed so the five bars move visibly.
  ffmpeg -hide_banner -loglevel error -y -f lavfi -i \
    "aevalsrc=0.28*sin(2*PI*220*t)*(0.5+0.5*sin(2*PI*0.7*t))+0.20*sin(2*PI*330*t)*(0.5+0.5*sin(2*PI*1.1*t))+0.16*sin(2*PI*440*t)*(0.5+0.5*sin(2*PI*1.7*t)):s=48000:d=20" \
    -ac 2 "$media/demo.wav" >/dev/null 2>&1 || { warn "could not generate demo audio"; return 1; }
  cat >"$media/demo.html" <<'EOF'
<!doctype html><html><head><meta charset="utf-8"><title>Stark Shell Demo Audio</title></head>
<body style="background:#111;color:#eee;font-family:monospace">
<audio id="a" autoplay loop src="demo.wav"></audio>
<p>Local Stark visualizer demo audio</p>
<script>document.getElementById('a').play().catch(()=>{});</script>
</body></html>
EOF

  NULL_SINK_MODULE="$(pactl load-module module-null-sink sink_name=stark_showcase sink_properties=device.description=StarkShowcase 2>/dev/null || true)"
  if [[ ! $NULL_SINK_MODULE =~ ^[0-9]+$ ]]; then
    warn "could not create the temporary null sink"
    NULL_SINK_MODULE=""
    return 1
  fi
  pactl set-default-sink stark_showcase >/dev/null 2>&1 || true
  SINK_DIRTY=1

  # Launch Chromium on a separate empty workspace so its window never appears
  # in captured crops; MPRIS keeps reporting playback on the showcase workspace.
  MEDIA_WS="showcase-media-$$"
  focus_ws "name:$MEDIA_WS"
  sleep 0.3
  setsid "$CHROMIUM_BIN" \
    --user-data-dir="$media/chromium-profile" \
    --no-first-run --no-default-browser-check --password-store=basic \
    --ozone-platform=wayland --autoplay-policy=no-user-gesture-required \
    --app="file://$media/demo.html" >"$media/chromium.log" 2>&1 &
  CHROMIUM_PGID=$!
  MEDIA_PROFILE="$media/chromium-profile"

  local i playing=0 bars=0
  for i in {1..48}; do
    status_json="$(omarchy-shell stark.visualizer status 2>/dev/null || true)"
    if jq -e '.playing == true' >/dev/null 2>&1 <<<"$status_json"; then playing=1; break; fi
    sleep 0.25
  done
  if (( ! playing )); then
    warn "Chromium did not register an MPRIS playback within 12s; skipping visualizer capture"
    focus_ws "name:$SHOWCASE_WS"
    return 1
  fi
  for i in {1..32}; do
    status_json="$(omarchy-shell stark.visualizer status 2>/dev/null || true)"
    bars="$(jq -r '.bars // 0' <<<"$status_json" 2>/dev/null || printf '0')"
    [[ $bars =~ ^[0-9]+$ ]] || bars=0
    (( bars > 0 )) && break
    sleep 0.25
  done
  if (( bars == 0 )); then
    warn "visualizer reports playback but no bars yet; capturing anyway"
  fi
  focus_ws "name:$SHOWCASE_WS"
  sleep 0.4
  return 0
}

# ---------------------------------------------------------------------------
# Capture run
# ---------------------------------------------------------------------------
stage_begin

log "capturing on $MONITOR (${MON_W}x${MON_H}) with hero theme '${HERO_THEME:-current}'"
if [[ -n $HERO_THEME && $(omarchy-theme-current 2>/dev/null || true) != "$HERO_THEME" ]]; then
  run_theme_set "$HERO_THEME" >/dev/null 2>&1 || warn "could not switch to hero theme '$HERO_THEME'"
  THEME_CHANGED=1
  sleep 1.0
fi

# Close any pre-existing menu/picker so captures start clean. These are
# transient overlays; the user's windows and settings are left untouched.
omarchy menu close >/dev/null 2>&1 || true
omarchy-shell -q shell hide omarchy.image-picker >/dev/null 2>&1 || true

focus_ws "name:$SHOWCASE_WS"
sleep 0.5
assert_showcase

if (( DEMO )); then
  log "preparing demo weather and a clean clipboard-history state"
  SHELL_STATE_DIRTY=1
  write_demo_weather
  if (( DEMO_CMDS_OK )); then
    seed_demo_clipboard_history prime
  fi
  restart_shell
  sleep 1.0
  focus_ws "name:$SHOWCASE_WS"
  sleep 0.5
  assert_showcase
  if (( DEMO_CMDS_OK )); then
    seed_demo_clipboard_history populate
  fi
else
  warn "non-demo mode: weather, clipboard, notifications and visualizer are skipped by the script; other candidates still show your real desktop, panels and wallpaper and cannot be published through --publish-only"
fi

# --- Overview ---------------------------------------------------------------
log "overview: clean desktop"
capture_still "$RAW/overview-desktop.png"
to_webp "$RAW/overview-desktop.png" "$PROCESSED/overview/desktop.webp" 82 "1280x720"

log "overview: launcher"
omarchy menu toggle apps >/dev/null 2>&1 || true
sleep "$DELAY"
capture_still "$RAW/overview-launcher.png"
omarchy menu close >/dev/null 2>&1 || true
sleep 0.4
to_webp "$RAW/overview-launcher.png" "$PROCESSED/overview/launcher.webp" 82 "1280x720"

if (( DEMO && DEMO_CMDS_OK )); then
  log "overview: native clipboard overlay (demo entries only)"
  omarchy-shell -q shell hide omarchy.clipboard >/dev/null 2>&1 || true
  omarchy-shell shell toggle omarchy.clipboard >/dev/null 2>&1 || true
  CLIPBOARD_OPENED=1
  sleep "$DELAY"
  capture_still "$RAW/overview-clipboard.png"
  omarchy-shell -q shell hide omarchy.clipboard >/dev/null 2>&1 || true
  CLIPBOARD_OPENED=0
  sleep 0.4
  to_webp "$RAW/overview-clipboard.png" "$PROCESSED/overview/clipboard.webp" 82 "1280x720"
else
  warn "clipboard overlay capture skipped (requires demo mode and wl-copy/wl-paste)"
fi

# --- Panels -----------------------------------------------------------------
theme_accent_hex() {
  local sh="$HOME/.local/state/omarchy/current/theme/shell.toml"
  local cl="$HOME/.local/state/omarchy/current/theme/colors.toml"
  local h=""
  if [[ -f $sh ]]; then
    h="$(awk '/^\[hyprland\]/{s=1;next} /^\[/{s=0} s && /^[[:space:]]*active-border[[:space:]]*=/{print;exit}' "$sh" 2>/dev/null | grep -oE '#[0-9a-fA-F]{6}' | head -1 || true)"
  fi
  if [[ -z $h && -f $cl ]]; then
    h="$(grep -E '^[[:space:]]*accent[[:space:]]*=' "$cl" 2>/dev/null | grep -oE '#[0-9a-fA-F]{6}' | head -1 || true)"
  fi
  printf '%s' "$h"
}

detect_panel_bottom() { # full screenshot -> bottom border row, if full-width accent line detected
  local file="$1" accent
  accent="$(theme_accent_hex || true)"
  [[ $accent =~ ^#[0-9a-fA-F]{6}$ ]] || return 1
  magick "$file" -depth 8 -crop "260x${MON_H}+$((PANEL_X + 230))+0" +repage rgb:- 2>/dev/null \
    | ACCENT="${accent#\#}" W=260 H="$MON_H" python3 -c '
import os, sys
w = int(os.environ["W"]); h = int(os.environ["H"])
a = os.environ["ACCENT"]; ar, ag, ab = int(a[0:2], 16), int(a[2:4], 16), int(a[4:6], 16)
data = sys.stdin.buffer.read()
if len(data) < w * h * 3:
    sys.exit(1)
counts = []
for y in range(h):
    row = data[y * w * 3:(y + 1) * w * 3]
    n = 0
    for x in range(w):
        i = x * 3; r, g, b = row[i], row[i + 1], row[i + 2]
        if abs(r - ar) + abs(g - ag) + abs(b - ab) <= 90:
            n += 1
    counts.append(n)
for y in range(h - 1):
    if counts[y] >= 252 and counts[y + 1] >= 252:
        print(y + 1)
        break
' || return 1
}

reference_typography() {
  local sh="$HOME/.local/state/omarchy/current/theme/shell.toml"
  [[ -f $sh ]] || return 0
  local base scale extra
  base="$(awk -F= '/^\[font\]/{s=1;next} /^\[/{s=0} s && $1 ~ /^[[:space:]]*base-size[[:space:]]*$/ {gsub(/[[:space:]]/,"",$2); print $2; exit}' "$sh" 2>/dev/null || true)"
  scale="$(awk -F= '/^\[spacing\]/{s=1;next} /^\[/{s=0} s && $1 ~ /^[[:space:]]*scale[[:space:]]*$/ {gsub(/[[:space:]]/,"",$2); print $2; exit}' "$sh" 2>/dev/null || true)"
  [[ -z $base || $base == 12 ]] || return 1
  [[ -z $scale || $scale == 1 || $scale == 1.0 ]] || return 1
  extra="$(awk '/^\[spacing\]/{s=1;next} /^\[/{s=0} s' "$sh" 2>/dev/null \
    | grep -vE '^[[:space:]]*(#|$)' \
    | grep -vE '^[[:space:]]*(scale|scale-with-font)[[:space:]]*=' || true)"
  [[ -z $extra ]]
}

audio_reference_layout() {
  local sinks sources streams
  sinks="$(pactl list short sinks 2>/dev/null | wc -l)"
  sources="$(pactl list short sources 2>/dev/null | awk '$2 !~ /\.monitor$/' | wc -l)"
  streams="$(pactl list short sink-inputs 2>/dev/null | wc -l)"
  (( sinks == 1 && sources == 1 && streams == 0 ))
}

network_reference_layout() {
  command -v nmcli >/dev/null 2>&1 || return 1
  nmcli -t -f TYPE,STATE device status 2>/dev/null | grep -qx 'wifi:connected'
}

capture_panel() { # plugin target height(auto:N) name redactions...
  local plugin="$1" target="$2" height="$3" name="$4"; shift 4
  if ! plugin_enabled "$plugin"; then
    warn "panel $name skipped: $plugin is not enabled in the bar"
    return 0
  fi
  log "panel: $name"
  omarchy-shell shell toggle "$target" >/dev/null 2>&1 || true
  OPEN_PANEL_TARGET="$target"
  sleep "$DELAY"
  capture_still "$RAW/panel-$name.png"
  omarchy-shell -q shell hide "$target" >/dev/null 2>&1 || true
  OPEN_PANEL_TARGET=""
  sleep 0.35
  local crop_h="$height" bottom=""
  if [[ $crop_h == auto:* ]]; then
    local fallback="${crop_h#auto:}"
    bottom="$(detect_panel_bottom "$RAW/panel-$name.png" || true)"
    if [[ $bottom =~ ^[0-9]+$ ]] && (( bottom > 80 && bottom + 18 <= MON_H )); then
      crop_h=$((bottom + 18))
      log "panel $name: auto-cropped to ${crop_h}px (accent border at y=$bottom)"
    else
      crop_h="$fallback"
      [[ $crop_h =~ ^[0-9]+$ ]] || die "invalid fallback height for panel $name: $height"
      bottom=$((crop_h - 18))
      warn "panel $name: accent border not detected; using fallback crop ${crop_h}px — inspect the candidate before publishing"
    fi
  else
    [[ $crop_h =~ ^[0-9]+$ ]] || die "invalid height for panel $name: $height"
    bottom=$((crop_h - 18))
  fi
  crop_panel "$RAW/panel-$name.png" "$PANEL_X" "$crop_h" "$WORK/panel-$name.png"
  local -a boxes=()
  local spec x w start margin bh
  for spec in "$@"; do
    if [[ $spec == block:* ]]; then
      IFS=: read -r _ x w start margin <<<"$spec"
      [[ $x =~ ^[0-9]+$ && $w =~ ^[0-9]+$ && $start =~ ^[0-9]+$ && $margin =~ ^[0-9]+$ ]] \
        || die "invalid block redaction: $spec"
      bh=$((bottom - margin - start))
      (( bh > 0 )) || die "non-positive block redaction height: $spec (panel bottom $bottom)"
      boxes+=("${w}x${bh}+${x}+${start}")
    else
      boxes+=("$spec")
    fi
  done
  if ((${#boxes[@]})); then
    redact_boxes "$WORK/panel-$name.png" "$WORK/panel-$name-redacted.png" "${boxes[@]}"
    to_webp "$WORK/panel-$name-redacted.png" "$PROCESSED/panels/$name.webp" 86
  else
    to_webp "$WORK/panel-$name.png" "$PROCESSED/panels/$name.webp" 86
  fi
}

capture_panel stark.clock omarchy.clock 459 calendar
if (( DEMO )); then
  capture_panel stark.weather omarchy.weather 231 weather
else
  warn "panel weather skipped: demo weather is disabled (--no-demo)"
fi
# Auto-redacted panels. Boxes are measured in the 720 px crop for the
# reference Omarchy 4.6.1-1 layout at default typography/spacing (font base 12,
# spacing scale 1). The accent bottom border is detected to crop the panel to
# its real height (+18 px margin); block redactions then cover everything from
# their anchor down to 8 px above the border, so lists with more rows stay
# hidden. Layouts that differ from the reference (more audio devices/streams,
# no active Wi-Fi, custom typography/spacing, unknown accent) are skipped with
# a warning instead of guessing at redaction positions.
if plugin_enabled stark.audio; then
  if audio_reference_layout && reference_typography; then
    capture_panel stark.audio omarchy.audio auto:346 audio \
      "350x40+186+140" "350x40+186+257"
  else
    warn "panel audio skipped: automatic redaction is validated only for one output sink, one input source, no playback streams and default typography/spacing; capture and redact manually"
  fi
fi
if plugin_enabled stark.network; then
  if network_reference_layout && reference_typography; then
    # SSID title (full elided width before hero actions), IP, gateway, and every
    # network row from below the DNS pills down to the panel bottom.
    capture_panel stark.network omarchy.network auto:362 network \
      "196x24+218+29" "100x24+276+127" "104x24+440+127" "block:187:346:228:8"
  else
    warn "panel network skipped: automatic redaction requires an active Wi-Fi connection and default typography/spacing; capture and redact manually"
  fi
fi
if plugin_enabled stark.bluetooth; then
  if reference_typography; then
    # Everything below the hero: connected, paired, discovered device rows.
    capture_panel stark.bluetooth omarchy.bluetooth auto:214 bluetooth "block:187:346:80:8"
  else
    warn "panel bluetooth skipped: automatic redaction requires default typography/spacing; capture and redact manually"
  fi
fi
capture_panel stark.monitor omarchy.monitor 370 display
capture_panel stark.power omarchy.power 457 power
capture_panel stark.elsewhen omarchy.elsewhen 551 world-clock
capture_panel stark.agents omarchy.agents 365 agents
capture_panel stark.system-monitor harshith.system-monitor 634 system-monitor
log "panel: wifiqr intentionally skipped — it would expose the live connected SSID/QR"

# --- Settings: native theme picker (host integration) ------------------------
if plugin_enabled omarchy.image-picker; then
  log "settings: native Omarchy theme picker"
  omarchy-shell shell summon omarchy.image-picker '{"source":"themes"}' >/dev/null 2>&1 || true
  sleep "$DELAY"
  capture_still "$RAW/theme-switcher.png"
  omarchy-shell -q shell hide omarchy.image-picker >/dev/null 2>&1 || true
  sleep 0.4
  to_webp "$RAW/theme-switcher.png" "$PROCESSED/settings/theme-switcher.webp" 82 "1280x720"
else
  warn "native theme picker is not installed; skipping settings capture"
fi

# --- Theme gallery ------------------------------------------------------------
if ((${#THEME_NAMES[@]})); then
  for theme in "${THEME_NAMES[@]}"; do
    slug="$(printf '%s' "$theme" | tr '[:upper:]' '[:lower:]' | sed -E 's/[^a-z0-9]+/-/g; s/^-+//; s/-+$//')"
    log "theme: $theme -> themes/$slug.webp"
    if [[ -n $HERO_THEME && $theme != "$HERO_THEME" ]]; then
      run_theme_set "$theme" >/dev/null 2>&1 || { warn "could not set theme '$theme'; skipping"; continue; }
      THEME_CHANGED=1
      sleep "$DELAY"
    elif [[ $theme != "$(omarchy-theme-current 2>/dev/null || true)" ]]; then
      run_theme_set "$theme" >/dev/null 2>&1 || { warn "could not set theme '$theme'; skipping"; continue; }
      THEME_CHANGED=1
      sleep "$DELAY"
    fi
    focus_ws "name:$SHOWCASE_WS"
    sleep 0.4
    omarchy-shell shell toggle omarchy.clock >/dev/null 2>&1 || true
    OPEN_PANEL_TARGET="omarchy.clock"
    sleep "$DELAY"
    capture_still "$RAW/theme-$slug.png"
    omarchy-shell -q shell hide omarchy.clock >/dev/null 2>&1 || true
    OPEN_PANEL_TARGET=""
    sleep 0.35
    to_webp "$RAW/theme-$slug.png" "$PROCESSED/themes/$slug.webp" 82 "1280x720"
  done
  log "restoring original theme '$ORIG_THEME'"
  restore_theme_now
  sleep "$DELAY"
  focus_ws "name:$SHOWCASE_WS"
  sleep 0.4
fi

# --- Notifications (opt-in service) ------------------------------------------
if (( NOTIF_CAPTURE )); then
  log "notifications: collapsed and expanded demo deck"
  send_demo_notification "Demo Player" "Playback resumed" "Demo audio is playing in the showcase workspace." "media-playback-start"
  NOTIF_DEMO_ACTIVE=1
  sleep 0.9
  set_notif_expanded 0
  capture_still "$RAW/notifications-collapsed.png"
  magick "$RAW/notifications-collapsed.png" -crop "760x180+$(( (MON_W - 760) / 2 ))+0" +repage -strip -quality 86 -define webp:method=6 \
    "$PROCESSED/island/notifications-collapsed.webp"

  send_demo_notification "Showcase" "Capture saved" "A demo notification for the Stark notification island." "dialog-information"
  sleep 0.35
  send_demo_notification "Reminders" "Focus session" "A 25-minute demo focus block is ready." "appointment-soon"
  sleep 0.8
  set_notif_expanded 1
  sleep 0.6
  capture_still "$RAW/notifications-expanded.png"
  magick "$RAW/notifications-expanded.png" -crop "760x265+$(( (MON_W - 760) / 2 ))+0" +repage -strip -quality 86 -define webp:method=6 \
    "$PROCESSED/island/notifications-expanded.webp"
  set_notif_expanded 0
  sleep 0.4

  if (( ANIMATION_OK )); then
    log "animation: notifications"
    omarchy-shell -q notifications dismissAll >/dev/null 2>&1 || true
    sleep 0.5
    gsr_start "$RAW/notifications.mp4"
    send_demo_notification "Demo Player" "Playback resumed" "Demo audio is playing in the showcase workspace." "media-playback-start"
    sleep 0.5
    send_demo_notification "Showcase" "Capture saved" "A demo notification for the Stark notification island." "dialog-information"
    sleep 0.5
    send_demo_notification "Reminders" "Focus session" "A 25-minute demo focus block is ready." "appointment-soon"
    sleep 0.9
    set_notif_expanded 1
    sleep 1.4
    set_notif_expanded 0
    sleep 1.1
    gsr_stop
    omarchy-shell -q notifications dismissAll >/dev/null 2>&1 || true
    sleep 0.3
    record_gif "$RAW/notifications.mp4" "$ANIM_OUT/notifications.gif" 576 288 15 || true
  fi
else
  if [[ ${NOTIF_DND:-} == on ]] || { [[ ${NOTIF_BASELINE:-} =~ ^[0-9]+$ ]] && (( NOTIF_BASELINE > 0 )); }; then
    log "notifications capture skipped to preserve your active/quiet notifications"
  elif (( ! HAS_NOTIF )); then
    log "notifications capture skipped: stark.notifications is not active"
  elif (( ! DEMO )); then
    log "notifications capture skipped: demo mode is off"
  fi
fi

# --- Launcher animation -------------------------------------------------------
if (( ANIMATION_OK )); then
  log "animation: launcher"
  gsr_start "$RAW/launcher.mp4"
  omarchy menu toggle apps >/dev/null 2>&1 || true
  sleep 2.0
  omarchy menu close >/dev/null 2>&1 || true
  sleep 1.2
  gsr_stop
  record_gif "$RAW/launcher.mp4" "$ANIM_OUT/launcher.gif" 640 480 12 || true
fi

# --- Visualizer demo ----------------------------------------------------------
if (( DEMO && VISUALIZER_DEMO_OK )); then
  log "visualizer: starting temporary null-sink demo audio"
  if start_demo_audio; then
    assert_showcase
    capture_still "$RAW/visualizer-notch.png"
    magick "$RAW/visualizer-notch.png" -crop "600x128+$(( (MON_W - 600) / 2 ))+0" +repage -strip -quality 90 -define webp:method=6 \
      "$PROCESSED/widgets/visualizer-notch.webp"
    if (( ANIMATION_OK )); then
      log "animation: visualizer"
      # Re-focus the isolated browser workspace just for recording cleanup, then
      # return to the clean showcase workspace for the bar crop recording.
      gsr_start "$RAW/visualizer.mp4"
      sleep 3.3
      gsr_stop
      record_gif "$RAW/visualizer.mp4" "$ANIM_OUT/visualizer.gif" 600 128 12 || true
    fi
    stop_demo_audio
    sleep 0.5
  else
    stop_demo_audio
  fi
elif (( HAS_VISUALIZER && ! DEMO )); then
  log "visualizer capture skipped: demo audio is disabled (--no-demo)"
fi

log "capture sequence finished; restoring session state"
exit 0
