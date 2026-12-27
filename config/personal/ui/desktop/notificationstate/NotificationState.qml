pragma Singleton

import QtQuick

QtObject {
    property int unread: 0
    property bool doNotDisturb: false
    property bool centreOpened: false

    signal toggleCentre()
    signal toggleDnd()
}
