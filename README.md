[![PS5 Booter — Cold boot your PS5 and auto-launch an app](docs/header.png)](https://interestingmods.github.io/ps5-booter/)

# PS5 Booter

I wanted to turn on my PS5 from Home Assistant even when I’d shut it all the way down. A Raspberry Pi near the TV and a bit of Bluetooth did the trick.

Run Booter on your own Linux server. Open it on your phone and hit **Turn on PS5**. Have it pick your user and open an app automatically. Away from home? Use Home Assistant remote access or your home VPN.

**[Start the walkthrough →](https://interestingmods.github.io/ps5-booter/#setup)** · [Detailed setup](SETUP.md) · [Troubleshooting](SETUP.md#troubleshooting)

[![Add to Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FInterestingMods%2Fps5-booter)

## What do I need?

- A PS5 and a DualSense that already turns it on.
- A Raspberry Pi or Linux server near the console. The wake driver supports compatible Broadcom and Cypress Bluetooth Classic adapters on `hci0`. Intel adapters are experimental. [Check yours first](SETUP.md#check-your-adapter).
- Optional USB data cable if you prefer wired controller detection.

There’s no PSN login, Remote Play session or cable running from your Pi to the PS5.

## Setup

I use a dedicated Raspberry Pi. On Raspberry Pi OS or Debian with systemd, open a terminal as your regular user.

**Use a spare machine for keyboard mode.** The installer restarts Bluetooth, switches it to Classic mode and disables the BlueZ input plugin. If you use this machine for Bluetooth sensors, locks or keyboards, [read this first](SETUP.md#power-only).

```sh
sudo apt update
sudo apt install -y git python3 python3-dbus python3-gi bluez iputils-ping
git clone https://github.com/InterestingMods/ps5-booter.git
cd ps5-booter
./install-web --lan --keyboard
cat ~/.config/ps5-booter/web.env
```

On Arch Linux, install the packages with `sudo pacman -S --needed git python python-dbus python-gobject bluez bluez-utils iputils` and run `sudo systemctl enable --now bluetooth`. Then clone and install as above.

Open the address printed in the terminal. Sign in as **booter** using just the text after `BOOTER_PASSWORD=`. Keep it on a trusted home network. The panel uses HTTP.

1. **Console** — Enter your PS5’s local IP. Leave the timer at 20 seconds.
2. **Controller** — Unplug your DualSense and hold PS until its lights go out. Hold Create + PS until the light bar flashes. Choose **Scan via Bluetooth** and select the controller. USB and manual entry also work.
3. **Keyboard** — Open Bluetooth Accessories on the PS5. Start pairing in Booter and select the keyboard on the TV. If a code appears, type it into Booter. Save.

Shut down your PS5. Once the light goes dark, leave the controller off and tap **Turn on PS5**.

## Home Assistant

Install **one** app from the repository above.

| Your setup | Pick |
| --- | --- |
| Booter is running on a Pi or Linux server | [Bridge](ps5_booter/DOCS.md) uses the setup you already have. |
| Your Home Assistant machine is near the PS5 and has a spare compatible radio | [Local](ps5_booter_local/DOCS.md) handles power only. You need both Bluetooth addresses. |

With Bridge, the Mosquitto broker app and MQTT integration can give you a **PS5 Booter** device with a **Turn on** button and console status. [Add it to your dashboard](ps5_booter/DOCS.md#3-put-it-on-your-dashboard).

## Macros

Open **Macro**, set your boot delay (20 seconds by default) and start with **Sign in**. The **Media · App Library** preset is the 19-button route I use. You can change each key, wait and repeat count. Check where your app sits first. Booter can’t see the TV.

> **Tip for more reliable macros** — On a compatible jailbroken PS5, [PS5 Home Screen Manager](https://github.com/lazyboy6791/PS5HomeScreenManager#rearrange-tiles-and-folders) by lazyboy6791 can reapply your preferred tile order when it runs. Put the app near the start of the Media row, then test after a full shutdown. The PS5 can still move tiles before the saved order takes effect.

[Try the interactive preview](https://interestingmods.github.io/ps5-booter/#macro) · [Edit the steps](SETUP.md#choose-a-macro)

## Docker

From the cloned folder, use `./start --lan` on native Linux for power only. Have the console and controller Bluetooth addresses handy.

On Mac or Windows, `docker compose up --build` starts the panel at [localhost:8770](http://localhost:8770). Connect it to a Linux Bluetooth server. [Docker instructions](SETUP.md#docker)

## What I’ve tested

Cold boot and the Media sequence worked on my Raspberry Pi with its paired keyboard service. The general Linux keyboard runner, native Docker wake and Home Assistant Local still need hardware testing. Bridge discovery was tested with Mosquitto. Booter can’t turn the console off.

## Get in touch

<a href="https://discord.gg/eFXghZD9J"><img src="docs/discord.png" width="208" alt="Join BadFeelings on Discord"></a>
<a href="https://ko-fi.com/interestingsoup"><img src="docs/kofi.png" width="194" alt="Support on Ko-fi"></a>

[Report a bug](https://github.com/InterestingMods/ps5-booter/issues). Leave passwords, pairing codes and Bluetooth addresses out of screenshots.

Thanks to [cosmicflow2512](https://github.com/cosmicflow2512/ps5-remote-esp32) for the ESP32 project that inspired the Bluetooth keyboard approach.

Independent project. No affiliation with Sony Interactive Entertainment.
