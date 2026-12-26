## Already running PS5 Booter on a Pi?

**Install Bridge.** Open the PS5 Booter panel in Home Assistant and tap **Turn on PS5**. It works even when the console is fully off.

Your Pi or Linux server handles Bluetooth. Home Assistant can be in another room, and its Bluetooth adapter stays free for sensors and locks.

### Keep your existing setup

Enter your server’s IP address and Booter password under **Configuration**. Save, start Bridge and select **Open web UI**. Your console settings and pairing stay on the server.

Starting fresh? [Set up a Bluetooth server](https://github.com/InterestingMods/ps5-booter#setup) or choose [PS5 Booter Local](https://github.com/InterestingMods/ps5-booter/tree/main/ps5_booter_local) if your Home Assistant host has a dedicated adapter near the console. **You only need one app.**

### One tap from your dashboard

Add the button from the **Documentation** tab to turn on the console without opening the panel. Bridge uses your saved settings.
