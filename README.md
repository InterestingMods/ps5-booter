# PS5 Booter

**Turn on your PS5 from fully off.** PS5 Booter is a self-hosted web app that uses Bluetooth to wake your console.

I built this on a Raspberry Pi. Once it’s set up, open the web page and hit **Turn on PS5**. No Remote Play session or cable between the Pi and the console.

[Full setup guide](SETUP.md) · [Home Assistant](#home-assistant) · [Troubleshooting](SETUP.md#troubleshooting)

![PS5 Booter setup page](docs/setup.png)

## Quick start with Docker

```sh
git clone https://github.com/InterestingMods/ps5-booter.git
cd ps5-booter
```

| Where it runs | Start it |
| --- | --- |
| Raspberry Pi or Ubuntu with Docker Engine and compatible Bluetooth | `./start` |
| Headless Linux server you want to reach from your phone | `./start --lan` |
| Mac or Windows with Docker Desktop | `docker compose up --build` |

Open the link in the terminal. Local mode uses [localhost:8770](http://localhost:8770). LAN mode prints your server address and uses the username **booter**. Run `cat .booter-password` to see the password. Keep HTTP access on a trusted LAN.

Native Linux Docker mode needs the console and controller Bluetooth addresses. If you need help finding the console address, use the guided installer below. Docker Desktop runs the web panel and connects to a Linux Bluetooth server. It can’t directly use your laptop’s built-in radio.

## Setup

You’ll need a PS5, a DualSense already paired with it, a USB data cable and a Linux host within Bluetooth range. I tested the Pi’s built-in Bluetooth. The wake driver targets compatible Broadcom and Cypress Bluetooth Classic adapters on `hci0`.

**Use a dedicated Bluetooth host for the guided pairing option.** The `--keyboard` flag restarts BlueZ, switches it to Classic mode and disables its input plugin. Skip that flag if you use Bluetooth LE sensors or other Bluetooth peripherals on this host. You can [enter the addresses manually](SETUP.md#power-only) instead.

On Raspberry Pi OS or Debian with systemd, run as your normal user.

```sh
sudo apt install git python3 python3-dbus python3-gi bluez iputils-ping
git clone https://github.com/InterestingMods/ps5-booter.git
cd ps5-booter
./install-web --lan --keyboard
cat ~/.config/ps5-booter/web.env
```

Open the printed address on your phone or computer. Sign in as **booter** with the value after `BOOTER_PASSWORD=`. Use a trusted LAN. The web UI uses HTTP.

1. **Console** — Enter the PS5’s local IP.
2. **Controller** — Plug the DualSense into the server, click **Find USB controller**, then unplug it.
3. **Keyboard** — Start pairing and select the server on your PS5. If the TV shows a six-digit code, type it into the web page. Save your settings.

That’s it. Turn off your PS5, wait until the light goes dark, then try **Turn on PS5**.

## Home Assistant

[![Add to Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FInterestingMods%2Fps5-booter)

Add the repository and choose one app.

- **[PS5 Booter Local](ps5_booter_local/DOCS.md)** runs on the Home Assistant host. It needs a dedicated compatible Bluetooth adapter on `hci0` and both Bluetooth addresses. Start it and choose **Open web UI**.
- **[PS5 Booter Bridge](ps5_booter/DOCS.md)** connects to a separate Linux Bluetooth server. Use this if Home Assistant already uses Bluetooth for other devices. Enter the server’s IP and Booter password under **Configuration** and open the web UI.

## What’s tested

Cold boot and keyboard pairing worked on my Raspberry Pi. The Mac Docker panel connected to the Pi. The Linux containers ran on Ubuntu without a Bluetooth adapter, and Home Assistant Local passed a simulated ingress test. Hardware wake inside Docker and Home Assistant still needs verification. The public web app powers on the console. The Apps tab saves artwork and preferences only.
