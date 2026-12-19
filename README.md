# Christmas TV Ornament 2.0

Build guide and release draft

Christmas TV Ornament 2.0 is my continuation of Sean Hodgins’ 2017 YouTube Christmas Ornament. Sean put a Raspberry Pi, screen, and speaker into a 3D-printed TV that could play vintage Christmas commercials on the tree. I started adapting Sean’s 2017 build in 2024 with the parts I could find. I got the screen working, but I couldn’t get sound out of the speaker. I finally had time to come back to it and troubleshoot the wiring and software for Christmas 2026. Moving the LCD backlight off the I²S clock pin and configuring the right audio driver got the picture and sound working together. The working 2026 build uses a Pi Zero 2 W, plays local videos, and gives the ornament a phone remote. The Yule Log plays by default, with a separate channel that alternates fireplace segments and vintage commercial compilations.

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

Use [Raspberry Pi Imager](https://www.raspberrypi.com/software/) to write 64-bit Raspberry Pi OS Lite to a microSD card. In OS customization, set a hostname such as `christmas-tv`, create a user named `pi` to match the commands below, and configure Wi-Fi, locale, and SSH. Insert the card, power the Pi, and connect with `ssh pi@christmas-tv.local`. If the hostname does not resolve, use the IP address shown in your router.

```bash
sudo apt update
sudo apt install mplayer python3 fonts-dejavu-core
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

Reboot to load the overlays.

```bash
sudo reboot
```

After reboot, verify that the LCD and amp register on the same boot.

```bash
cat /proc/fb
aplay -l
```

The reference build shows `fb_ili9341` as framebuffer 1 and a playback card named `MAX98357A`.

## 3. Choose and encode your videos

Pick one local video to play on startup. A Yule Log works well, as does an aquarium, a snowfall loop, a home movie, or a short animation. Add any local videos you want in the shuffle playlist. Each MP4 is one playlist entry and plays in full.

Encode for the display’s **active width and height in its installed orientation**. The reference LCD is **320×240 in landscape**. A 480×320 landscape display would use **480×320** after its Linux driver and framebuffer are working. On the Pi, check the LCD framebuffer’s visible mode with `fbset -fb /dev/fb1 -s` if `fbset` is installed. The reference wiring and service assume the LCD is at `/dev/fb1`.

Use FFmpeg on your computer to create a square-pixel H.264 MP4 with stereo AAC. This example fits the source inside the screen and pads any unused area with black. Set the width and height to your display’s dimensions.

```bash
width=320
height=240
ffmpeg -i "my source.mp4" \
  -vf "scale='trunc(iw*sar/2)*2':ih,setsar=1,scale=${width}:${height}:force_original_aspect_ratio=decrease:force_divisible_by=2,pad=${width}:${height}:(ow-iw)/2:(oh-ih)/2,fps=30" \
  -c:v libx264 -pix_fmt yuv420p -preset fast -crf 21 \
  -c:a aac -b:a 96k -ac 2 -movflags +faststart "Snowfall.mp4"
```

If a source has black bars already baked into the picture, crop those first. For example, confirmed centered 4:3 footage inside a 1280×720 frame can use `crop=960:720:160:0` at the start of the filter chain. A widescreen source on a 4:3 screen will have bars above and below unless you deliberately crop the sides. [FFmpeg filter reference](https://ffmpeg.org/ffmpeg-filters.html)

## 4. Copy the app and test playback

Create the project folders on the Pi, then run these commands on your computer from your local copy of this repository. Replace the hostname and video filenames with yours.

```bash
ssh pi@christmas-tv.local 'mkdir -p ~/tv_ornament/commercials'
scp ornament_remote.py ornament-remote.service channel-static.mp4.b64 Snowfall.mp4 \
  pi@christmas-tv.local:/home/pi/tv_ornament/
# Optional, if you have playlist videos ready
scp "Family Holiday.mp4" "Winter Animation.mp4" \
  pi@christmas-tv.local:/home/pi/tv_ornament/commercials/
```

On the Pi, decode the included snow-and-static clip, then run the remote with your startup video and display size. Use the same width and height you encoded for, with a colon between them.

```bash
base64 -d ~/tv_ornament/channel-static.mp4.b64 > ~/tv_ornament/channel-static.mp4
ORNAMENT_LOOP=/home/pi/tv_ornament/Snowfall.mp4 ORNAMENT_SIZE=320:240 \
  python3 /home/pi/tv_ornament/ornament_remote.py
```

Open `http://christmas-tv.local:8080/` from a device on your home network. **Loop Video** repeats the startup file. **Loop + Playlist** alternates about five minutes of that video with one shuffled playlist entry. **Shuffle Playlist** plays the playlist by itself. The folder is named `commercials` in the app and accepts any local MP4. Check the picture, sound, mute, and volume before closing the case. If using a PowerBoost, repeat the test on that power source and after assembly.

## 5. Start at boot

Stop the foreground test with Ctrl+C. On the Pi, install the supplied service and create its settings file. Use your own startup filename and screen dimensions.

```bash
sudo install -m 644 /home/pi/tv_ornament/ornament-remote.service /etc/systemd/system/
sudo tee /etc/ornament-remote.conf >/dev/null <<'EOF'
ORNAMENT_LOOP="/home/pi/tv_ornament/Snowfall.mp4"
ORNAMENT_SIZE=320:240
EOF
sudo systemctl daemon-reload
sudo systemctl enable --now ornament-remote.service
systemctl status ornament-remote.service --no-pager
```

Reboot and confirm that your startup video plays without an SSH session and the phone remote connects. Use a DHCP reservation if you want a stable IP for a bookmark or a home dashboard such as BillFlix. Keep the remote on the home LAN.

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

## Update an existing ornament from Git

On an already working ornament, keep the checkout in `~/christmas-tv-ornament` and keep playback files and saved state in `~/tv_ornament`. For a private repository, add a dedicated read-only SSH deploy key under **Settings → Deploy keys** before cloning. Use only the public key in GitHub. See [GitHub’s deploy-key instructions](https://docs.github.com/en/authentication/connecting-to-github-with-ssh/managing-deploy-keys#deploy-keys).

Run these commands as `pi` on the ornament. Replace the example repository owner with yours.

```bash
git clone git@github.com:BillLehecka/christmas-tv-ornament.git ~/christmas-tv-ornament
cd ~/christmas-tv-ornament
python3 -m py_compile ornament_remote.py
```

For an existing `ornament-remote.service`, back up the live player and unit before the first deployment. Then install the versions from the checkout.

```bash
cp -n ~/tv_ornament/ornament_remote.py ~/tv_ornament/ornament_remote.py.before-git
sudo cp -n /etc/systemd/system/ornament-remote.service /etc/systemd/system/ornament-remote.service.before-git
base64 -d channel-static.mp4.b64 > ~/tv_ornament/channel-static.mp4
install -m 644 ornament_remote.py ~/tv_ornament/ornament_remote.py
sudo install -m 644 ornament-remote.service /etc/systemd/system/ornament-remote.service
sudo systemctl daemon-reload
sudo systemctl restart ornament-remote.service
curl --fail --silent --show-error http://127.0.0.1:8080/api/state
```

For later updates, run `git pull --ff-only` from the checkout, then repeat the syntax check, install, and service restart. If you run the player manually, stop the foreground process, install the Python file, and start it again using the command in step 4.

## Keep Linux console text off the LCD

The reference Pi lists `0 vc4drmfb` and `1 fb_ili9341` in `cat /proc/fb`. With that layout, keep the Linux virtual consoles on framebuffer 0 so the ornament player can use framebuffer 1. Back up `/boot/firmware/cmdline.txt`, edit it as one line, and replace any existing `fbcon=map:...` arguments with one `fbcon=map:0`. Add that argument if none exists. If upgrading an older ornament, remove the legacy `@reboot clear > /dev/tty1` entry if present. Reboot and verify framebuffer numbering again. Check your framebuffer layout before using this setting on another Pi. [Linux framebuffer console documentation](https://docs.kernel.org/fb/fbcon.html)

The player shows silent snow at service startup and loops silent snow while the startup video is unavailable. Manual channel changes still play the short audible static burst when unmuted. The bootloader and kernel start before the player can draw snow.

## Troubleshooting

| Symptom | Check |
|---|---|
| LCD looks white or flickers | Confirm the GPIO12 backlight wire, GPIO23 reset, LCD power and ground. Test on direct wall power with the PowerBoost disconnected. Start at the documented 32 MHz SPI speed. |
| Sound works but no picture | Confirm `/dev/fb1` exists. Use the direct `fbdev2` test. The older SDL playback hit a console terminal error when run as `pi`. |
| Image works but no sound | Run `aplay -l`, check the MAX98357A wiring and mute state, and confirm nothing else is holding the ALSA device. |
| Remote works only by IP | Bookmark the IP address or reserve it in the router. |
| Service starts and stops | Read `journalctl -u ornament-remote.service -b --no-pager` and confirm the script, media file, and framebuffer exist. |

## Use the channel clicker

Open the remote and tap **CH ▲** or **CH ▼** to move through the lineup. Use the channel menu to tune directly. The remote wraps at the ends. Each manual channel change plays a short burst of snow and static on the ornament before the new program starts. A green channel number appears at the upper right of the LCD for four seconds. The sound follows the remote’s mute and volume settings. Automatic transitions between the loop and playlist keep playing normally.

| Channel | Program |
|---|---|
| 02 | Loop Video, selected at boot |
| 03 | Loop + Playlist |
| 04 | Shuffle Playlist |
| 05 | A Charlie Brown Christmas, if present |
| 06 | Rudolph the Red-Nosed Reindeer, if present |
| 07 | Frosty the Snowman, if present |
| 08 and up | Other local specials, in filename order |

Copy any MP4 you want to choose individually into `/home/pi/tv_ornament/specials/`. Create the folder first if the new app has never run. Each special plays once and returns to the startup video. My three example specials use the filenames below for their reserved channels.

- `A-Charlie-Brown-Christmas-320x240.mp4`
- `Rudolph-the-Red-Nosed-Reindeer-1964-320x240.mp4`
- `Frosty-the-Snowman-320x240.mp4`

The snow and static clip is generated for this project. Decode it from `channel-static.mp4.b64` as shown during setup. If the clip is absent, the remote switches directly to the next program.

Choose what happens **when you return to a channel** in the remote.

- **Start from the beginning** starts the selected program over.
- **Resume where I left off** pauses the playhead when you tune away and restores it when you return.
- **Live TV** advances the saved playhead by the elapsed time. For example, leave Rudolph at 2:00, spend five minutes watching Frosty, and Rudolph will be around 7:00 when you tune back. A video starts its clock the first time you watch it. If the player reports the duration, elapsed time wraps within the current clip or timed segment. The shuffle playlist advances normally while you watch it. An untuned playlist channel advances within its current entry.

The player decodes one video at a time. The mode survives a restart, and channel positions last for the current service session. A completed special returns to the startup channel in Restart and Resume modes. Live TV repeats the special while that channel is selected.

## 2.0 release checklist

- Verify the clicker, specials, and static effect together on the assembled Pi.
- Check rapid channel changes, mute and volume during static, and a complete timed power cycle.
- Verify the green channel number appears at the upper right after tuning.
- Tag the release after hardware verification.
