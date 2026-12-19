#!/usr/bin/env python3
"""Local remote control for the Christmas TV ornament."""
import json
import os
import random
import re
import select
import signal
import subprocess
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

HOME = Path("/home/pi")
LOOP_VIDEO = Path(os.environ.get("ORNAMENT_LOOP", str(HOME / "yulelog-new.mp4")))
DISPLAY_SIZE = os.environ.get("ORNAMENT_SIZE", "320:240")
MEDIA = HOME / "tv_ornament" / "commercials"
SPECIALS = MEDIA.with_name("specials")
STATIC = MEDIA.with_name("channel-static.mp4")
STATE = HOME / "tv_ornament" / "remote-state.json"
CHANNELS = {
    "yule-log": (2, "Loop Video"),
    "mixed": (3, "Loop + Playlist"),
    "commercials": (4, "Shuffle Playlist"),
}
SPECIAL_CHANNELS = {
    "A-Charlie-Brown-Christmas-320x240.mp4": (5, "A Charlie Brown Christmas"),
    "Rudolph-the-Red-Nosed-Reindeer-1964-320x240.mp4": (6, "Rudolph the Red-Nosed Reindeer"),
    "Frosty-the-Snowman-320x240.mp4": (7, "Frosty the Snowman"),
}

PAGE = """<!doctype html>
<html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Christmas TV</title>
<style>
body{margin:0;background:#10241e;color:#fff4db;font:17px system-ui}
main{max-width:430px;margin:auto;padding:36px 22px}
h1{font:42px Georgia;margin:0 0 16px}
#status{min-height:3em;color:#e8d9bc;overflow-wrap:anywhere}
button{display:block;width:100%;padding:14px;margin:9px 0;border:1px solid #86988a;
border-radius:10px;background:#1c3c30;color:inherit;text-align:left;font:inherit}
button[aria-pressed=true]{background:#fff4db;color:#10241e}
#sound{background:#783b31}
footer{margin-top:24px;color:#e8d9bc;font-size:.85rem}
footer a{color:inherit}
#playback-mode{width:100%;margin-top:6px;padding:10px;border-radius:8px;background:#1c3c30;color:inherit;font:inherit}
.clicker{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.clicker button{text-align:center}
#channel{box-sizing:border-box;width:100%;padding:12px;border-radius:10px;
background:#1c3c30;color:inherit;font:inherit;border:1px solid #86988a}
.volume{display:flex;justify-content:space-between;margin-top:24px}
#volume{width:100%;min-height:36px;accent-color:#e8d9bc}
</style>
<main><h1>Christmas TV</h1><p id="status" role="status">Connecting…</p>
<label for="channel">Channel</label>
<select id="channel" disabled></select>
<div class="clicker">
<button id="down" aria-label="Channel down" disabled>CH ▼</button>
<button id="up" aria-label="Channel up" disabled>CH ▲</button>
</div>
<label class="volume" for="volume">Volume <output id="level">50%</output></label>
<input id="volume" type="range" min="0" max="100" value="50" disabled>
<button id="sound" disabled>Mute</button>
<label for="playback-mode">When I return to a channel</label>
<select id="playback-mode" disabled>
<option value="restart">Start from the beginning</option>
<option value="resume">Resume where I left off</option>
<option value="live">Live TV · Keep playing while away</option>
</select>
<footer>2026 update by Bill Lehecka · Based on
<a href="https://www.instructables.com/YouTube-Christmas-Ornament/">Sean Hodgins’ 2017 YouTube Christmas Ornament</a>.</footer></main>
<script>
const status = document.querySelector('#status');
const sound = document.querySelector('#sound');
const playbackMode = document.querySelector('#playback-mode');
const channel = document.querySelector('#channel');
const down = document.querySelector('#down');
const up = document.querySelector('#up');
let lineup = '';
const volume = document.querySelector('#volume');
const level = document.querySelector('#level');
let state, busy = false, adjusting = false, pending = null;
async function update(change) {
  if (busy) {
    if (change) {
      const previous = pending || {};
      pending = {...previous, ...change};
      if ('channel' in change) delete pending.step;
      if ('step' in change) pending.step = Math.max(-100, Math.min(100, (previous.step || 0) + change.step));
    }
    return;
  }
  busy = true;
  try {
    const response = await fetch('/api/state', change ? {
      method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(change)
    } : {cache: 'no-store'});
    if (!response.ok) throw Error('Control unavailable');
    state = await response.json();
    status.textContent = state.tuning ? 'Tuning…' : state.waiting_for_video ? 'Waiting for video' : state.now_playing ? 'Now playing: ' + state.now_playing
      : 'Waiting for playback';
    if (['mixed', 'commercials'].includes(state.channel) && !state.commercials_available)
      status.textContent += ' · Add videos to enable the playlist.';
    sound.textContent = state.muted ? 'Unmute' : 'Mute';
    sound.disabled = false;
    playbackMode.disabled = false;
    if (pending?.playback_mode === undefined) playbackMode.value = state.playback_mode;
    volume.disabled = false;
    if (!adjusting && pending?.volume === undefined) {
      volume.value = state.volume;
      level.textContent = state.volume + '%';
    }
    const nextLineup = JSON.stringify(state.channels);
    if (nextLineup !== lineup) {
      channel.replaceChildren(...state.channels.map(item =>
        new Option('CH ' + String(item.number).padStart(2, '0') + ' · ' + item.title, item.id)));
      lineup = nextLineup;
    }
    channel.value = state.channel;
    channel.disabled = down.disabled = up.disabled = false;
  } catch (_) {
    status.textContent = 'Ornament connection unavailable';
  } finally {
    busy = false;
    if (pending) {
      const next = pending;
      pending = null;
      update(next);
    }
  }
}
channel.onchange = () => update({channel: channel.value});
down.onclick = () => update({step: -1});
up.onclick = () => update({step: 1});
sound.onclick = () => update({muted: !state.muted});
playbackMode.onchange = () => update({playback_mode: playbackMode.value});
volume.oninput = () => {
  adjusting = true;
  level.textContent = volume.value + '%';
};
volume.onchange = () => {
  adjusting = false;
  update({volume: Number(volume.value)});
};
volume.onblur = () => { adjusting = false; };
update();
setInterval(update, 2000);
</script></html>"""


