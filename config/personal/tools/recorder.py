#!/usr/bin/env python3
"""Records the screen. The desktop asks which screen, window or area to share.

Usage: recorder.py toggle | start [SOUND] [FPS] [POINTER] | stop
"""

import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

from common import HOME, STATE, ToolError, attempt

NOW, LAST = STATE / "recording.json", STATE / "recorder.json"
SOUNDS = {"No sound": [], "What you hear": ["system"], "Microphone": ["mic"], "Both": ["system", "mic"]}
QUALITY = {"Small file": 28, "Good": 22, "Best": 17}


def folder():
    base = attempt("xdg-user-dir", "VIDEOS").strip() or str(HOME / "Videos")
    return Path(base) / "Recordings"


def active():
    """The recording in progress, or nothing."""
    try:
        data = json.loads(NOW.read_text())
        command = Path(f"/proc/{data['pid']}/cmdline").read_bytes()
    except (OSError, ValueError, KeyError):
        return None
    return data if b"recorder.py" in command else None


def settings():
    try:
        saved = json.loads(LAST.read_text())
    except (OSError, ValueError):
        saved = {}
    return {"sound": "What you hear", "fps": "30", "pointer": "Yes", "quality": "Good", **saved}


def say(text, urgent=False):
    subprocess.run(["notify-send", "-a", "Screen recorder", *(["-u", "critical"] if urgent else []), "Screen recorder", text], check=False)


def stop():
    if not (data := active()):
        raise ToolError("Nothing is being recorded")
    os.kill(data["pid"], signal.SIGINT)


class Portal:
    """Asks the desktop for a picture of the screen."""

    NAME, PATH, CAST = "org.freedesktop.portal.Desktop", "/org/freedesktop/portal/desktop", "org.freedesktop.portal.ScreenCast"

    def __init__(self, Gio, GLib):
        self.Gio, self.GLib = Gio, GLib
        self.bus = Gio.bus_get_sync(Gio.BusType.SESSION)
        self.count, self.session = 0, None

    def call(self, method, signature, *args, options=None):
        """One request; the answer comes later as a signal."""
        self.count += 1
        token = f"personal{os.getpid()}_{self.count}"
        sender = self.bus.get_unique_name()[1:].replace(".", "_")
        path, loop, answer = f"{self.PATH}/request/{sender}/{token}", self.GLib.MainLoop(), {}

        def done(_bus, _sender, _path, _interface, _signal, parameters):
            answer["code"], answer["data"] = parameters.unpack()
            loop.quit()

        watch = self.bus.signal_subscribe(self.NAME, "org.freedesktop.portal.Request", "Response", path, None,
                                          self.Gio.DBusSignalFlags.NONE, done)
        options = {"handle_token": self.GLib.Variant("s", token), **(options or {})}
        self.bus.call_sync(self.NAME, self.PATH, self.CAST, method, self.GLib.Variant(signature, (*args, options)), None,
                           self.Gio.DBusCallFlags.NONE, -1, None)
        loop.run()
        self.bus.signal_unsubscribe(watch)
        if answer["code"]:
            raise ToolError("cancelled")
        return answer["data"]

    def open(self, pointer):
        V = self.GLib.Variant
        self.session = self.call("CreateSession", "(a{sv})", options={"session_handle_token": V("s", f"personal{os.getpid()}")})["session_handle"]
        self.call("SelectSources", "(oa{sv})", self.session, options={
            "types": V("u", 1 | 2), "multiple": V("b", False), "cursor_mode": V("u", 2 if pointer else 1)})
        stream = self.call("Start", "(osa{sv})", self.session, "")["streams"][0]
        answer, handles = self.bus.call_with_unix_fd_list_sync(
            self.NAME, self.PATH, self.CAST, "OpenPipeWireRemote", V("(oa{sv})", (self.session, {})), None,
            self.Gio.DBusCallFlags.NONE, -1, None, None)
        return stream[0], handles.get(answer.unpack()[0])


