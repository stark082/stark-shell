import QtQuick

// A deck keeps the same cards, input handlers and timers as it moves between surfaces.
Item {
  required property var host
  required property Item fallback
  required property real fallbackInset
  property real fallbackRightMargin: fallbackInset
  readonly property bool inIsland: !!host?.notificationSurface
  parent: inIsland ? host.notificationSurface : fallback
  x: inIsland ? 0 : fallback.width - width - fallbackRightMargin
}
