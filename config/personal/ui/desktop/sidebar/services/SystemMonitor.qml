import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Services.UPower

Item {
    id: root

    property bool active: false
    property bool ready: false

    property var data: ({})

    property var cpuHistory: []
    property var memoryHistory: []
    property var gpuHistory: []
    property var downloadHistory: []
    property var uploadHistory: []

    property int maxSamples: 60

    property string errorMessage: ""
    property string requestedProfile: ""
    property bool monitorFailed: false

    // Follows the daemon directly, so outside changes show immediately.
    readonly property string currentProfile:
        profileName(PowerProfiles.profile)

    readonly property bool changingProfile:
        profileProcess.running

    readonly property var cpu:
        data.cpu || ({})

    readonly property var memory:
        data.memory || ({})

    readonly property var battery:
        data.battery || ({})

    readonly property var network:
        data.network || ({})

    readonly property var storage:
        data.storage || []

    readonly property var graphics:
        data.graphics || []

    readonly property var system:
        data.system || ({})

    readonly property var dedicatedGpu:
        graphics.find(
            gpu => gpu.type === "Dedicated"
        ) || ({})

    readonly property var integratedGpu:
        graphics.find(
            gpu => gpu.type === "Integrated"
        ) || ({})

    function profileName(profile) {
        if (profile === PowerProfile.Performance)
            return "performance"

        if (profile === PowerProfile.PowerSaver)
            return "power-saver"

        return "balanced"
    }

    function profileFailure(profile, details) {
        const text = details.trim()

        if (profile === "performance"
            && text.includes("platform_profile"))
            return "Performance mode was refused by the laptop firmware."

        return text || "Unable to change power profile"
    }

    function appendSample(history, value) {
        if (value === undefined
            || value === null
            || !Number.isFinite(Number(value)))
            return history

        return history.concat([
            Number(value)
        ]).slice(-maxSamples)
    }

    function receive(line) {
        try {
            const sample = JSON.parse(line)

            if (!sample.cpu || !sample.memory)
                return

            data = sample

            cpuHistory = appendSample(
                cpuHistory,
                sample.cpu.usage
            )

            memoryHistory = appendSample(
                memoryHistory,
                sample.memory.usage
            )

            gpuHistory = appendSample(
                gpuHistory,
                dedicatedGpu.usage
            )

            downloadHistory = appendSample(
                downloadHistory,
                sample.network.download
            )

            uploadHistory = appendSample(
                uploadHistory,
                sample.network.upload
            )

            if (monitorFailed) {
                monitorFailed = false
                errorMessage = ""
            }

            ready = true

        } catch (error) {
            console.warn(
                "System monitor:",
                error
            )
        }
    }

    function changeProfile(profile) {
        if (profileProcess.running)
            return

        if (profile !== "performance"
            && profile !== "balanced"
            && profile !== "power-saver")
            return

        errorMessage = ""

        if (currentProfile === profile)
            return

        requestedProfile = profile

        profileProcess.command = [
            "powerprofilesctl",
            "set",
            profile
        ]

        profileProcess.running = true
    }

    function reset() {
        ready = false

        cpuHistory = []
        memoryHistory = []
        gpuHistory = []
        downloadHistory = []
        uploadHistory = []

        errorMessage = ""
        monitorFailed = false
    }

    onActiveChanged: {
        if (active) {
            reset()
            monitorProcess.running = true
        } else {
            monitorProcess.running = false
        }
    }

    Process {
        id: monitorProcess

        command: [
            "python3",
            Quickshell.env("HOME")
            + "/.config/personal/scripts/system-monitor"
        ]

        stdout: SplitParser {
            onRead: line => root.receive(line)
        }

        stderr: SplitParser {
            onRead: line => {
                console.warn(
                    "System monitor:",
                    line
                )
            }
        }

        onExited: (exitCode, exitStatus) => {
            if (root.active) {
                root.monitorFailed = true
                root.errorMessage =
                    "System monitor stopped"

                retryTimer.restart()
            }
        }
    }

    Timer {
        id: retryTimer

        interval: 2000

        repeat: false

        onTriggered: {
            if (root.active
                && !monitorProcess.running)
                monitorProcess.running = true
        }
    }

    Process {
        id: profileProcess

        stderr: StdioCollector {
            id: profileError
        }

        onExited: (exitCode, exitStatus) => {
            if (exitCode !== 0) {
                root.monitorFailed = false
                root.errorMessage = root.profileFailure(
                    root.requestedProfile,
                    profileError.text
                )
            }

            root.requestedProfile = ""
        }
    }
}