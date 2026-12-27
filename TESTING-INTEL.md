# Intel Bluetooth test

Thanks for helping. This checks whether PS5 Booter can turn on a PS5 using an **Intel** Bluetooth adapter. It takes about 10 minutes.

**Nothing gets installed, and nothing is permanent.** You run three commands from a downloaded folder. Booter briefly changes your adapter's Bluetooth address, then puts it back and checks that it did. That change lives only in the chip's temporary memory, so a full shutdown always resets it. Your Bluetooth settings, pairings and devices are left alone.

## You need

- A Linux computer with an Intel Bluetooth adapter, and `sudo`
- A PS5 within a few metres of the computer, plus the DualSense that normally turns it on
- A USB **data** cable for the DualSense (some cables only charge)

## 1. Download the test version

```sh
git clone -b intel-experimental https://github.com/InterestingMods/ps5-booter.git
cd ps5-booter
```

On Arch or Omarchy you need `sudo pacman -S --needed git python bluez bluez-utils`. On Debian or Ubuntu: `sudo apt install git python3 bluez`.

## 2. Write down your adapter's address

```sh
bluetoothctl show | head -1
```

You'll see `Controller XX:XX:XX:XX:XX:XX`. Write it down. You'll check against it at the end.

## 3. Disconnect your Bluetooth devices

Turn off or disconnect headphones, mice, keyboards and so on. Then run:

```sh
bluetoothctl devices Connected
```

It should print **nothing**. Booter refuses to run while anything is connected.

## 4. Safety check (no PS5 needed)

```sh
sudo python3 -I -B server_wake.py --self-test
```

This changes the address to a random one, changes it back, restarts Bluetooth and checks the result.

- **`OK. Manufacturer 2 changed … and back. Bluetooth restarted with …`** means it worked. Continue.
- **Anything else:** stop here and send the message. Then do step 9.

## 5. Find the two Bluetooth addresses

Plug the DualSense into the computer with the USB cable, then run:

```sh
sudo python3 -I tools/dualsense-addresses.py
```

This only reads from the controller. It changes nothing. You'll see:

```
DualSense on /dev/hidraw3
  Controller Bluetooth address: AA:AA:AA:AA:AA:AA  (matches Linux)
  Paired PS5 Bluetooth address: BB:BB:BB:BB:BB:BB
```

Write both down. If the PS5 address is `00:00:00:00:00:00` or the controller line doesn't say `matches Linux`, send the output and stop.

Unplug the controller.

## 6. Turn everything off

- **PS5:** choose **Power → Turn Off PS5**. Not Rest Mode. Wait until the light on the console goes out completely.
- **DualSense:** hold the PS button for about 10 seconds until its lights go out.

## 7. Wake test

Put your two addresses from step 5 into this command, then run it:

```sh
echo '{"console":"PS5_ADDRESS","controller":"CONTROLLER_ADDRESS"}' | sudo python3 -I -B server_wake.py
```

For example: `echo '{"console":"BB:BB:BB:BB:BB:BB","controller":"AA:AA:AA:AA:AA:AA"}' | …`

- **`{"message": "Wake request accepted."}`**: the PS5 should power on within about 20 seconds. Note whether it did.
- **Any other message:** note it down.

## 8. Put Bluetooth back to normal

```sh
sudo btmgmt power off && sudo btmgmt power on
bluetoothctl show | head -1
```

The address must match the one from step 2. Then reconnect your devices.

## 9. If anything looks wrong

1. Run `sudo systemctl restart bluetooth`.
2. If the address from step 2 still isn't back, **shut the computer down fully** (not restart) and turn it on again. That always resets the adapter to its factory address.

## 10. What to send back

You can hide the middle of each Bluetooth address (for example `AA:XX:XX:XX:XX:AA`).

- Output of step 4
- Whether step 5 said `matches Linux`
- Output of step 7, and whether the PS5 turned on
- Whether the address in step 8 matched step 2, and whether your devices reconnected normally
- The output of `lspci -nn | grep -i -E "network|bluetooth"` and `uname -r`
