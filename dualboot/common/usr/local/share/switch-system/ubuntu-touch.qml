import QtQuick 2.12
Rectangle {
    width: 800; height: 1200; color: "#f7f7f7"
    readonly property real u: Math.min(width, height) / 40
    Column {
        anchors.centerIn: parent; spacing: u * 2; width: parent.width * 0.8
        Text { width: parent.width; wrapMode: Text.WordWrap; horizontalAlignment: Text.AlignHCenter; font.pixelSize: u * 2.4; color: "#222"
            text: "Restart into Ubuntu Touch?" }
        Text { width: parent.width; wrapMode: Text.WordWrap; horizontalAlignment: Text.AlignHCenter; font.pixelSize: u * 1.4; color: "#555"
            text: "Save your work first. The tablet will keep starting Ubuntu Touch until you switch back." }
        Rectangle { id: yes; width: parent.width; height: u * 5; radius: u / 2; color: "#e95420"
            Text { anchors.centerIn: parent; text: "Restart"; color: "white"; font.pixelSize: u * 1.8 }
            MouseArea { anchors.fill: parent; onClicked: { console.log("SWITCH-CONFIRMED"); Qt.quit() } } }
        Rectangle { width: parent.width; height: u * 5; radius: u / 2; color: "#d0d0d0"
            Text { anchors.centerIn: parent; text: "Cancel"; color: "#222"; font.pixelSize: u * 1.8 }
            MouseArea { anchors.fill: parent; onClicked: Qt.quit() } }
    }
}