def subtitle_time(seconds):
    hours, remainder = divmod(round(seconds * 100), 360000)
    minutes, remainder = divmod(remainder, 6000)
    whole, fraction = divmod(remainder, 100)
    return f"{hours}:{minutes:02d}:{whole:02d}.{fraction:02d}"


def channel_marker(number, position=0):
    return f"""[Script Info]
ScriptType: v4.00+
PlayResX: 320
PlayResY: 240
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Channel,DejaVu Sans Mono,22,&H004CFF43,&H004CFF43,&H0010210C,&H0010210C,-1,0,0,0,100,100,0,0,1,1.5,0,9,8,9,8,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 0,{subtitle_time(position)},{subtitle_time(position + 4)},Channel,,0,0,0,,CH {number:02d}
"""


class Player:
    def __init__(self):
        self.channel = "yule-log"
        self.muted = False
        self.volume = 50
        self.playback_mode = "restart"
        self.positions = {}
        self.play_options = []
        try:
            saved = json.loads(STATE.read_text())
            self.muted = saved.get("muted") is True
            mode = saved.get("playback_mode", "resume" if saved.get("resume") is True else "restart")
            if mode in ("restart", "resume", "live"):
                self.playback_mode = mode
            volume = saved.get("volume")
            if type(volume) is int and 0 <= volume <= 100:
                self.volume = volume
        except (OSError, ValueError, AttributeError):
            pass
        self.process = None
        self.current = None
        self.ads = []
        self.last_ad = None
        self.ad_due = False
        self.retry_at = 0
        self.tuning = False
        self.show_channel = False
        self.booting = True

    def clips(self):
        return sorted(path for path in MEDIA.glob("*.mp4") if path.is_file())

    def lineup(self):
        lineup = {key: (*details, None) for key, details in CHANNELS.items()}
        next_number = 8
        for path in sorted(SPECIALS.glob("*.mp4")):
            if not path.is_file():
                continue
            if path.name in SPECIAL_CHANNELS:
                number, title = SPECIAL_CHANNELS[path.name]
            else:
                number, title = next_number, path.stem.replace("-", " ").replace("_", " ")
                next_number += 1
            lineup[f"special:{path.name}"] = (number, title, path)
        return dict(sorted(lineup.items(), key=lambda entry: entry[1][0]))

    def next_ad(self, clips):
        self.ads = [clip for clip in self.ads if clip in clips]
        if not self.ads:
            self.ads = clips.copy()
            random.shuffle(self.ads)
            if len(self.ads) > 1 and self.ads[-1] == self.last_ad:
                self.ads[0], self.ads[-1] = self.ads[-1], self.ads[0]
        self.last_ad = self.ads.pop()
        return self.last_ad

    def stop(self):
        if self.process is not None:
            if self.process.poll() is None:
                self.process.terminate()
                try:
                    self.process.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    self.process.kill()
                    self.process.wait()
            self.process.stdin.close()
            if self.process.stdout is not None:
                self.process.stdout.close()
        self.process = None
        self.current = None

    def read_player_output(self):
        if self.process is not None and self.process.stdout is not None:
            try:
                return os.read(self.process.stdout.fileno(), 65536)
            except BlockingIOError:
                pass
        return b""

    def remember_position(self):
        if self.playback_mode == "restart" or self.current is None or self.current == STATIC:
            return
        self.positions.pop(self.channel, None)
        self.read_player_output()
        try:
            os.write(self.process.stdin.fileno(), b"get_time_pos\nget_time_length\n")
        except (BrokenPipeError, BlockingIOError):
            return
        deadline = time.monotonic() + 0.2
        output = b""
        position = None
        duration = None
        captured_at = time.monotonic()
        while True:
            ready, _, _ = select.select([self.process.stdout], [], [],
                                        max(0, deadline - time.monotonic()))
            if not ready:
                break
            chunk = self.read_player_output()
            if not chunk:
                break
            output += chunk
            match = re.search(rb"ANS_TIME_POSITION=(\d+(?:\.\d+)?)\r?\n", output)
            length = re.search(rb"ANS_LENGTH=(\d+(?:\.\d+)?)\r?\n", output)
            if match and position is None:
                position = float(match[1])
                captured_at = time.monotonic()
            if length:
                duration = float(length[1])
            if position is not None and (duration or self.playback_mode == "resume"):
                break
            if time.monotonic() >= deadline:
                break
        if position is not None:
            self.positions[self.channel] = (
                self.current, position, self.play_options, self.ad_due, captured_at, duration
            )

    def tick(self):
        self.read_player_output()
        if self.booting:
            self.booting = False
            if STATIC.is_file() and self.start(STATIC, ["-nosound"]):
                self.tuning = True
                return
        if self.process is not None:
            if self.current == STATIC and not self.tuning:
                if self.process.poll() is None:
                    if time.monotonic() < self.retry_at:
                        return
                    if not LOOP_VIDEO.is_file() and (self.channel == "yule-log" or not self.clips()):
                        self.retry_at = time.monotonic() + 3
                        return
                self.stop()
        if self.process is not None:
            result = self.process.poll()
            if result is None:
                return
            self.stop()
            if self.tuning:
                if result:
                    print(f"Channel transition exited with status {result}", flush=True)
                self.tuning = False
            elif self.channel.startswith("special:") and (result or self.playback_mode != "live"):
                self.channel = "yule-log"
            elif result:
                self.retry_at = time.monotonic() + 3
        if time.monotonic() < self.retry_at:
            self.wait_for_video()
            return
        saved = self.positions.pop(self.channel, None)
        if saved:
            path, position, options, ad_due, captured_at, duration = saved
            if self.playback_mode == "live":
                position += max(0, time.monotonic() - captured_at)
                if options[:1] == ["-endpos"]:
                    limit = float(options[1])
                    duration = min(duration, limit) if duration else limit
                if duration:
                    position %= duration
            if path.is_file() and self.start(path, options, position):
                self.ad_due = ad_due
                return
        if self.channel.startswith("special:"):
            item = self.lineup().get(self.channel)
            if item and self.start(item[2], []):
                return
            self.channel = "yule-log"
        clips = self.clips() if self.channel != "yule-log" else []
        play_ad = clips and (self.channel == "commercials" or self.ad_due)
        path = self.next_ad(clips) if play_ad else LOOP_VIDEO
        self.ad_due = self.channel == "mixed" and not play_ad
        if not path.is_file():
            self.wait_for_video()
            return
        if play_ad:
            options = []
        elif self.channel == "mixed":
            options = ["-endpos", "300"]
        elif self.channel == "commercials":
            options = ["-endpos", "30"]
        else:
            options = ["-loop", "0"]
        if not self.start(path, options):
            self.wait_for_video()

    def wait_for_video(self):
        self.retry_at = time.monotonic() + 3
        if STATIC.is_file():
            self.start(STATIC, ["-nosound", "-loop", "0"])

    def start(self, path, options, position=0):
        self.play_options = options.copy()
        if position:
            if options == ["-loop", "0"]:
                options = []
            elif options[:1] == ["-endpos"]:
                remaining = float(options[1]) - position
                if remaining <= 0:
                    return False
                options = ["-endpos", str(remaining)]
            options = [*options, "-ss", str(position)]
        marker = self.show_channel and path != STATIC
        try:
            if marker:
                number = self.lineup()[self.channel][0]
                subtitle = STATE.with_name("channel-marker.ass")
                subtitle.write_text(channel_marker(number, position), encoding="utf-8")
                # Start the first loop without an internal repeat so the cue plays once.
                if options == ["-loop", "0"]:
                    options = []
                options = [*options, "-ass", "-sub", str(subtitle)]
            quiet = "-quiet"
            self.process = subprocess.Popen(
                ["/usr/bin/mplayer", "-slave", "-nolirc", quiet,
                 "-vo", "fbdev2:/dev/fb1", "-vf", f"scale={DISPLAY_SIZE}",
                 "-framedrop", "-ao", "alsa:device=plughw=MAX98357A.0",
                 "-softvol", "-volume", str(0 if self.muted else self.volume),
                 *options, str(path)],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE if path != STATIC else None,
            )
            os.set_blocking(self.process.stdin.fileno(), False)
            if self.process.stdout is not None:
                os.set_blocking(self.process.stdout.fileno(), False)
            self.current = path
            if marker:
                self.show_channel = False
            return True
        except OSError as error:
            print(error, flush=True)
            self.stop()
            return False

    def update(self, change):
        lineup = self.lineup()
        target = change.get("channel", self.channel if self.channel in lineup else "yule-log")
        if target not in lineup:
            raise ValueError("Channel unavailable")
        if "step" in change:
            channels = list(lineup)
            index = channels.index(target)
            target = channels[(index + change["step"]) % len(channels)]
        muted = change.get("muted", self.muted)
        volume = change.get("volume", self.volume)
        mode = change.get("playback_mode", self.playback_mode)
        if "resume" in change and "playback_mode" not in change:
            mode = "resume" if change["resume"] else "restart"
        if (muted, volume, mode) != (self.muted, self.volume, self.playback_mode):
            pending = STATE.with_suffix(".tmp")
            pending.write_text(json.dumps({"muted": muted, "volume": volume, "playback_mode": mode}))
            pending.replace(STATE)
            self.muted = muted
            self.volume = volume
            if mode != self.playback_mode:
                self.playback_mode = mode
                self.positions.clear()
            if self.process is not None and (self.current != STATIC or self.tuning):
                try:
                    os.write(self.process.stdin.fileno(),
                             f"volume {0 if muted else volume} 1\n".encode())
                except (BrokenPipeError, BlockingIOError):
                    pass
        if target != self.channel:
            self.remember_position()
            self.channel = target
            self.show_channel = True
            self.ad_due = False
            self.retry_at = 0
            if not self.tuning:
                self.stop()
                if STATIC.is_file():
                    self.tuning = self.start(STATIC, [])
                else:
                    print(f"Channel transition clip is missing: {STATIC}", flush=True)
        self.tick()

    def status(self):
        return {"channel": self.channel, "muted": self.muted, "volume": self.volume,
                "now_playing": self.current.stem if self.current and not self.tuning else None,
                "tuning": self.tuning, "resume": self.playback_mode != "restart",
                "playback_mode": self.playback_mode,
                "waiting_for_video": self.current == STATIC and not self.tuning,
                "channels": [{"id": key, "number": item[0], "title": item[1]}
                             for key, item in self.lineup().items()],
                "commercials_available": bool(self.clips())}


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        self.request.settimeout(2)
        super().setup()

    def reply(self, body, content_type):
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def send_state(self):
        self.reply(json.dumps(self.server.player.status()).encode(), "application/json")

    def do_GET(self):
        if self.path == "/":
            self.reply(PAGE.encode(), "text/html; charset=utf-8")
        elif self.path == "/api/state":
            self.send_state()
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path != "/api/state":
            self.send_error(404)
            return
        if self.headers.get_content_type() != "application/json":
            self.send_error(415)
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 2048:
                raise ValueError
            change = json.loads(self.rfile.read(size))
            if not isinstance(change, dict) or not change or change.keys() - {"channel", "step", "muted", "volume", "resume", "playback_mode"}:
                raise ValueError
            if "channel" in change and not isinstance(change["channel"], str):
                raise ValueError
            if "step" in change and (type(change["step"]) is not int or abs(change["step"]) > 100):
                raise ValueError
            if any(key in change and type(change[key]) is not bool for key in ("muted", "resume")):
                raise ValueError
            if "playback_mode" in change and change["playback_mode"] not in ("restart", "resume", "live"):
                raise ValueError
            if "volume" in change:
                volume = change["volume"]
                if type(volume) is not int or not 0 <= volume <= 100:
                    raise ValueError
        except (ValueError, TypeError):
            self.send_error(400, "Invalid control")
            return
        try:
            self.server.player.update(change)
        except ValueError:
            self.send_error(400, "Channel unavailable")
            return
        except OSError:
            self.send_error(503, "Control unavailable")
            return
        self.send_state()


def main():
    MEDIA.mkdir(parents=True, exist_ok=True)
    SPECIALS.mkdir(exist_ok=True)
    server = HTTPServer((os.environ.get("ORNAMENT_BIND", "0.0.0.0"), 8080), Handler)
    server.timeout = 0.05
    server.player = Player()
    running = True

    def stop(*_):
        nonlocal running
        running = False

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    try:
        while running:
            server.player.tick()
            server.handle_request()
    finally:
        server.player.stop()
        server.server_close()


if __name__ == "__main__":
    main()
