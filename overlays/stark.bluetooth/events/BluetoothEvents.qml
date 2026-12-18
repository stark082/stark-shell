// SPDX-License-Identifier: GPL-3.0-only
pragma Singleton
import QtQuick
import Quickshell.Io
import Quickshell.Bluetooth
import "Model.js" as Model
import "../../stark.bar/menu-bridge" as Integration

QtObject {
    id:root
    property var adapterPower: ({})
    property Process powerObserver: Process {
        command: ["python3", "-I", decodeURIComponent(Qt.resolvedUrl("adapter_power.py").toString().slice(7))]
        running: true
        stdout: SplitParser {
            onRead: line => {
                try { root.adapterPower = JSON.parse(line) }
                catch (err) { console.warn("Invalid BlueZ adapter power snapshot:", err) }
            }
        }
        onExited: root.adapterPower = ({})
    }
    property bool armed:false
    property var previous:({})
    readonly property var current:Model.snapshot(Bluetooth.devices?.values ?? [])
    function reconcile() {
        var change=Model.transition(previous,current,armed)
        previous=change.snapshot
        if (typeof Integration.Bridge.notifyBluetoothDisconnected === "function")
            change.disconnected.forEach(name=>Integration.Bridge.notifyBluetoothDisconnected(name))
        change.notices.forEach(name=>Integration.Bridge.notifyBluetooth(name))
    }
    onCurrentChanged:reconcile()
    // Do not announce devices that were already connected when the shell loaded.
    property Timer startup:Timer {
        interval:1000;running:true;repeat:false
        onTriggered:{root.previous=root.current;root.armed=true}
    }
}
