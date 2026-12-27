import QtQuick
import QtQuick.Shapes

Rectangle {
    id: root

    property string path
    property bool filled: false
    property real iconSize: 24
    property real strokeWidth: 1.8
    property color iconColor: "white"
    property string label: ""

    signal clicked()

    width: 48
    height: 48
    radius: 10
    color: "transparent"

    opacity: enabled ? 1 : 0.35

    activeFocusOnTab: true
    border.width: activeFocus ? 2 : 0
    border.color: iconColor

    Accessible.role: Accessible.Button
    Accessible.name: label
    Accessible.onPressAction: root.clicked()

    Keys.onSpacePressed: root.clicked()
    Keys.onReturnPressed: root.clicked()

    Shape {
        anchors.centerIn: parent

        width: 24
        height: 24
        scale: root.iconSize / 24

        preferredRendererType: Shape.CurveRenderer

        ShapePath {
            strokeColor: root.iconColor
            strokeWidth: root.strokeWidth
            fillColor: root.filled ? root.iconColor : "transparent"
            capStyle: ShapePath.RoundCap
            joinStyle: ShapePath.RoundJoin

            PathSvg { path: root.path }
        }
    }

    MouseArea {
        anchors.fill: parent
        cursorShape: Qt.PointingHandCursor
        onClicked: root.clicked()
    }
}
