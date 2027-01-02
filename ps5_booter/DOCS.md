# Connect your Pi

You only need two things from the computer running PS5 Booter. If you haven’t installed the server yet, [start here](https://interestingmods.github.io/ps5-booter/#setup).

## 1. Get the address and password

On the Pi, run `hostname -I`. Look for a number like `192.168.1.42`. This is the **Booter server IP address**. Leave out the port.

For the **Booter server password**, use the command that matches your installation.

- **Pi installer** — Run `cat ~/.config/ps5-booter/web.env`. Copy everything after `BOOTER_PASSWORD=`.
- **Docker** — From the ps5-booter folder, run `cat .booter-password`.

Your PlayStation password stays private. The six digits on the TV are only for pairing.

## 2. Open the panel

Enter both values in **Configuration**, save and start Bridge. Choose **Open web UI**. If you see **Turn on PS5**, you’re connected. Otherwise follow the three prompts to set up your console.

For keyboard pairing, open **Edit setup → Keyboard** on a connected server or go to Step 3 during setup. Read the Bluetooth check, then start pairing and select the keyboard on your PS5. Enter any TV code here within 25 seconds. [Keyboard missing or no code?](https://github.com/InterestingMods/ps5-booter/blob/main/SETUP.md#troubleshooting)

Bridge uses the Pi’s pairing service. Update the Pi with the same installer options to get the latest checks. Native Docker and Home Assistant Local support power only.

For the first test, shut down the PS5. Wait for its light to go dark. Leave the controller off and tap **Turn on PS5** once.

## 3. Put it on your dashboard

Already have the **Mosquitto broker** app and **MQTT** integration? Bridge should appear within a minute.

1. Open **Settings → Devices & services → MQTT → Devices**.
2. Choose **PS5 Booter**. Look for **Turn on** and **Console status**.
3. Open the Bridge web UI. Select **Add a PS5 status card to your dashboard** and copy the YAML. On your dashboard, choose **Edit → Add card → Manual**, paste it and save.

The **Turn on** button records its last press. It may say **Unknown** until you press it in Home Assistant. Use **Console status** for the actual reading. The card below hides the wake button when your console is on. Leave dashboard edit mode to see the condition take effect.

<details><summary>Dashboard YAML</summary>

Replace the example entity IDs if yours differ.

```yaml
type: vertical-stack
cards:
  - type: tile
    entity: sensor.ps5_booter_console_status
    name: PlayStation 5
    icon: mdi:controller
  - type: conditional
    conditions:
      - condition: state
        entity: sensor.ps5_booter_console_status
        state:
          - standby
          - off or unreachable
          - reachable
    card:
      type: button
      name: Turn on PS5
      icon: mdi:power
      entity: button.ps5_booter_turn_on
      show_state: false
      tap_action:
        action: perform-action
        perform_action: button.press
        target:
          entity_id: button.ps5_booter_turn_on
```

</details>

If MQTT is new to you, install and start **Mosquitto broker** in the Home Assistant app store. Then go to **Settings → Devices & services** and configure the discovered MQTT integration. Bridge picks up the broker automatically. No extra password goes in the card.

The button runs the macro saved on your server. The status updates about every 15 seconds. An unreachable console may be off or disconnected. Booter cannot shut it down.

## Want to open an app too?

Use **Macro** on the paired Linux server. Start with **Sign in**, then try **Media · App Library**. Check the steps against your own TV before saving. A different tile order will open a different app.

**Tip** — On a compatible jailbroken PS5, [PS5 Home Screen Manager](https://github.com/lazyboy6791/PS5HomeScreenManager#rearrange-tiles-and-folders) by lazyboy6791 can restore a saved home row when it runs. Check the order after a full shutdown before you count the button presses.

## Something stuck?

- **Can’t connect** — Check you used the Pi’s IP and started the server with `--lan`. Keep port 8765 on a trusted home network. The connection uses HTTP.
- **Old install** — Older versions stored the password in `icons/web.env`. [Update your server](https://github.com/InterestingMods/ps5-booter/blob/main/SETUP.md#updates) for the new location, device status and macro editor.
- **No device** — Check Mosquitto and MQTT, then check the message under the power button. Bridge uses the default MQTT discovery prefix.

[Ask on BadFeelings](https://discord.gg/eFXghZD9J) · [Report a bug](https://github.com/InterestingMods/ps5-booter/issues)

## Optional button without MQTT

Start Bridge and finish console setup first. As a Home Assistant administrator, edit your dashboard, add a **Manual** card and paste this YAML.

```yaml
type: button
name: Turn on PS5
icon: mdi:controller
tap_action:
  action: perform-action
  perform_action: hassio.app_stdin
  data:
    app: ca2c9805_ps5_booter
    input:
      command: wake
```

Bridge uses its saved password. The button sends the same wake request as **Turn on PS5** in the panel. It doesn't track power state. Check the Bridge log for the result.

If your app ID differs, use the ID from the Bridge app page URL. Older versions of Home Assistant use `hassio.addon_stdin` and `addon:` in place of `hassio.app_stdin` and `app:`.
