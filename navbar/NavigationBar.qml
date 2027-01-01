import QtQuick 2.15
import Lomiri.Components 1.3

// Back, home and recent apps at the bottom of the screen, as on Android.
Rectangle {
    id: bar

    signal back()
    signal home()
    signal recents()

    color: "black"

    MouseArea { anchors.fill: parent } // nothing below gets touches between the buttons

    Row {
        anchors.fill: parent

        Repeater {
            model: ["back", "home", "recents"]

            MouseArea {
                id: button
                objectName: modelData + "Button"
                width: bar.width / 3
                height: bar.height
                onClicked: bar[modelData]()

                Rectangle {
                    anchors.centerIn: parent
                    width: units.gu(9)
                    height: parent.height - units.gu(0.6)
                    radius: height / 2
                    color: "white"
                    opacity: button.pressed ? 0.25 : 0
                    Behavior on opacity { NumberAnimation { duration: 120 } }
                }

                Canvas {
                    visible: modelData === "back"
                    anchors.centerIn: parent
                    width: units.gu(1.8)
                    height: width
                    onPaint: {
                        var c = getContext("2d"), l = units.dp(2);
                        c.clearRect(0, 0, width, height);
                        c.strokeStyle = "white";
                        c.lineWidth = l;
                        c.lineJoin = "round";
                        c.beginPath();
                        c.moveTo(width - l, l);
                        c.lineTo(l, height / 2);
                        c.lineTo(width - l, height - l);
                        c.closePath();
                        c.stroke();
                    }
                }

                Rectangle {
                    visible: modelData !== "back"
                    anchors.centerIn: parent
                    width: modelData === "home" ? units.gu(1.8) : units.gu(1.6)
                    height: width
                    radius: modelData === "home" ? width / 2 : units.dp(2)
                    color: "transparent"
                    border { color: "white"; width: units.dp(2) }
                }
            }
        }
    }
}
