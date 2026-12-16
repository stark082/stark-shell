import QtQuick
import Quickshell
import Quickshell.Networking
import qs.Commons as Commons

Item {
  id: watcher

  property bool available: Networking.backend === NetworkBackendType.NetworkManager
  property bool connected: (Networking.devices?.values ?? []).some(
    device => device && device.type === DeviceType.Wifi && device.connected)
  property bool initialized: false
  property bool previous: false

  // Allow the device list to settle after startup and during a handover.
  // Only stable transitions emit a transient desktop notification.
  onAvailableChanged: {
    initialized = false
    if (settle) settle.restart()
  }
  onConnectedChanged: if (settle) settle.restart()
  Timer {
    id: settle
    running: true
    interval: 1000
    onTriggered: {
      if (!watcher.available) return
      const changed = watcher.initialized && watcher.connected !== watcher.previous
      watcher.previous = watcher.connected
      watcher.initialized = true
      if (changed)
        Quickshell.execDetached(["notify-send", "--transient", "--urgency=low", "--app-name=Wi-Fi",
          "--", Commons.I18n.t(watcher.connected ? "network.connected" : "network.disconnected")])
    }
  }
}
