// SPDX-License-Identifier: GPL-3.0-only
// Primitive snapshots avoid retaining BlueZ objects after removal.
function label(value) {
  return String(value || "Bluetooth device").replace(/[\u0000-\u001f\u007f]/g, " ").trim().slice(0,120) || "Bluetooth device"
}
function snapshot(devices) {
  var result = {}
  var length = devices ? Number(devices.length || 0) : 0
  if (!isFinite(length) || length <= 0) return result
  length = Math.min(128,Math.floor(length))
  for (var i=0;i<length;i++) {
    var d=devices[i]
    if (!d || !d.connected) continue
    var address=String(d.address || "").toUpperCase()
    if (!/^[0-9A-F]{2}(:[0-9A-F]{2}){5}$/.test(address)) continue
    result[address]=label(d.deviceName || d.name)
  }
  return result
}
function transition(previous, current, armed) {
  var before=previous || {}
  var notices = []
  var disconnected = []
  if (armed) {
    for (var id of Object.keys(before)) {
      if (!Object.prototype.hasOwnProperty.call(current, id)) disconnected.push(before[id])
    }
    for (var address of Object.keys(current)) {
      if (!Object.prototype.hasOwnProperty.call(before, address)) notices.push(current[address])
    }
  }
  return {snapshot:current, notices:notices, disconnected:disconnected}
}
if (typeof module !== "undefined") module.exports={label,snapshot,transition}
