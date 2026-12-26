# Connect your server

If your Pi already runs PS5 Booter with LAN access, keep it running. For a new server, follow the [Linux setup guide](https://github.com/InterestingMods/ps5-booter#setup) first.

## 1. Fill in Configuration

| Field | What to enter |
| --- | --- |
| Booter server IP address | Your Pi or Linux server’s local IPv4 address, such as `192.168.1.42`. Leave off the port. |
| Booter server password | The generated password from your server. Keep the TV pairing code for the keyboard step. |

To find the password, run the matching command in the PS5 Booter folder on your server.

- **Linux installer** — Run `cat ~/.config/ps5-booter/web.env` and copy only the value after `BOOTER_PASSWORD=`.
- **Docker** — Run `cat .booter-password` and copy the password.

Older Linux installs keep the password in `icons/web.env`. Running the updated `./install-web --lan` moves it automatically.

## 2. Open the panel

Save, start Bridge and select **Open web UI**. If the console is already configured, you’re ready to use **Turn on PS5**.

For a new console, enter the PS5’s IP in **Console**. Connect your paired DualSense to the server with a USB data cable and select **Find USB controller**. Unplug it after detection.

With the Linux installer’s `--keyboard` option, follow **Keyboard** and enter a six-digit code only if your TV displays one. For Docker or power-only setup, [enter the Bluetooth addresses manually](https://github.com/InterestingMods/ps5-booter/blob/main/SETUP.md#power-only).

## Can’t connect?

Check that the server started with `--lan` and Home Assistant can reach it on port 8765. Bridge uses HTTP. Keep it on a trusted local network.

[Troubleshooting](https://github.com/InterestingMods/ps5-booter/blob/main/SETUP.md#troubleshooting) · [Report a problem](https://github.com/InterestingMods/ps5-booter/issues)
