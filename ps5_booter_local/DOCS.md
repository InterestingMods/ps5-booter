# PS5 Booter Local

Choose this app if the Home Assistant host is near your PS5 and has a dedicated, compatible Broadcom or Cypress Bluetooth Classic adapter on `hci0`. The app uses the console and paired controller Bluetooth addresses. Have both ready. It does not install a keyboard pairing agent or change BlueZ settings.

**If you rely on Bluetooth sensors, locks or other devices on that adapter, use the separate PS5 Booter Bridge app with a dedicated Linux server instead.** Local briefly changes the radio address during wake and can interrupt other devices. Bluetooth proxies cannot provide the local adapter this app needs.

## First wake

1. Start the app and choose **Open web UI**.
2. Check the Bluetooth status. For a virtual machine the adapter must be available inside the guest.
3. Enter your console's IPv4 address. Plug your paired DualSense into the host to try USB detection, or type the controller's Bluetooth address.
4. Enter the PS5 Bluetooth address and save. Its Wi-Fi and wired addresses are different.
5. With your PS5 powered off and the controller off, choose **Turn on PS5**.

## Permissions and storage

The worker uses host networking and requests NET_ADMIN and NET_RAW for Bluetooth management. The panel serves the Home Assistant Supervisor through ingress. Settings live in the app data directory. The image build downloads a pinned, checksum-verified copy of the shared server code from this repository.

The app was tested with simulated ingress. Live Home Assistant Bluetooth wake is still unverified.

[Troubleshooting](https://github.com/InterestingMods/ps5-booter/blob/main/SETUP.md#troubleshooting) · [Report a problem](https://github.com/InterestingMods/ps5-booter/issues)
