"""Smoke-test built service on a private bus. Argument: directory from the Stark build command."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

QML = '''import QtQuick
import Quickshell
import Quickshell.Io
import QtTest
import "plugins/stark.bar" as Bar
import "plugins/stark.notifications" as Notifications
import "plugins/stark.bar/menu-bridge" as Island
ShellRoot {
    Notifications.Service { id: service }
    Notifications.WifiNotices { id: simulatedWifi; available: true; connected: false }
    TestEvent { id: mouse }
    IpcHandler {
        target: "testNotch"
        function setWifi(on: bool): void { simulatedWifi.connected = on }
        function bluetooth(): void { host.notifyBluetooth("Test headset", true) }
        function hideBar(): void { barModel.barHidden = true }
        function position(edge: string): void { barModel.position = edge }
        function cards(): string {
            const deck = host.notificationSurface.children[0]
            if (!deck?.visible || !host.showingDeck) return "[]"
            return JSON.stringify(deck.children.filter(c => c.row?.key && c.opacity > 0.01)
                .map(c => ({ title:c.row.summary, group:c.row.groupKey, y:c.y, height:c.height,
                              borderless:c.children.some(part => part.visible && part.borderSpec
                                  && Qt.colorEqual(part.borderSpec.color, "transparent")
                                  && !part.borderSpec.gradient?.enabled),
                              selected:c.selected, expanded:c.expanded })))
        }
        function hoverCard(title: string): bool {
            const deck = host.notificationSurface.children[0]
            const card = deck?.children.find(c => c.row?.summary === title)
            return !!card && mouse.mouseMove(card, card.width / 2, 5, 1, Qt.NoButton, Qt.NoModifier)
        }
        function leave(): bool { return mouse.mouseMove(host, 3, host.height - 3, 1, Qt.NoButton, Qt.NoModifier) }
        function wheel(): bool {
            const deck = host.notificationSurface.children[0]
            return mouse.mouseWheel(deck, 20, 12, Qt.NoButton, Qt.NoModifier, 0, -120, 1)
        }
        function key(key: int, text: string): bool { return service.keyboardPressed(key, text) }

    }
    FloatingWindow {
        visible: true
        implicitWidth: 800
        implicitHeight: 500
        QtObject {
            id: barModel
            property string position: "top"
            property var barConfig: ({background: "opaque"})
            property bool barHidden: false
            property color background: "black"
            property color barForeground: "white"
            property string fontFamily: "sans-serif"
            function requestPopout(panel) {}
            function releasePopout(panel) {}
        }
        Bar.NotchHost { id: host; anchors.fill: parent; bar: barModel; stripHeight: barModel.barHidden ? 0 : 26; screenName: service.targetDisplayName }
    }
}'''


def session(root):
    shell = root/'shell.qml'
    def ipc(method, *args):
        r = subprocess.run(['qs','-p',shell,'ipc','call','notifications',method,*args],
                           text=True, capture_output=True, timeout=5)
        return r.stdout.strip()
    def notch(method, *args):
        return subprocess.check_output(['qs','-p',shell,'ipc','call','testNotch',method,*args],
                                       text=True,timeout=5).strip()
    def expect(count, island):
        for _ in range(45):
            try:
                state = json.loads(ipc('probe'))
            except ValueError:
                state = {}
            if state.get('toasts') == count and state.get('island') is island:
                return
            time.sleep(.1)
        raise RuntimeError(f'Expected {count} toasts, island={island}, got {state}')
    def send(*options):
        subprocess.run(['notify-send','-a','Stark Test',*options,'Test alert'],
                       stdout=subprocess.DEVNULL,check=True,timeout=6)
    with (root/'output.log').open('w') as log:
        process = subprocess.Popen(['qs','-p',shell],stdout=log,stderr=log)
        try:
            expect(0,False)
            def alert(app, title, body='Body'):
                subprocess.run(['notify-send','-t','30000','-a',app,title,body], check=True)
            def cards():
                time.sleep(.35)
                return json.loads(notch('cards'))
            def probe():
                return json.loads(ipc('probe'))
            ipc('showHistory')
            expect(1,True)
            assert cards()
            ipc('dismissAll')
            expect(0,False)
            alert('Mail','Earlier')
            alert('Chat','Conversation')
            alert('Mail','Latest')
            expect(3,True)
            assert probe()['groups'] == 2
            by_title = {c['title']:c for c in cards()}
            assert set(by_title) == {'Earlier','Conversation','Latest'}, by_title
            assert by_title['Earlier']['group'] == by_title['Latest']['group']
            overlap = by_title['Earlier']['y'] - by_title['Latest']['y']
            assert 0 < overlap < by_title['Latest']['height']
            assert notch('hoverCard','Latest') == 'true'
            expanded = {c['title']:c for c in cards()}
            assert all(c['borderless'] for c in expanded.values())
            assert expanded['Earlier']['expanded'] and not expanded['Conversation']['expanded'], expanded
            assert expanded['Earlier']['y'] >= expanded['Latest']['y'] + expanded['Latest']['height'] - 1
            assert notch('wheel') == 'true'
            assert {c['title']:c['y'] for c in cards()} == {t:c['y'] for t,c in expanded.items()}
            assert notch('leave') == 'true'
            time.sleep(.4)
            assert not probe()['expanded']
            assert ipc('keyboard') == 'on'
            assert [c['title'] for c in cards() if c['selected']] == ['Latest']
            assert notch('key','16777237','') == 'true'  # Qt.Key_Down
            assert [c['title'] for c in cards() if c['selected']] == ['Earlier']
            assert notch('key','16777216','') == 'true'  # Qt.Key_Escape
            assert not probe()['keyboardMode']
            ipc('dismissAll')
            expect(0,False)
            ipc('showHistory')
            expect(3,True)
            assert probe()['groups'] == 2 and len(cards()) == 3
            ipc('dismissAll')
            expect(0,False)
            for site in ('one.example','two.example','one.example'):
                alert('Google Chrome',site, f'<a href="https://{site}/">{site}</a> body')
            expect(3,True)
            assert {c['group'] for c in cards()} == {'web:one.example','web:two.example'}
            ipc('dismissAll')
            expect(0,False)
            notch('bluetooth')
            send()
            expect(1,False)
            assert probe()['islandWaiting']
            expect(1,True)
            ipc('dismissAll')
            expect(0,False)
            notch('position','bottom')
            send()
            expect(1,False)
            ipc('dismissAll')
            expect(0,False)
            notch('position','top')
            notch('hideBar')
            for connected in ('true','false'):
                notch('setWifi',connected)
                expect(1,True)
                assert cards()
                ipc('dismissAll')
                expect(0,False)
            with subprocess.Popen(['notify-send','-e','-t','30000','-a','Stark Test',
                                   '-A','first=First','-A','second=Second','Action test','Full message'],
                                   stdout=subprocess.PIPE,text=True) as sender:
                try:
                    expect(1,True)
                    assert ipc('keyboard') == 'on'
                    assert notch('key','50','2') == 'true'
                    assert sender.communicate(timeout=4)[0].strip() == 'second'
                finally:
                    if sender.poll() is None: sender.terminate()
            expect(0,False)
            ipc('setDnd','true')
            send()
            expect(0,False)
            ipc('setDnd','false')
        except Exception:
            print((root/'output.log').read_text()[-3500:], file=sys.stderr)
            raise
        finally:
            process.terminate()
            process.wait(timeout=5)


if sys.argv[1] == '--private':
    session(Path(sys.argv[2]))
else:
    built = Path(sys.argv[1]).resolve()
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for rel in ('Commons','Ui'):
            shutil.copytree(Path('/usr/share/omarchy/shell')/rel,root/rel)
        shutil.copytree(built,root/'plugins')
        # Substitute the Wayland window only. The production deck is mounted in the real notch.
        service = root/'plugins/stark.notifications/Service.qml'
        code = service.read_text()
        start = code.index('    PanelWindow {',code.index('id: surfaceVariants'))
        end = code.index('      Item {',code.index('mask: Region',start))
        service.write_text(code[:start] + """    Item {
      id: surface
      required property var modelData
      readonly property bool showingNotifications: service.showsOn(String(modelData.name))
      readonly property var margins: service.marginsFor(String(modelData.name))
      readonly property bool stepAside: false
      readonly property bool takesKeyboard: service.keyboardMode
""" + code[end:])
        (root/'shell.qml').write_text(QML)
        runtime=root/'runtime'
        runtime.mkdir(mode=0o700)
        env={'HOME':tmp,'XDG_CONFIG_HOME':str(root/'config'),'XDG_STATE_HOME':str(root/'state'),
             'XDG_RUNTIME_DIR':str(runtime),'QT_QPA_PLATFORM':'offscreen','QT_QUICK_BACKEND':'software',
             'PATH':'/usr/bin','DBUS_SYSTEM_BUS_ADDRESS':'unix:path='+str(root/'no-system-bus'),
             'OMARCHY_PATH':'/usr/share/omarchy'}
        subprocess.run(['dbus-run-session','--',sys.executable,'-B',__file__,'--private',tmp],
                       env=env,check=True,timeout=90)
        print('Private notification service smoke test passed.')