def record(sound, fps, pointer, quality):
    import gi
    gi.require_version("Gst", "1.0")
    gi.require_version("GLibUnix", "2.0")
    from gi.repository import Gio, GLib, GLibUnix, Gst

    if active():
        raise ToolError("A recording is running already")
    STATE.mkdir(parents=True, exist_ok=True)
    NOW.write_text(json.dumps({"pid": os.getpid(), "started": 0, "file": ""}))
    loop = GLib.MainLoop()
    try:
        portal = Portal(Gio, GLib)  # Sharing ends as soon as this is let go.
        node, handle = portal.open(pointer == "Yes")
        Gst.init(None)
        folder().mkdir(parents=True, exist_ok=True)
        final = folder() / time.strftime("Recording %Y-%m-%d %H.%M.%S.mp4")
        # This kind of file stays readable even if the computer stops halfway.
        raw = final.with_suffix(".ts")
        line = (
            f"mpegtsmux name=mux ! filesink name=file "
            f"pipewiresrc fd={handle} path={node} do-timestamp=true keepalive-time=500 resend-last=true ! queue ! videorate ! videoconvert "
            f"! videoscale name=scale ! capsfilter name=size caps=video/x-raw,format=I420,framerate={int(fps)}/1 ! queue max-size-time=3000000000 "
            f"! x264enc speed-preset=veryfast pass=quant quantizer={QUALITY[quality]} key-int-max={int(fps) * 4} bframes=0 ! h264parse ! queue ! mux. ")
        if SOUNDS[sound]:
            # The silence keeps time while nothing plays.
            line += ("audiomixer name=mix ! audio/x-raw,rate=48000,channels=2 ! audioconvert ! avenc_aac bitrate=160000 ! queue ! mux. "
                     "audiotestsrc is-live=true wave=silence ! audio/x-raw,rate=48000,channels=2 ! queue ! mix. ")
            for part in SOUNDS[sound]:
                line += f"pipewiresrc name={part} do-timestamp=true ! audioconvert ! audioresample ! audio/x-raw,rate=48000,channels=2 ! queue ! mix. "
        pipeline = Gst.parse_launch(line)
        pipeline.get_by_name("file").set_property("location", str(raw))
        for part in SOUNDS[sound]:
            props = Gst.Structure.new_empty("props")
            props.set_value("media.type", "Audio")
            props.set_value("media.category", "Capture")
            props.set_value("application.name", "Screen recorder")
            if part == "system":
                props.set_value("stream.capture.sink", "true")
            pipeline.get_by_name(part).set_property("stream-properties", props)

        def fit(_pad, info):
            """Video needs even sizes, and a window that is resized must keep the first one."""
            event = info.get_event()
            if event.type == Gst.EventType.CAPS:
                shape = event.parse_caps().get_structure(0)
                width, height = shape.get_int("width")[1] & ~1, shape.get_int("height")[1] & ~1
                pipeline.get_by_name("size").set_property("caps", Gst.Caps.from_string(
                    f"video/x-raw,format=I420,framerate={int(fps)}/1,width={width},height={height}"))
                return Gst.PadProbeReturn.REMOVE
            return Gst.PadProbeReturn.OK

        pipeline.get_by_name("scale").get_static_pad("sink").add_probe(Gst.PadProbeType.EVENT_DOWNSTREAM, fit)
        problem = []

        def message(_bus, item):
            if item.type == Gst.MessageType.ERROR:
                problem.append(item.parse_error()[0].message)
                loop.quit()
            elif item.type == Gst.MessageType.EOS:
                loop.quit()

        bus = pipeline.get_bus()
        bus.add_signal_watch()
        bus.connect("message", message)

        def finish():
            pipeline.send_event(Gst.Event.new_eos())
            GLib.timeout_add_seconds(8, loop.quit)  # In case the end never arrives.
            return True

        for number in (signal.SIGINT, signal.SIGTERM):
            GLibUnix.signal_add(GLib.PRIORITY_HIGH, number, finish)
        pipeline.set_state(Gst.State.PLAYING)
        NOW.write_text(json.dumps({"pid": os.getpid(), "started": time.time(), "file": str(final)}))
        loop.run()
        pipeline.set_state(Gst.State.NULL)
        if raw.exists() and raw.stat().st_size:
            done = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-n", "-i", str(raw), "-c", "copy", "-movflags", "+faststart", str(final)],
                                  capture_output=True, text=True)
            if done.returncode == 0:
                raw.unlink()
                say(f"Saved {final.name}")
            else:
                say(f"Saved as {raw.name}: it could not be turned into an mp4", True)
        else:
            raw.unlink(missing_ok=True)
            problem.append("Nothing was recorded")
        if problem:
            raise ToolError(problem[0])
    finally:
        NOW.unlink(missing_ok=True)


def main(args):
    command, *rest = args or [""]
    if command == "stop" or command == "toggle" and active():
        stop()
    elif command in ("start", "toggle"):
        s = settings()
        record(*(rest + [s["sound"], s["fps"], s["pointer"], s["quality"]][len(rest):])[:4])
    else:
        raise ToolError(__doc__.strip())


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except ToolError as error:
        if str(error) != "cancelled":
            say(str(error), True)
            sys.exit(str(error))
    except Exception as error:  # Started without a terminal, so nobody would see it.
        say(f"It could not record: {error}", True)
        raise
