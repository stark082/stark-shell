"""Run the shipped island outline in Qt Quick's offscreen renderer, with no desktop IPC."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
RUNNER = shutil.which('qmltestrunner6') or '/usr/lib/qt6/bin/qmltestrunner'


@unittest.skipUnless(Path(RUNNER).exists(), 'Qt Quick Test runtime unavailable')
class IslandGraphics(unittest.TestCase):
    def test_square_rounded_and_expanded(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            common = work/'qs/Commons'
            common.mkdir(parents=True)
            (common/'qmldir').write_text('module qs.Commons\nsingleton Style 1.0 Style.qml\nsingleton Color 1.0 Color.qml\nsingleton I18n 1.0 I18n.qml\n')
            (common/'Style.qml').write_text('pragma Singleton\nimport QtQml\nQtObject { property int cornerRadius: 8; property var font: ({body:14,bodySmall:12}); function duration(ms) { return ms } }')
            (common/'Color.qml').write_text('pragma Singleton\nimport QtQuick\nQtObject { property color accent: "red" }')
            (common/'I18n.qml').write_text('pragma Singleton\nimport QtQml\nQtObject { function t(id) { return id } }')
            bridge = work/'menu-bridge'
            bridge.mkdir()
            (bridge/'qmldir').write_text('singleton Bridge 1.0 Bridge.qml\n')
            (bridge/'Bridge.qml').write_text('pragma Singleton\nimport QtQml\nQtObject { property var desktopNotice: null; signal desktopClicked(string key); function registerHost(x) {} function unregisterHost(x) {} }')
            for f in ('BarShape.qml','Slant.js','NotchHost.qml'):
                shutil.copy2(ROOT/'overlays/stark.bar'/f, work/f)
            (work/'tst_shape.qml').write_text('''import QtQuick
import QtTest
import "menu-bridge" as Island
Rectangle {
    id: canvas
    color: "black"
    width: 360
    height: 160
    BarShape { id: shape; anchors.fill: parent; backgroundColor: "white" }
    QtObject {
        id: barModel
        property var barConfig: ({background:"opaque"})
        property bool barHidden: false
        property color background: "black"
        property color barForeground: "white"
        property string fontFamily: "sans-serif"
        function requestPopout(item) {}
        function releasePopout(item) {}
    }
    QtObject {
        id: panel
        property bool opened: false
        property int embeddedWidth: 180
        property int embeddedHeight: 70
        property int cardWidth: 340
        property int cardHeight: 75
    }
    NotchHost { id: host; width: 360; height: 160; visible: false; bar: barModel }
    TestCase {
        name: "IslandShape"
        when: windowShown
        SignalSpy { id: noticeClicks; target: Island.Bridge; signalName: "desktopClicked" }
        function test_notification() {
            host.visible = true
            Island.Bridge.desktopNotice = {screen:host.screenName, key:"test", app:"Stark test", summary:"<b>plain text</b>"}
            compare(host.showingNotice, true)
            compare(host.desktopNotice.summary, "<b>plain text</b>")
            tryCompare(host, "drawnHang", host.hang)
            mouseClick(host, host.width / 2, host.stripHeight + host.drawnHang / 2)
            compare(noticeClicks.count, 1)
            compare(noticeClicks.signalArguments[0][0], "test")
            host.openMenu(panel)
            compare(host.desktopNotice, null)
            host.close()
            Island.Bridge.desktopNotice = null
            compare(host.showingNotice, false)
            host.visible = false
        }
        function test_panel_host() {
            host.visible = true
            host.openCalendar(panel)
            tryCompare(host, "calendarRevealed", true)
            tryCompare(host, "drawnWidth", 220)
            compare(host.calendarSurface.width, 180)
            host.openWeather(panel)
            compare(host.page, "weather")
            host.openAudio(panel)
            compare(host.page, "audio")
            host.openMenu(panel)
            let visibleWidth = host.panelWidth
            barModel.barHidden = true
            compare(host.panelWidth, visibleWidth)
            host.forceActiveFocus()
            keyClick(Qt.Key_Escape)
            tryCompare(host, "opened", false)
            host.notifyBluetooth("Buds")
            tryCompare(host, "noticeActive", true)
            compare(host.noticeConnected, true)
            host.notifyBluetooth("Keyboard", false)
            tryCompare(host, "noticeDevice", "Keyboard", 2200)
            compare(host.noticeConnected, false)
            tryCompare(host, "noticeActive", false, 2200)
            barModel.barHidden = false
            host.visible = false
        }
        function test_profiles() {
            shape.drawers = [{center: 180, width: 120, hang: 12}]
            shape.square = true
            shape.radius = 0
            let sharp = shape.outline(true)
            verify(!sharp.includes(" Q "))
            verify(sharp.includes("38.00"))
            shape.square = false
            shape.radius = 24
            verify(shape.outline(true).includes(" Q "))
            shape.drawers = [{center: 180, width: 240, hang: 84}]
            verify(shape.outline(true).includes("110.00"))
            verify(waitForRendering(shape))
            let shot = grabImage(canvas)
            verify(shot.width >= 360)
            verify(shot.green(180, 72) > 200)
            verify(shot.green(10, 130) < 20)
        }
    }
}''')
            runtime = work/'runtime'
            runtime.mkdir(mode=0o700)
            env = {'HOME': tmp, 'XDG_CONFIG_HOME': tmp, 'XDG_RUNTIME_DIR': str(runtime), 'PATH': os.defpath,
                   'DBUS_SESSION_BUS_ADDRESS': 'unix:path='+str(work/'no-bus'),
                   'DBUS_SYSTEM_BUS_ADDRESS': 'unix:path='+str(work/'no-bus'),
                   'QT_QPA_PLATFORM': 'offscreen', 'QT_QUICK_BACKEND': 'software', 'LC_ALL':'C'}
            result = subprocess.run([RUNNER, '-input', tmp, '-import', tmp], env=env, capture_output=True,
                                    text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

