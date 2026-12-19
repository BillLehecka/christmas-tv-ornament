# Christmas TV Ornament 2.0

Build guide and release draft

Christmas TV Ornament 2.0 is my continuation of Sean Hodgins’ 2017 YouTube Christmas Ornament. Sean put a Raspberry Pi, screen, and speaker into a 3D-printed TV that could play vintage Christmas commercials on the tree. I started my update in 2024 with the parts I could find at the time. For Christmas 2026, I got the speaker working by updating the GPIO assignments and audio driver. The working 2026 build uses a Pi Zero 2 W, plays local videos, and gives the ornament a phone remote. The Yule Log plays by default, with a separate channel that alternates fireplace segments and vintage commercial compilations.

Original project by Sean Hodgins. [Build instructions](https://www.instructables.com/YouTube-Christmas-Ornament/) · [Hardware notes and enclosure link](https://hackaday.io/project/28497-youtube-christmas-ornament) · [Original firmware](https://github.com/idlehandsdev/tv_ornament)

## Parts for a new build

U.S. sourcing checked December 19, 2026. Retail availability can change. The wiring below documents the hardware that worked in my ornament. The listings provide a reproducible starting point. Check the PCB drawing, header clearance, and speaker size against the enclosure before ordering.

| Part | Reference for a new build | Sourcing notes |
|---|---|---|
| Pi | Raspberry Pi Zero 2 W with pre-soldered 40-pin header, SC0721 | [PiShop US](https://www.pishop.us/product/raspberry-pi-zero-2w-with-headers/) lists it at $20.75. US stock was unconfirmed there and Adafruit showed both variants out of stock. [The Pi Hut](https://thepihut.com/products/raspberry-pi-zero-2) is a UK lead. Confirm the selected variant and shipping. A bare Zero 2 W with a separately soldered 2×20 male header uses the same wiring. |
| LCD | Adafruit 2.2-inch SPI ILI9341, 320×240, EYESPI revision, #1480 | [Adafruit](https://www.adafruit.com/product/1480) showed stock at $24.95. Match the breakout’s labeled pins to the wiring table. Verify mounting holes, PCB width, and connector clearance before printing. |
| Amp | Adafruit MAX98357A mono I²S breakout, #3006 | [Adafruit](https://www.adafruit.com/product/3006) showed stock at $5.95. |
| Speaker | Adafruit mini oval 8 Ω, 1 W speaker, #3923 | [Adafruit](https://www.adafruit.com/product/3923) showed stock at $1.95. This candidate is 30 × 20 × 5 mm. Check enclosure fit and keep output within the speaker’s 1 W rating. |
| Wall power | 5 V, 2.5 A micro-USB supply | [Adafruit #1995](https://www.adafruit.com/product/1995) is a matching specification. Use this power path for the bench test and for builds that start when the tree outlet turns on. |
| Optional tree power | Hallmark Keepsake Power Cord (1QSB6346), 2.5 × 0.7 mm DC female-to-USB-A female adapter, and USB-A-to-Micro-B cable | I used this setup to power my 2024 ornament while it hung on the tree. See the adapter and power checks below. [Hallmark Keepsake Power Cord](https://www.hallmark.com/ornaments/keepsake-ornaments/keepsake-power-cord-required-for-storytellers-1QSB6346.html) |
| Optional battery power | Adafruit PowerBoost 1000C, #2465, compatible 3.7 V LiPo and switch | [Adafruit](https://www.adafruit.com/product/2465) listed the board at $19.95. Select the battery after measuring the enclosure and verifying JST polarity. Test your assembled load and the full tree-timer cycle. |
| Storage and wiring | 32 GB microSD, 2.54 mm female jumper leads, and strain relief | Use a card large enough for the OS and local media. A case-mounted printed clip or zip tie can keep the wire bundle from tugging on the headers. |

Use Sean’s printed TV enclosure as a starting point. The original hardware had a Pi Zero W and 2.2-inch TFT. The Pi Zero 2 W preserves the board footprint. For a replacement LCD, match the ILI9341 controller, four-wire SPI, 3.3 V logic compatibility, and the separately accessible backlight pin. Treat different display controllers or boards with fixed backlight wiring as separate configurations that require an overlay and fit check.

The reference system runs 64-bit Raspberry Pi OS with a Bookworm-era 6.6.62 kernel. A clean build on a newer image should pass the framebuffer and audio checks below before the software is listed as a verified release target.

[Pi Zero documentation](https://www.raspberrypi.com/documentation/computers/zero.html) · [LCD pinouts](https://learn.adafruit.com/2-2-tft-display/pinouts) · [Amp wiring](https://learn.adafruit.com/adafruit-max98357-i2s-class-d-mono-amp/raspberry-pi-wiring) · [PowerBoost pinouts](https://learn.adafruit.com/adafruit-powerboost-1000c-load-share-usb-charge-boost/pinouts)

## 1. Wire the display and speaker

Work with the Pi supply, PowerBoost charger, and battery disconnected. With the Pi component-side up, rotate it until the microSD slot is at the top and the GPIO header is on the right. Pin 1 is at the top of the column nearest the board center. Confirm the orientation against the Pi header diagram before connecting either power rail.

| Board | Terminal | Pi signal | Physical pin |
|---|---|---|---:|
| LCD | VIN | 3.3 V | 1 |
| LCD | GND | Ground | 9 |
| LCD | D/C | GPIO24 | 18 |
| LCD | RESET | GPIO23 | 16 |
| LCD | LCD CS | GPIO8 / SPI CE0 | 24 |
| LCD | MOSI | GPIO10 / SPI MOSI | 19 |
| LCD | SCK | GPIO11 / SPI SCLK | 23 |
| LCD | BACKLIGHT | GPIO12 | 32 |
| Amp | VIN | 5 V | 2 |
| Amp | GND | Ground | 6 |
| Amp | BCLK | GPIO18 | 12 |
| Amp | LRC / LRCLK | GPIO19 | 35 |
| Amp | DIN | GPIO21 | 40 |
| PowerBoost, optional | 5V output | 5 V | 4 |
| PowerBoost, optional | G output | Ground | 14 |

Leave LCD MISO and SD CS empty. Leave amp GAIN and SD empty. Connect the speaker across the amp’s two speaker outputs and keep both speaker terminals isolated from Pi ground.

**Physical pin 12 is the amp clock. GPIO12 is physical pin 32 and controls the LCD backlight.** The original working Pi software assigned the LCD backlight to GPIO18 by default. That conflicted with the I²S bit clock. GPIO23 is already used by LCD reset with this overlay.

Start with wall power through the Pi’s PWR IN connector and the PowerBoost physically disconnected. If you later use the PowerBoost’s output pads, measure its output and verify polarity with the Pi disconnected. The reference build feeds the header at pins 4 and 14 and leaves Pi PWR IN unplugged. Connect the charger to the PowerBoost.

### Tree-mounted power with a Hallmark cord

I routed power along the tree with these three parts on my 2024 build.

1. [Hallmark Keepsake Power Cord (1QSB6346)](https://www.hallmark.com/ornaments/keepsake-ornaments/keepsake-power-cord-required-for-storytellers-1QSB6346.html)
2. [2.5 × 0.7 mm female DC to USB-A female adapter cable](https://www.ebay.com/itm/172012868303)
3. [CablesOnline USB-1500-5, 6-inch USB-A male to Micro-B male cable](https://www.ebay.com/itm/390599020593). The listing is a five-pack. The ornament uses one cable.

Plug the Hallmark cord’s branch into the adapter’s female DC socket, then plug the short cable’s USB-A end into the adapter. The Micro-B end goes to the ornament’s power input.

The Pi Zero 2 W’s PWR IN jack is **micro-USB**. Verify where the adapter feeds power on your build before copying the setup. The Hallmark product listing describes support for compatible ornaments, and a specialist retailer lists 5 V DC output. Verify the label on your specific supply and check connector polarity, voltage, and available current under the ornament’s playback load. Include any other ornaments sharing the cord in that test. Disconnect the bench supply before switching power sources, and secure the power cable to the case so the plug does not carry the ornament’s weight.

[Hallmark cord listing](https://www.hallmark.com/ornaments/keepsake-ornaments/keepsake-power-cord-required-for-storytellers-1QSB6346.html) · [Retailer output specification](https://www.hookedonhallmark.com/hallmark-keepsake-power-cord-magic-ornament-ornaments)

## 2. Configure Raspberry Pi OS

Use a Pi login named `pi` for the paths in this guide. On a clean install, enable SSH and set Wi-Fi and the timezone during setup. If adapting an existing ornament, keep a backup of its boot config.

```bash
sudo apt update
sudo apt install mplayer
sudo cp -n /boot/firmware/config.txt /boot/firmware/config.txt.before-ornament
dtoverlay -h watterott-display
dtoverlay -h max98357a
sudo nano /boot/firmware/config.txt
```

Ensure the following settings apply to the Zero 2 W. Add them under an `[all]` section as needed and remove duplicate active display or DAC overlays from an older build. The MAX98357A option matches leaving its SD pin disconnected. The reference install already had the VC4 overlay enabled.

```ini
[all]
dtparam=spi=on
dtoverlay=watterott-display,speed=32000000,rotate=270,backlight=12
dtoverlay=max98357a,no-sdmode
```

For an upgrade, disable the legacy `aplay.service` if present. It continuously plays silence and can hold the audio device open. Also remove the old `ornament_online.py` startup entry from the crontab that launches it and stop the old server before starting the new remote. The old server accepts playback requests through URLs. The replacement runs as `pi` and handles fixed playback commands.

```bash
sudo systemctl disable --now aplay.service  # Existing builds with this service only
sudo reboot
```

After reboot, verify that the LCD and amp register on the same boot.

```bash
cat /proc/fb
aplay -l
```

The reference build shows `fb_ili9341` as framebuffer 1 and a playback card named `MAX98357A`.

## 3. Test the show before closing the case

Copy a local video to `/home/pi/yulelog-new.mp4`. The tested media format is a 320×240 square-pixel MP4 with H.264 video and stereo AAC. Preserve the visible picture’s aspect ratio when converting. For example, a centered 4:3 image inside a 1280×720 frame needs a 960×720 center crop before scaling. Check the actual file dimensions and look for clips that change framing.

From the Pi, run the direct framebuffer test as `pi`.

```bash
mplayer -nolirc -vo fbdev2:/dev/fb1 -vf scale=320:240 \
  -framedrop -endpos 15 \
  -ao 'alsa:device=plughw=MAX98357A.0' -softvol -volume 50 \
  /home/pi/yulelog-new.mp4
```

Confirm video and sound together. If using a PowerBoost, repeat the test after switching power sources and again after closing the case. Keep a little slack at each connector and secure the bundle to the enclosure so it cannot pull on the LCD header.

## 4. Install the remote

Use the companion `ornament_remote.py` with direct framebuffer output and persistent volume. This guide documents the current working app and the 2.0 additions below.

On the Pi, create the media folder.

```bash
mkdir -p /home/pi/tv_ornament/commercials
```

From your computer, copy the script, the Yule Log, and any commercial compilations you want to use. Substitute the ornament’s address for `192.168.1.82` and use the folder where your files are saved.

```bash
scp ornament_remote.py pi@192.168.1.82:/home/pi/tv_ornament/
scp yulelog-new.mp4 pi@192.168.1.82:/home/pi/
scp commercials/*.mp4 pi@192.168.1.82:/home/pi/tv_ornament/commercials/
```

On the Pi, start the app and open `http://192.168.1.82:8080/` from a phone on the same network.

```bash
python3 /home/pi/tv_ornament/ornament_remote.py
```

Check the picture, mute, and volume slider. Select Commercials to test immediately or Yule Log + Commercials to alternate roughly five minutes of fire with one full compilation. Each compilation is one shuffle entry. It is played intact. You can add more MP4 files to the commercials folder without restarting.

## 5. Start at boot

Stop the foreground test with Ctrl+C. Save the following as `/etc/systemd/system/ornament-remote.service`.

```ini
[Unit]
Description=Christmas TV ornament remote and player
After=local-fs.target sound.target

[Service]
User=pi
ExecStartPre=/usr/bin/test -c /dev/fb1
ExecStart=/usr/bin/python3 /home/pi/tv_ornament/ornament_remote.py
Restart=on-failure
RestartSec=3

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now ornament-remote.service
systemctl status ornament-remote.service --no-pager
```

Reboot once and confirm that the Yule Log starts without an SSH session and that the phone remote connects. Use a DHCP reservation if the remote will be bookmarked or linked from a home dashboard such as BillFlix. Keep the remote on the home LAN.

## 6. Shut down before the tree timer

This example uses a tree outlet that turns off at 10:30 p.m. Eastern. Set the local zone and add a root cron job for 10:25 p.m.

```bash
sudo timedatectl set-timezone America/New_York
sudo crontab -e
```

```cron
25 22 * * * /usr/bin/systemctl poweroff
```

Test a complete shutdown and power-on cycle. If a PowerBoost battery keeps the Pi’s supply rail live after the charger loses power, the outlet coming back on may only resume charging. For automatic sundown startup, verify that the power arrangement actually cycles the Pi’s supply.

## Troubleshooting

| Symptom | Check |
|---|---|
| LCD looks white or flickers | Confirm the GPIO12 backlight wire, GPIO23 reset, LCD power and ground. Test on direct wall power with the PowerBoost disconnected. Start at the documented 32 MHz SPI speed. |
| Sound works but no picture | Confirm `/dev/fb1` exists. Use the direct `fbdev2` test. The older SDL playback hit a console terminal error when run as `pi`. |
| Image works but no sound | Run `aplay -l`, check the MAX98357A wiring and mute state, and confirm nothing else is holding the ALSA device. |
| Remote works only by IP | Bookmark the IP address or reserve it in the router. |
| Service starts and stops | Read `journalctl -u ornament-remote.service -b --no-pager` and confirm the script, media file, and framebuffer exist. |

## 2.0 clicker design and release checklist

The current remote already provides a looping fireplace, shuffled commercials, mixed programming, and persistent mute and volume. Direct selection of specials and the vintage channel-change effect are planned additions.

| Channel | Program |
|---|---|
| 02 | Yule Log, selected at boot |
| 03 | Yule Log + Commercials |
| 04 | Vintage Christmas Commercials |
| 05 | A Charlie Brown Christmas |
| 06 | Rudolph the Red-Nosed Reindeer |
| 07 | Frosty the Snowman |

- Add **CH ▲ / CH ▼** with wraparound and direct selection. Keep channel numbers stable as specials are added or removed.
- Load specials from local files. Play a selected special once, then return to the Yule Log.
- On a user-initiated channel change, play roughly one-third of a second of TV snow **on the LCD**, with a synchronized static burst **from the ornament’s speaker**. Honor mute and the current volume. Keep ordinary loops and ad breaks free of the effect.
- Briefly show the new channel number in green. Check that rapid clicks select the final requested channel cleanly.
- Test boot playback, all six channels, mute persistence, channel changes during an ad, and a complete timed power cycle on the assembled ornament.
- Package the guide, verified app, service unit, and original transition assets. Credit Sean and link to his build and firmware. Share the code and setup assets with sample filenames so builders supply their own videos.

The three holiday specials have already been prepared in the ornament’s media format. The current app plays the existing fireplace and commercial modes. The clicker, special selection, and static transition still need implementation and hardware verification before tagging the full 2.0 release.
