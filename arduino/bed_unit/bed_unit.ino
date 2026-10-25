#include <ArduinoBLE.h>

// named the pin numbers so its easier to read
const int LED = 9;
const int BUTTON = 2;

// Custom IDs for the bedside unit's service and data
BLEService bedService("19B10000-E8F2-537E-4F6C-D104768A1214");
BLEByteCharacteristic alertChar("19B10001-E8F2-537E-4F6C-D104768A1214", BLERead | BLEWrite);
BLEByteCharacteristic buttonChar("19B10002-E8F2-537E-4F6C-D104768A1214", BLERead | BLENotify);

bool alarmOn = false;
bool lastPressed = false;

void onConnect(BLEDevice central) {
  Serial.println("Jetson connected");
}

void onDisconnect(BLEDevice central) {
  Serial.println("Jetson disconnected - advertising again");
  alarmOn = false;
  BLE.advertise();
}
/*/ serial monitor for debugging on 9600 baud with LED on pin 9 
driven by arduino and button on pin /*/
void setup(){
  Serial.begin(9600);
  pinMode(LED, OUTPUT);
  pinMode(BUTTON, INPUT_PULLUP);

// if BLE doesnt start, print and stop the program forever
  if (!BLE.begin()) {
    Serial.println("BLE failed to start");
    while (1);
  }
// Sets up the BLE service and its two chracteristics being the alert and button
  BLE.setLocalName("BedUnit");
  BLE.setAdvertisedService(bedService);
  bedService.addCharacteristic(alertChar);
  bedService.addCharacteristic(buttonChar);
  BLE.addService(bedService);

  alertChar.writeValue(0);
  buttonChar.writeValue(0);

  //handles the Jetsons connect/disconnect and re-advertising if it drops
  BLE.setEventHandler(BLEConnected, onConnect);
  BLE.setEventHandler(BLEDisconnected, onDisconnect);

  //makr the bedside unit discoverable
  BLE.advertise();
  Serial.println("BedUnit advertising...");
}

void loop() {
  BLE.poll();

  // Jetson sends 1 = alarm on, 0 = alarm off and starts at 0
  if (alertChar.written()) {
    alarmOn = alertChar.value() == 1;
    buttonChar.writeValue(0);
    Serial.println(alarmOn ? "ALERT received" : "Alert cleared");
  }

  // pressing the button acknowledges the alarm and shows the carer is seeing to the patient
  bool pressed = digitalRead(BUTTON) == LOW;
  if (pressed && !lastPressed && alarmOn) {
    alarmOn = false;
    alertChar.writeValue(0);
    buttonChar.writeValue(1);
    Serial.println("Acknowledged by staff. Patient is being cared for");
  }
  lastPressed = pressed;

  // Flash the LED while the alarm is on
  digitalWrite(LED, alarmOn && (millis() / 250) % 2);
  delay(20);
}