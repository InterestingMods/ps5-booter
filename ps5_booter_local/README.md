## Use the Bluetooth adapter in your Home Assistant machine

Local sends a wake signal straight to your PS5. It can turn the console on from a full shutdown. You don’t need a separate Pi.

**Before you install**, check these three things.

- Your Home Assistant machine is close enough to the PS5 for Bluetooth.
- It has a compatible Broadcom or Cypress Bluetooth Classic adapter on `hci0`. Booter needs that adapter to itself.
- You have the PS5’s Bluetooth address and a controller already paired with it.

If the adapter also runs your locks or sensors, use **PS5 Booter Bridge** with a separate Pi. Local can interrupt those devices.

Local is experimental and supports power only. Choose Bridge with a paired Linux keyboard server for macros and the dashboard device.

[Setup guide](https://interestingmods.github.io/ps5-booter/#setup) · [Get help on BadFeelings](https://discord.gg/eFXghZD9J)
