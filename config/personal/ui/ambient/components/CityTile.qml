import QtQuick

// A year of contributions as a city at night. The moon, buildings,
// reflections and month labels are painted once per data change; only the
// rain on top moves.
Tile {
    id: root

    required property var github

    property bool raining: false
    property bool slow: false

    readonly property real footprint: 0.84
    readonly property var heights: [2, 24, 52, 88, 132]

    readonly property real weekX: 22.8 * (designWidth - 156.6) / 1208.4
    readonly property real originY: designHeight - 132
    readonly property real moonX: 985 * designWidth / 1365

    // Rain left of this stays short so it never crosses the headline.
    readonly property real headlineEdge: 600

    readonly property var monthNames: ["Jan", "Feb", "Mar", "Apr", "May",
        "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

    readonly property string glyphs:
        "!$%&*+/<=>?@[]^_{}|~0123456789ABCDEFGHJKLMNPQRSTUVWXYZ"

    function rng(seed) {
        return () => (seed = seed * 16807 % 2147483647) / 2147483647
    }

    // Seeded by date: a day keeps its height as the calendar moves on.
    function seedFor(date) {
        let hash = 7
        for (const c of date)
            hash = (hash * 31 + c.charCodeAt(0)) % 2147483647
        return hash || 7
    }

    function point(week, day, height) {
        return [32 + week * weekX + day * 12,
                originY - week * 3.6 + day * 9.6 - (height || 0)]
    }

    // [{ week, day, date, level, height, hot }]
    readonly property var buildings: {
        const days = []

        github.weeks.forEach((week, w) => {
            for (const day of week) {
                const random = rng(seedFor(day.date))
                random()

                days.push({
                    week: w,
                    day: day.weekday,
                    date: day.date,
                    level: day.level,
                    count: day.count,
                    height: heights[day.level]
                        + (day.level > 0 ? random() * 14 : 0),
                    hot: false
                })
            }
        })

        // A streak still counts while today is empty.
        let i = days.length - 1

        if (i >= 0 && days[i].count === 0)
            i--

        for (let left = github.currentStreak; left > 0 && i >= 0; left--, i--)
            days[i].hot = true

        return days
    }

    readonly property var activeByWeek: {
        const result = {}

        for (const b of buildings) {
            if (b.level > 0)
                (result[b.week] = result[b.week] || []).push(b)
        }

        return result
    }

    // One entry per drop: the week it falls in. Built from activeByWeek, so a
    // new drop always finds this year's roofs.
    readonly property var drops: {
        const result = []

        for (const week in activeByWeek) {
            const total = activeByWeek[week].reduce((sum, b) => sum + b.level, 0)

            for (let i = 0; i < Math.ceil(total / 5); i++)
                result.push(Number(week))
        }

        return result
    }

    onBuildingsChanged: city.requestPaint()

    Canvas {
        id: city

        readonly property real u: root.theme.unit

        width: root.width
        height: root.height
        transformOrigin: Item.TopLeft
        scale: 1 / u

        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()
        onUChanged: requestPaint()

        function shade(hex, k) {
            const c = Qt.color(hex)
            return Qt.rgba(c.r * k, c.g * k, c.b * k, 1)
        }

        Connections {
            target: root.theme.palette
            function onDataChanged() { city.requestPaint() }
        }

        onPaint: {
            const g = getContext("2d")

            g.reset()
            g.clearRect(0, 0, width, height)
            g.scale(u, u)

            paintMoon(g)
            paintCity(g)
        }

        function paintMoon(g) {
            const cx = root.moonX
            const cy = 232
            const radius = 188
            const random = root.rng(99)

            const glow = g.createRadialGradient(
                cx, cy, radius * 0.6, cx, cy, radius * 1.9)
            glow.addColorStop(0, root.theme.fade(root.theme.accentDeep, 0.45))
            glow.addColorStop(1, root.theme.fade(root.theme.accentDeep, 0))
            g.fillStyle = glow
            g.fillRect(cx - 425, 0, 850, 640)

            const ink = g.createLinearGradient(0, cy - radius, 0, cy + radius)
            ink.addColorStop(0, root.theme.accent)
            ink.addColorStop(0.45, root.theme.accent)
            ink.addColorStop(1, root.theme.now)
            g.fillStyle = ink

            g.font = "600 13px '" + root.theme.mono + "'"
            g.textAlign = "center"
            g.textBaseline = "middle"

            const craters = [[-60, -50, 42], [40, 20, 56], [-30, 80, 34],
                             [80, -80, 28], [-110, 30, 24]]

            for (let y = -radius; y <= radius; y += 12) {
                for (let x = -radius; x <= radius; x += 9) {
                    const q = Math.hypot(x, y) / radius

                    if (q > 1)
                        continue

                    let b = 0.86 - 0.238 * x / radius - 0.2 * q
                        + (random() - 0.5) * 0.18

                    for (const c of craters) {
                        if (Math.hypot(x - c[0], y - c[1]) < c[2])
                            b -= 0.32
                    }

                    b = Math.max(0.08, Math.min(1, b))

                    g.globalAlpha = 0.18 + b * 0.62
                    g.fillText(".:-=+*#%@"[Math.min(8, Math.floor(b * 9))],
                               cx + x, cy + y)
                }
            }

            g.globalAlpha = 1
        }

        function quad(g, points, fill) {
            g.fillStyle = fill
            g.beginPath()
            points.forEach((p, i) =>
                i ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1]))
            g.closePath()
            g.fill()
        }

        function paintCity(g) {
            const F = root.footprint
            const colorOf = b =>
                (b.hot ? root.theme.streakLevels : root.theme.levels)[b.level]

            for (const b of root.buildings) {
                if (b.day !== 6)
                    continue

                const left = root.point(b.week, 6 + F)
                const right = root.point(b.week + F, 6 + F)
                const length = 14 + b.height * 0.8

                const fill = g.createLinearGradient(
                    0, left[1], 0, left[1] + length)
                fill.addColorStop(0, root.theme.fade(colorOf(b), 0.4))
                fill.addColorStop(1, root.theme.fade(colorOf(b), 0))

                quad(g, [left, right, [right[0], right[1] + length],
                         [left[0], left[1] + length]], fill)
            }

            const ordered = root.buildings.slice().sort(
                (a, b) => a.day - b.day || b.week - a.week)

            for (const b of ordered) {
                const { week: w, day: d, height: h } = b
                const color = colorOf(b)
                const random = root.rng(root.seedFor(b.date) + 1)
                const up = p => [p[0], p[1] - h]

                const A = root.point(w, d)
                const B = root.point(w + F, d)
                const C = root.point(w + F, d + F)
                const D = root.point(w, d + F)

                const front = g.createLinearGradient(0, D[1] - h, 0, D[1])
                front.addColorStop(0, shade(color, 0.72))
                front.addColorStop(1, shade(color, 0.34))

                quad(g, [up(D), up(C), C, D], front)
                quad(g, [up(A), up(D), D, A], shade(color, 0.3))
                quad(g, [up(A), up(B), up(C), up(D)], color)

                if (h <= 20)
                    continue

                random()

                for (let y = 7; y < h - 5; y += 8) {
                    for (let i = 0; i < 3; i++) {
                        if (random() < 0.42)
                            continue

                        const x = 3 + i * 5.4

                        g.fillStyle = random() < 0.3
                            ? "#FFF1E0"
                            : Qt.rgba(1, 1, 1, 0.33)

                        g.fillRect(D[0] + x,
                                   D[1] - h + y - x / root.weekX * 3.6,
                                   2.6, 3.6)
                    }
                }
            }

            g.fillStyle = root.theme.textMuted
            g.font = "500 14px '" + root.theme.sans + "'"
            g.textAlign = "left"
            g.textBaseline = "alphabetic"

            // Each month is named under the first week that starts in it.
            let previous = -1

            root.github.weeks.forEach((week, w) => {
                const month = week.length
                    ? Number(week[0].date.slice(5, 7)) - 1 : previous

                if (month !== previous && w > 0) {
                    const p = root.point(w, 7)
                    g.fillText(root.monthNames[month], p[0], p[1] + 24)
                }

                previous = month
            })
        }
    }

    // Every trail the rain can use, drawn once: a white head at the bottom, one
    // glyph every 15 px and a fading tail. Columns run through the lengths,
    // then the variants, then the plain and "now" colours.
    readonly property var trailLengths: [4, 9, 10, 11, 12, 13, 14, 15, 16, 17]
    readonly property int trailVariants: 3
    readonly property int trailColumns: trailLengths.length * trailVariants * 2
    readonly property int trailWidth: 14
    readonly property int trailHeight: 17 * 15

    property string trailSheet: ""

    Canvas {
        id: sheet

        readonly property real u: root.theme.unit

        visible: false
        width: root.trailColumns * root.trailWidth * u
        height: root.trailHeight * u

        onUChanged: requestPaint()

        Connections {
            target: root.theme.palette
            function onDataChanged() { sheet.requestPaint() }
        }

        onPaint: {
            const g = getContext("2d")
            fresh = true

            const perHue = root.trailLengths.length * root.trailVariants

            g.reset()
            g.clearRect(0, 0, width, height)
            g.scale(u, u)
            g.font = "600 14px '" + root.theme.mono + "'"
            g.textAlign = "center"
            g.textBaseline = "middle"

            for (let column = 0; column < root.trailColumns; column++) {
                const length = root.trailLengths[
                    column % root.trailLengths.length]

                for (let i = 0; i < length; i++) {
                    g.globalAlpha = i ? (1 - i / length) * 0.8 : 1
                    g.fillStyle = i === 0 ? root.theme.text
                        : column >= perHue ? root.theme.now
                        : root.theme.accent

                    g.fillText(
                        root.glyphs[Math.floor(Math.random() * root.glyphs.length)],
                        (column + 0.5) * root.trailWidth,
                        root.trailHeight - 7.5 - i * 15)
                }
            }
        }

        // Reading the image back emits painted() again, so only once per paint.
        property bool fresh: false

        onPainted: {
            if (!fresh)
                return

            fresh = false
            root.trailSheet = toDataURL("image/png")
        }
    }

    Item {
        id: rain

        anchors.fill: parent

        Repeater {
            id: field

            model: root.drops

            Item {
                id: drop

                required property int modelData

                property real sky
                property real roof
                property real head
                property real speed
                property int length
                property int hit: 0

                function aim(progress) {
                    const lit = root.activeByWeek[modelData]

                    if (!lit)
                        return

                    const b = lit[Math.floor(Math.random() * lit.length)]
                    const p = root.point(b.week + 0.4, b.day + 0.4, b.height)
                    const short = p[0] < root.headlineEdge
                    const lengths = root.trailLengths.length

                    const pick = short
                        ? 0 : 1 + Math.floor(Math.random() * (lengths - 1))
                    const variant =
                        Math.floor(Math.random() * root.trailVariants)
                        + (b.hot ? root.trailVariants : 0)

                    x = p[0]
                    roof = p[1]
                    sky = short ? roof - 90 : -20
                    head = sky + (roof - sky) * progress
                    length = root.trailLengths[pick]
                    speed = 8 + Math.random() * 9
                    hit = 0

                    trail.x = -(variant * lengths + pick) * root.trailWidth
                    trail.y = head + 7.5 - root.trailHeight - (sky - 7)
                }

                function step() {
                    head += speed
                    trail.y += speed

                    if (head >= roof && hit < 7)
                        hit++

                    if (head - length * 15 > roof)
                        aim(0)
                }

                Component.onCompleted: aim(Math.random())

                // Shows one column of the sheet, and only above the roof.
                Item {
                    x: -root.trailWidth / 2
                    y: drop.sky - 7
                    width: root.trailWidth
                    height: drop.roof + 5 - y
                    clip: true

                    Image {
                        id: trail

                        width: root.trailColumns * root.trailWidth
                        height: root.trailHeight
                        source: root.trailSheet
                    }
                }

                Rectangle {
                    visible: drop.hit > 0 && drop.hit < 7

                    width: 2 * (3 + drop.hit * 2.2)
                    height: width
                    x: -width / 2
                    y: drop.roof - height / 2
                    radius: width / 2

                    color: "transparent"
                    border.width: 1.2
                    border.color: root.theme.text
                    opacity: 1 - drop.hit / 7

                    transform: Scale {
                        origin.y: drop.hit * 2.2 + 3
                        yScale: 0.48
                    }
                }
            }
        }

        Timer {
            interval: root.slow ? 180 : 60
            repeat: true
            running: root.raining && field.count > 0

            onTriggered: {
                for (let i = 0; i < field.count; i++)
                    field.itemAt(i)?.step()
            }
        }
    }

    Column {
        x: 28
        y: 26

        Row {
            height: 24
            spacing: 4

            Label {
                anchors.verticalCenter: parent.verticalCenter
                theme: root.theme
                color: root.theme.textMuted
                text: root.github.login
                    ? "GitHub, " + root.github.login : "GitHub"

                MouseArea {
                    anchors.fill: parent
                    enabled: root.github.login.length > 0
                    cursorShape: Qt.PointingHandCursor
                    onClicked: Qt.openUrlExternally(
                        "https://github.com/" + root.github.login)
                }
            }

            IconButton {
                anchors.verticalCenter: parent.verticalCenter
                width: 44
                height: 44
                iconSize: 18
                iconColor: root.theme.textMuted
                label: "Refresh contributions"
                path: "M20 12a8 8 0 1 1-2.5-5.8M20 3v5h-5"
                enabled: !root.github.loading
                onClicked: root.github.refresh(true)
            }
        }

        Item { width: 1; height: 26 }

        Label {
            theme: root.theme
            text: root.github.available
                ? root.github.total.toString()
                    .replace(/\B(?=(\d{3})+$)/g, ",")
                : "–"

            size: 168
            weight: 600
            stretch: 75
            tracking: -0.03
            lineHeight: 0.86
            tabular: true
        }

        Item { width: 1; height: 18 }

        Label {
            theme: root.theme
            size: 26
            text: root.github.available
                ? "contributions in the past 12 months"
                : root.github.loading
                    ? "Loading contributions"
                    : "Contributions unavailable"
        }

        Item { width: 1; height: 34 }

        Row {
            visible: root.github.available
            spacing: 44

            Repeater {
                model: [
                    { value: root.github.today, label: "today" },
                    { value: root.github.lastSeven, label: "last 7 days" },
                    {
                        value: root.github.currentStreak
                            + (root.github.currentStreak === 1 ? " day" : " days"),
                        label: "current streak"
                            + (root.github.currentStreak > 0
                               && root.github.currentStreak
                                    === root.github.longestStreak
                                ? ", your longest" : ""),
                        streak: true
                    }
                ]

                Column {
                    required property var modelData

                    Label {
                        theme: root.theme
                        color: modelData.streak
                            ? root.theme.now : root.theme.text
                        text: modelData.value
                        size: 36
                        weight: 600
                        lineHeight: 1.1
                    }

                    Label {
                        theme: root.theme
                        color: root.theme.textMuted
                        text: modelData.label
                    }
                }
            }
        }
    }
}
