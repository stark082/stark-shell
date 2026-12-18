const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const m = require('../overlays/stark.bluetooth/events/Model.js');
let cases = 0;
function test(name, fn) { fn(); cases++; }
const a = {address:'AA:BB:CC:DD:EE:01',deviceName:'Headphones',connected:true};
const b = {address:'AA:BB:CC:DD:EE:02',name:'Keyboard',connected:true};
const initial = m.snapshot([a]);
test('startup remains quiet', () => assert.deepEqual(m.transition({},initial,false).notices,[]));
test('new connection announces', () => assert.deepEqual(m.transition({},initial,true).notices,['Headphones']));
test('repeated updates deduplicate', () => assert.deepEqual(m.transition(initial,m.snapshot([a]),true).notices,[]));
test('disconnect retains last device label', () => assert.deepEqual(m.transition(initial,{},true).disconnected,['Headphones']));
test('connected flag change announces once', () => {
 const off=m.snapshot([{...a,connected:false}]);
 assert.deepEqual(m.transition(initial,off,true).disconnected,['Headphones']);
 assert.deepEqual(m.transition(off,{},true).disconnected,[]);
});
test('startup removal stays quiet', () => assert.deepEqual(m.transition(initial,{},false).disconnected,[]));
test('replacement distinguishes disconnect from connect', () => {
 const change=m.transition(initial,m.snapshot([b]),true);
 assert.deepEqual(change.disconnected,['Headphones']);
 assert.deepEqual(change.notices,['Keyboard']);
});
test('reconnection announces again', () => assert.deepEqual(m.transition({},initial,true).notices,['Headphones']));
test('simultaneous devices', () => assert.deepEqual(m.transition({},m.snapshot([a,b]),true).notices,['Headphones','Keyboard']));
test('rename is not reconnection', () => assert.deepEqual(m.transition(initial,m.snapshot([{...a,deviceName:'Renamed'}]),true).notices,[]));
test('QML array-like values supported', () => assert.deepEqual(m.snapshot({0:a,length:1}),initial));
test('invalid and disconnected nodes ignored', () => assert.deepEqual(m.snapshot([null,{...a,connected:false},{...a,address:'invalid'}]),{}));
test('duplicate device is announced once', () => assert.equal(m.transition({},m.snapshot([a,a]),true).notices.length,1));
test('device names bounded and cleaned', () => {assert.equal(m.label('x'.repeat(500)).length,120);assert.equal(m.label('A\nB\0C'),'A B C');});
test('markup stays literal', () => assert.equal(m.label('<img src="https://example.invalid/tracker">'),'<img src="https://example.invalid/tracker">'));
test('new text sinks explicitly plain text', () => {
 const qml=fs.readFileSync(path.join(__dirname,'../overlays/stark.bar/NotchHost.qml'),'utf8');
 const start=qml.indexOf('visible:host.showingNotice && !host.showingDeck && !host.opened');
 assert.ok(start >= 0, 'compact notification view exists');
 const notice=qml.slice(start);
 assert.equal((notice.match(/\bText\s*\{/g)||[]).length,3);
 assert.equal((notice.match(/textFormat:\s*Text\.PlainText/g)||[]).length,3);
});
console.log(`Bluetooth events: ${cases} regression cases passed`);
