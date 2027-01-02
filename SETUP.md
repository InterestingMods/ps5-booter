# Set up PS5 Booter

You only need to do this once per console and controller. Keep the PS5 on during setup. You’ll need a way to navigate its settings after unplugging the controller.

## Choose where to run it

The Bluetooth server is the Linux machine near the PS5. The web page can be on your phone, laptop or Home Assistant dashboard.

Follow the [installation steps](README.md#setup) on a dedicated Raspberry Pi or Linux host. The installer uses systemd and expects Debian’s BlueZ layout. Keep the project directory in place after installation. The server uses the first Bluetooth adapter, `hci0`. A spare dongle alone won’t isolate other devices from the system-wide BlueZ settings.

### Docker

From the cloned repository, run `./start` on a Pi or Ubuntu with native Docker Engine. The equivalent Compose command is `docker compose -f compose.linux.yaml up --build`. Settings persist in the settings volume. To stop, use `docker compose -f compose.linux.yaml down`. The web panel and Bluetooth worker run separately. Only the worker uses host networking and the NET_ADMIN and NET_RAW capabilities.

On a headless Linux machine, run `./start --lan` and open the link it prints. Use **booter** and the password from `cat .booter-password`. If the host has several network interfaces, set `BOOTER_LAN` to the desired private IPv4 address before starting. Keep the file private. Rerun the same command when updating. Use `./start --linux` to return to local access.

On Mac or Windows, run `docker compose up --build`. Leave it running and visit [localhost:8770](http://localhost:8770). Connect using your separate Linux server’s LAN IP and Booter password. Run `docker compose down` to stop the desktop panel. The panel holds connection credentials in memory for up to 12 hours. Disconnect or restart it to sign out.

For background startup add `-d` after `up`. Run `docker compose logs web` to see the link. If port 8770 is busy, set `BOOTER_PORT` before starting. USB detection depends on the Bluetooth server’s Linux input devices. Keyboard pairing requires the dedicated host installer below, outside Docker.

### Power only

Already have both Bluetooth addresses? Run `./install-web --lan` without the keyboard option. Enter the addresses in steps 2 and 3. You can skip the USB cable, keyboard pairing and six-digit code. The power driver still needs a compatible adapter and briefly changes its Bluetooth address during wake. Don’t share that adapter with active connections.

### Local access

For access from the server itself, omit `--lan` and open `http://127.0.0.1:8765`. For remote access without exposing the web service, use an SSH tunnel. Replace the user and host below with yours.

```sh
ssh -N -L 8765:127.0.0.1:8765 user@your-pi
```

Open the same localhost address on your computer. The LAN option uses plain HTTP, including the web password and temporary pairing code. Keep port 8765 off the internet.

### Home Assistant

If the Home Assistant host has a dedicated compatible Bluetooth adapter and you know both Bluetooth addresses, add the repository and choose [PS5 Booter Local](ps5_booter_local/DOCS.md). It runs directly on the host. Keep it separate from radios used for sensors or locks. The keyboard pairing wizard is available with the dedicated Linux installer.

For the **PS5 Booter Bridge** app that connects to a separate Bluetooth server, use the following steps.

1. Enable `--lan` on the Bluetooth server and open the [repository link](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FInterestingMods%2Fps5-booter).
2. Confirm **Add**, then install **PS5 Booter Bridge** from the app store.
3. In **Configuration**, enter the Bluetooth server’s IPv4 address without a port. Use the password from `~/.config/ps5-booter/web.env` (or `.booter-password` for Docker LAN mode). This is different from the code on your TV.
4. Save, start the app and select **Open web UI**. Changes are stored on the Bluetooth server. You don’t have to set up the console twice.

## 1. Console

Go to **Settings → Network → Connection Status → View Connection Status** on the PS5. Enter its IPv4 address and select **Test connection**.

Leave the boot delay at 20 seconds for your first test. The network check uses discovery followed by ping. An awake PS5 can ignore both. If you’ve checked the IP, you can continue even if there’s no network reply.

## 2. Controller

Use a DualSense that already turns on this PS5.

**Bluetooth on a Pi or Linux server**

1. Unplug the controller. Hold PS until its lights go out.
2. Hold Create (left of the touchpad) and PS together until the light bar flashes.
3. Choose **Scan via Bluetooth**. Select your controller from the list. Some models appear as **Wireless Controller**. If several appear, turn the others off and scan again.
4. Hold PS until the lights go out, then press PS to reconnect to the console. Continue to Keyboard.

Booter scans for up to 18 seconds without pairing or connecting to the controller. You can stop the scan at any time. Bridge uses your Pi’s adapter. Native Docker and Home Assistant Local support USB and manual entry.

**USB alternative**

Choose **Use a USB cable instead**. Connect the DualSense to the Bluetooth server with a USB data cable and choose **Find USB controller**. In Home Assistant you can also try the host’s USB port. Check the address and unplug the controller.

If you type the address yourself, use six pairs of hexadecimal digits separated by colons. The controller and console have different addresses.

## 3. Keyboard

The server can identify the console when the PS5 pairs with it as a Bluetooth keyboard. Leave the PS5 Bluetooth address empty to learn it. If you have a saved pairing, choose it and skip the code.

Step 3 checks the first Bluetooth adapter (`hci0`), its power, keyboard name, device class and any open pairing window. Fix any blocking message and choose **Check again**. A device class warning still lets you try pairing. Only the PS5 can confirm it sees the keyboard.

1. Open **Settings → Accessories → General → Bluetooth Accessories** on the PS5.
2. Select **Start pairing** in the web UI. Booter checks for an LE-only radio when the Bluetooth tools report its mode. The pairing window lasts about 110 seconds.
3. Select the keyboard name shown in the web UI under **Accessories Found** on the TV. On a new install it’s **PS5 Booter Keyboard**.
4. If prompted, type the six digits from the TV into the web page within 25 seconds. Keep leading zeros. Select **Confirm code**. Don’t send the code to anyone.
5. Check that the PS5 Bluetooth address filled in. Choose **Save settings**.

The keyboard code is temporary. Booter doesn’t save it. The dedicated installer keeps keyboard bonds in a separate Bluetooth profile. If your PS5 remembers an old keyboard after a reinstall, remove just that keyboard on the PS5 before pairing again. Leave your DualSense paired. A keyboard may show as disconnected after setup. That’s expected.

![Example pairing screen with a sample code](docs/pairing.png)

## First power-on

Shut down the PS5 completely. Wait until the light goes dark and leave the DualSense off. Select **Turn on PS5** once. The timer estimates when the screen should be ready. Check the TV before retrying.

## Choose a macro

Leave **Power only** selected for your first boot. After you pair your Linux server as a keyboard, open **Macro**.

- **Sign in** confirms Welcome and picks the highlighted user.
- **Media · App Library** adds the route I use on my PS5. It presses Right five times on Media, opens App Library, goes Down once, then Right five more times and confirms twice.
- **Add step** adds one key. Set the wait before the first press and how many times to press it. Use the arrows to change the order.

Set **Boot delay** to the time your PS5 needs to reach Welcome. Start with 20 seconds. You can choose 1–180 seconds. The first step’s wait is added after that delay. Setup and Macro share this setting.

Select **Save macro**. Changes apply the next time Booter starts the console. Check the highlighted user and app order first. Booter can’t see your screen. Try **Options → Keep in Home** on your app if available, then check the position after a restart.

### Keep the route consistent

On a compatible jailbroken PS5, [PS5 Home Screen Manager](https://github.com/lazyboy6791/PS5HomeScreenManager#rearrange-tiles-and-folders) by lazyboy6791 lets you save the order of tiles on the home screen. It reapplies the order when it runs. A cold boot can show recently used apps first, so check the row at the moment your macro starts.

For example, if the app is two places to the right of the highlighted Media tile, replace the App Library steps with **Right ×2 → Enter**. Try opening a different app, then shut down fully and test again. If the starting tile changes, adjust the route.

On a supported Pi with the built-in UART adapter, Booter waits for the radio to be free after wake. It retries failed recovery steps and checks the adapter address and power before sending keys. If a connection drops during a sequence, Booter stops to avoid repeating presses. The Linux keyboard runner is experimental. Native Docker and Home Assistant Local can wake the PS5 but don’t send keys. Bridge and the desktop panel use the capabilities of the server they connect to.

## Troubleshooting

| What you see | What to try |
| --- | --- |
| No USB controller | Use a data cable, plug directly into the Bluetooth server and scan again. Linux needs the PlayStation HID driver. A container or VM may hide input devices. Manual entry also works. |
| Keyboard setup is off | Use the keyboard installer only on a dedicated host, or provide the console Bluetooth address manually. |
| My phone sees the keyboard but the TV doesn’t | Leave it unpaired on the phone. Check **Registered Accessories** on the PS5. If it isn’t there, open **Bluetooth Accessories**, start pairing in Step 3 and look under **Accessories Found**. |
| Keyboard appears but there’s no code | Select it on the TV. A saved pairing can skip the code. For a new pairing, check the PS5 Bluetooth address or leave it blank to learn it. If Booter reports a request without a code, only retry with a verified console Bluetooth address. |
| CE-109256-3 or confirmation timed out | If you reinstalled Booter, remove only its old keyboard entry from the PS5. Choose **Try pairing again** and enter the new code, including any leading zeros. |
| Bluetooth Low Energy only | Pairing needs Bluetooth Classic on hci0. Check that your adapter supports Classic and that you ran the dedicated installer with `--keyboard`. |
| Code expired | Cancel and restart pairing. Use the new code from the TV. Don’t remove the DualSense pairing. |
| Already paired with another console | Choose **Edit setup**, clear the PS5 Bluetooth address and use **Show pairing steps** for the new console. |
| PS5 turns on but Booter says Bluetooth did not recover | Keep the keyboard paired. Check the [recovery log](#pi-recovery-log) before rebooting the Pi. |
| Wake failed | Check the controller is off, the adapter is free and both addresses are Bluetooth addresses. Check `journalctl -u ps5-booter-web` on the server. |
| Home Assistant can’t connect | Check the server runs with `--lan`, the two hosts can reach each other on port 8765 and the password matches. |

Still stuck? [Report the issue](https://github.com/InterestingMods/ps5-booter/issues) with your Pi model, OS, Bluetooth adapter, the Step 3 message and whether the keyboard and code appeared on the TV. Leave out passwords, codes and addresses.

### Pi recovery log

On a Pi with the dedicated keyboard installer, run this after a failed wake or macro.

```bash
sudo journalctl -b -t recover-keyboard -n 40 --no-pager
```

Include the time of the attempt and the failed step when reporting an issue. If recovery completed, tell us what appeared on the TV. Older installs may have fewer log entries.

## Updates

To update, run `git pull --ff-only` from the project directory and rerun the installer with the same options. For keyboard mode, rerun `./install-web --lan --keyboard` (omit `--lan` for localhost). This restarts Bluetooth and installs the new recovery helper. Saved settings live in `icons/`. Keep that directory private.

To undo the dedicated keyboard configuration installed by this project, close any open pairing window and run the following. Restarting Bluetooth interrupts connected devices. This leaves your Linux pairing records in place.

```sh
sudo systemctl disable --now ps5-booter-pair.socket
if systemctl cat ps5-booter-recover.socket >/dev/null 2>&1; then
  sudo systemctl disable --now ps5-booter-recover.socket
fi
sudo rm -f /etc/systemd/system/bluetooth.service.d/90-ps5-booter.conf
sudo systemctl daemon-reload
sudo systemctl restart bluetooth
```
