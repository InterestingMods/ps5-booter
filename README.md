# PS5 Booter

Turn on your PS5 from a self-hosted server, even when the console is fully off.

I built this on a Raspberry Pi. It uses Bluetooth to wake the PS5 the way a paired controller does. No USB cable between the Pi and the console, and no Remote Play session.

## What you need

- A Raspberry Pi or Linux server within Bluetooth range of your PS5.
- A compatible Bluetooth Classic adapter on `hci0`. I tested the Pi’s built-in Bluetooth. The current driver targets Broadcom and Cypress chips. Other adapters may not work.
- The Bluetooth addresses of your PS5 and a DualSense already paired with it. Your PS5’s Wi-Fi and Ethernet addresses won’t work.

Use a dedicated adapter. The wake request briefly changes its Bluetooth address, then restores it. Leave the controller off during wake.

## Setup

On Raspberry Pi OS or Debian with systemd, run these commands as your normal user.

```sh
sudo apt install git python3 bluez iputils-ping
git clone https://github.com/InterestingMods/ps5-booter.git
cd ps5-booter
./install-web --lan
cat icons/web.env
```

Open the address printed by the installer. Sign in as **booter** with the value after `BOOTER_PASSWORD=`.

Enter your console’s local IP and both Bluetooth addresses. Save, shut down your PS5, wait for the power light to go dark, then click **Turn on PS5**.

The network check can miss an awake console. The boot timer defaults to 20 seconds. A Bluetooth reply alone can’t tell you what’s on the TV.

Keep this on a trusted LAN. The web UI uses HTTP. For local access only, run `./install-web` without `--lan` and open `http://127.0.0.1:8765`.

## Home Assistant

[![Add to Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FInterestingMods%2Fps5-booter)

If you have the Home Assistant app store, add this repository, install **PS5 Booter**, and enter your Bluetooth server’s IP and Booter password under **Configuration**. Start the app and open its web UI.

The app connects to the server you set up above. You can use the same Linux machine if it runs both services. The Home Assistant app itself doesn’t control the Bluetooth radio.

## What works today

Cold boot worked on my Pi. The web installer and Home Assistant app are new. The Apps tab saves artwork and preferences. It doesn’t launch apps or sign you in.
