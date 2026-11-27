// SPDX-License-Identifier: GPL-3.0-only
pragma Singleton
import QtQuick
import Quickshell.Bluetooth
import "Model.js" as Model
import "../../stark.bar/menu-bridge" as Integration

QtObject {
    id:root
    property bool armed:false
    property var previous:({})
    readonly property var current:Model.snapshot(Bluetooth.devices?.values ?? [])
    function reconcile() {
        var change=Model.transition(previous,current,armed)
        previous=change.snapshot
        change.notices.forEach(name=>Integration.Bridge.notifyBluetooth(name))
    }
    onCurrentChanged:reconcile()
    // Do not announce devices that were already connected when the shell loaded.
    property Timer startup:Timer {
        interval:1000;running:true;repeat:false
        onTriggered:{root.previous=root.current;root.armed=true}
    }
}
