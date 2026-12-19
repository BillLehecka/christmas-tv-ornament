#!/usr/bin/env python3
"""Local remote control for the Christmas TV ornament."""
import json
import os
import random
import signal
import subprocess
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

HOME = Path("/home/pi")
LOOP_VIDEO = Path(os.environ.get("ORNAMENT_LOOP", str(HOME / "yulelog-new.mp4")))
DISPLAY_SIZE = os.environ.get("ORNAMENT_SIZE", "320:240")
MEDIA = HOME / "tv_ornament" / "commercials"
STATE = HOME / "tv_ornament" / "remote-state.json"
CHANNELS = ("yule-log", "mixed", "commercials")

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
.volume{display:flex;justify-content:space-between;margin-top:24px}
#volume{width:100%;min-height:36px;accent-color:#e8d9bc}
</style>
<main><h1>Christmas TV</h1><p id="status" role="status">Connecting…</p>
<button data-channel="yule-log">Loop Video</button>
<button data-channel="mixed">Loop + Playlist</button>
<button data-channel="commercials">Shuffle Playlist</button>
<label class="volume" for="volume">Volume <output id="level">50%</output></label>
<input id="volume" type="range" min="0" max="100" value="50" disabled>
<button id="sound" disabled>Mute</button></main>
<script>
const status = document.querySelector('#status');
const sound = document.querySelector('#sound');
const channels = document.querySelectorAll('[data-channel]');
const volume = document.querySelector('#volume');
const level = document.querySelector('#level');
let state, busy = false, adjusting = false, pending = null;
async function update(change) {
  if (busy) {
    if (change) pending = {...pending, ...change};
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
    status.textContent = state.now_playing ? 'Now playing: ' + state.now_playing
      : 'Waiting for playback';
    if (state.channel !== 'yule-log' && !state.commercials_available)
      status.textContent += ' · Add videos to enable the playlist.';
    sound.textContent = state.muted ? 'Unmute' : 'Mute';
    sound.disabled = false;
    volume.disabled = false;
    if (!adjusting && pending?.volume === undefined) {
      volume.value = state.volume;
      level.textContent = state.volume + '%';
    }
    for (const button of channels)
      button.setAttribute('aria-pressed', button.dataset.channel === state.channel);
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
for (const button of channels)
  button.onclick = () => update({channel: button.dataset.channel});
sound.onclick = () => update({muted: !state.muted});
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


class Player:
    def __init__(self):
        self.channel = "yule-log"
        self.muted = False
        self.volume = 50
        try:
            saved = json.loads(STATE.read_text())
            self.muted = saved.get("muted") is True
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

    def clips(self):
        return sorted(path for path in MEDIA.glob("*.mp4") if path.is_file())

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
        self.process = None
        self.current = None

    def tick(self):
        if self.process is not None:
            result = self.process.poll()
            if result is None:
                return
            self.stop()
            if result:
                self.retry_at = time.monotonic() + 3
        if time.monotonic() < self.retry_at:
            return
        clips = self.clips() if self.channel != "yule-log" else []
        play_ad = clips and (self.channel == "commercials" or self.ad_due)
        path = self.next_ad(clips) if play_ad else LOOP_VIDEO
        self.ad_due = self.channel == "mixed" and not play_ad
        if not path.is_file():
            self.retry_at = time.monotonic() + 3
            return
        if play_ad:
            options = []
        elif self.channel == "mixed":
            options = ["-endpos", "300"]
        elif self.channel == "commercials":
            options = ["-endpos", "30"]
        else:
            options = ["-loop", "0"]
        try:
            self.process = subprocess.Popen(
                ["/usr/bin/mplayer", "-slave", "-nolirc", "-really-quiet",
                 "-vo", "fbdev2:/dev/fb1", "-vf", f"scale={DISPLAY_SIZE}",
                 "-framedrop", "-ao", "alsa:device=plughw=MAX98357A.0",
                 "-softvol", "-volume", str(0 if self.muted else self.volume),
                 *options, str(path)],
                stdin=subprocess.PIPE,
            )
            os.set_blocking(self.process.stdin.fileno(), False)
            self.current = path
        except OSError as error:
            print(error, flush=True)
            self.stop()
            self.retry_at = time.monotonic() + 3

    def update(self, change):
        muted = change.get("muted", self.muted)
        volume = change.get("volume", self.volume)
        if (muted, volume) != (self.muted, self.volume):
            pending = STATE.with_suffix(".tmp")
            pending.write_text(json.dumps({"muted": muted, "volume": volume}))
            pending.replace(STATE)
            self.muted = muted
            self.volume = volume
            if self.process is not None:
                try:
                    os.write(self.process.stdin.fileno(),
                             f"volume {0 if muted else volume} 1\n".encode())
                except BrokenPipeError:
                    pass
        if "channel" in change and change["channel"] != self.channel:
            self.channel = change["channel"]
            self.ad_due = False
            self.retry_at = 0
            self.stop()
        self.tick()

    def status(self):
        return {"channel": self.channel, "muted": self.muted, "volume": self.volume,
                "now_playing": self.current.stem if self.current else None,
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
            if not 0 < size <= 256:
                raise ValueError
            change = json.loads(self.rfile.read(size))
            if not isinstance(change, dict) or not change or change.keys() - {"channel", "muted", "volume"}:
                raise ValueError
            if "channel" in change and change["channel"] not in CHANNELS:
                raise ValueError
            if "muted" in change and type(change["muted"]) is not bool:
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
        except OSError:
            self.send_error(503, "Control unavailable")
            return
        self.send_state()


def main():
    MEDIA.mkdir(parents=True, exist_ok=True)
    server = HTTPServer((os.environ.get("ORNAMENT_BIND", "0.0.0.0"), 8080), Handler)
    server.timeout = 0.25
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
