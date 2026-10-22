import asyncio
from bleak import BleakScanner, BleakClient

ALERT_UUID = "19b10001-e8f2-537e-4f6c-d104768a1214"
BUTTON_UUID = "19b10002-e8f2-537e-4f6c-d104768a1214"


def on_button(sender, data):
    if data[0] == 1:
        print("Staff acknowledged the alert")


async def main():
    print("Scanning for BedUnit...")
    device = await BleakScanner.find_device_by_name("BedUnit", timeout=10)
    if device is None:
        print("BedUnit not found - is the Arduino on and the phone disconnected?")
        return

    async with BleakClient(device) as client:
        print("Connected to BedUnit")
        await client.start_notify(BUTTON_UUID, on_button)

        await asyncio.sleep(2)
        await client.write_gatt_char(ALERT_UUID, bytes([1]))
        print("Alert sent - press the button on the bedside unit")

        # Wait 30 seconds to hear back from the button
        await asyncio.sleep(30)
        print("Test finished")


asyncio.run(main())