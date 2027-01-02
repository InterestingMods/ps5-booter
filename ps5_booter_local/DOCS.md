# First boot with Local

Use this version if your Home Assistant machine has its own spare Bluetooth adapter near the PS5. If you already have a Pi running Booter, install **PS5 Booter Bridge** instead.

## Check your hardware

You need a dedicated Broadcom or Cypress Bluetooth Classic adapter on `hci0`, the first Bluetooth adapter Linux sees. A Bluetooth proxy won’t work. If Home Assistant runs inside a virtual machine, pass the adapter through to that machine.

Local briefly changes the adapter’s address. Keep locks, sensors and other devices on a separate radio.

## Connect the PS5

1. Install Local, press **Start**, then **Open web UI**. There’s no server password to enter.
2. On the PS5, open **Settings → Network → Connection Status → View Connection Status**. Enter the IPv4 address in Booter.
3. Connect a DualSense that already wakes your PS5 to the Home Assistant machine with a USB data cable. Choose **Find USB controller**. Once it appears, unplug it. You can also enter its Bluetooth address by hand.
4. Enter the PS5’s Bluetooth address and save. The Wi-Fi and wired addresses are different. If you don’t know it, the [Pi installer](https://interestingmods.github.io/ps5-booter/#setup) can find it through keyboard pairing.
5. Shut the console down and wait for the power light to go dark. Leave your DualSense off and tap **Turn on PS5** once.

## Looking for the keyboard check?

Local skips pairing. Step 3 asks for the PS5 Bluetooth address and you won’t see a code on the TV. To send keys after startup, use [Bridge with a dedicated Linux server](https://github.com/InterestingMods/ps5-booter/blob/main/ps5_booter/DOCS.md). The Bluetooth check runs on that server.

## What Local can do

Local is experimental. It handles power only. The keyboard and MQTT dashboard device are available through a separate Linux server and Bridge. Hardware wake inside Home Assistant still needs live testing.

Local uses host networking and requests NET_ADMIN and NET_RAW to manage the Bluetooth radio. The web UI opens inside Home Assistant. Settings stay in the app’s data folder.

[Get help on BadFeelings](https://discord.gg/eFXghZD9J) · [Report a bug](https://github.com/InterestingMods/ps5-booter/issues)
