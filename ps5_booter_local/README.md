## Home Assistant near your PS5?

**Local turns your Home Assistant host into the Bluetooth server.** Open the panel and tap **Turn on PS5** to start the console from fully off. No separate Pi required.

### Check before installing

- You have a dedicated Broadcom or Cypress Bluetooth Classic adapter on `hci0` within range of your PS5.
- You know the PS5’s Bluetooth address and have a DualSense already paired with it.
- You can reserve this adapter for Booter. Waking the console can interrupt sensors and locks on the same radio.

**Already have PS5 Booter running on a Pi?** Install [PS5 Booter Bridge](https://github.com/InterestingMods/ps5-booter/tree/main/ps5_booter) instead to keep your existing setup.

Local is experimental. Bluetooth wake still needs testing on a live Home Assistant host.
