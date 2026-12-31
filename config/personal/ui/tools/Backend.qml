import QtQuick
import Quickshell
import Quickshell.Io

// Talks to the Python side: one JSON request and one JSON answer per line.
Item {
    id: root

    property int count: 0
    property var waiting: ({})
    property var early: []
    property bool ready: false

    // done(data, error) is called once, with one of the two set. progress(text)
    // may be called before that. Gives a number that cancel() takes.
    function ask(request, done, progress) {
        count += 1
        request.id = count
        waiting[count] = { done: done, progress: progress }
        send(request)
        return count
    }

    function cancel(id) {
        if (waiting[id])
            send({ kind: "cancel", target: id })
    }

    function send(request) {
        const line = JSON.stringify(request) + "\n"

        // Anything written before the program has started would be lost.
        if (ready)
            server.write(line)
        else
            early.push(line)
    }

    Process {
        id: server

        running: true
        stdinEnabled: true
        command: [
            "python3",
            Quickshell.env("HOME") + "/.config/personal/tools/server.py"
        ]

        stdout: SplitParser {
            onRead: line => {
                let reply

                try {
                    reply = JSON.parse(line)
                } catch (error) {
                    console.warn("Unreadable answer:", line.slice(0, 200))
                    return
                }

                const asked = root.waiting[reply.id]

                if (!asked)
                    return

                if (reply.progress !== undefined) {
                    asked.progress?.(reply.progress)
                    return
                }

                delete root.waiting[reply.id]
                asked.done(reply.data || null, reply.error || "")
            }
        }

        stderr: SplitParser {
            onRead: line => console.warn(line)
        }

        onStarted: {
            root.ready = true
            root.early.forEach(line => server.write(line))
            root.early = []
        }

        onExited: {
            const lost = root.waiting
            root.waiting = {}

            for (const id in lost)
                lost[id].done(null, "The tools stopped working. Close and open this window.")
        }
    }
}
