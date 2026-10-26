#include <ArduinoBLE.h>      // for talking to the Jetson over Bluetooth
#include <LiquidCrystal.h>   // for the lcd screen

// gave the pins names so it's easier to tell what's plugged in where
const int LED = 9;      
const int BUTTON = 2;   
const int BUZZER = 8;   
const int GREEN = 10;   

// LCD wiring: RS = 12, E = 11, DB4-DB7 = 5, 4, 3, 6
LiquidCrystal lcd(12, 11, 5, 4, 3, 6);

// the bedside unit's Bluetooth service, with its own made-up ID
BLEService bedService("19B10000-E8F2-537E-4F6C-D104768A1214");
// the Jetson writes to this one to turn the alarm on or off
BLEByteCharacteristic alertChar("19B10001-E8F2-537E-4F6C-D104768A1214", BLERead | BLEWrite);
// this one lets the Jetson know when the button's been pressed
BLEByteCharacteristic buttonChar("19B10002-E8F2-537E-4F6C-D104768A1214", BLERead | BLENotify);

bool alarmOn = false;      // is the alarm going off right now
bool lastPressed = false;  // was the button down last time round the loop
bool connected = false;    // is the Jetson connected

// clears the screen and writes two lines on it
// only called when something changes, so the screen doesn't flicker
void showMessage(const char* line1, const char* line2) {
  lcd.clear();
  lcd.setCursor(0, 0);
  lcd.print(line1);
  lcd.setCursor(0, 1);
  lcd.print(line2);
}

void onConnect(BLEDevice central) {
  Serial.println("Jetson connected");
  showMessage("All OK", "Monitoring...");
  connected = true;
}

// runs if the Jetson drops off
void onDisconnect(BLEDevice central) {
  Serial.println("Jetson disconnected - advertising again");
  alarmOn = false;
  showMessage("No connection", "Check Jetson");
  BLE.advertise();
  connected = false;
}

void setup() {
  Serial.begin(9600);  // serial monitor for debugging

  pinMode(LED, OUTPUT);
  pinMode(BUZZER, OUTPUT);
  pinMode(BUTTON, INPUT_PULLUP);
  pinMode(GREEN, OUTPUT);

  // start the screen
  lcd.begin(16, 2);
  showMessage("Starting...", "");

  // if Bluetooth won't start there's no point carrying on, so just stop here
  if (!BLE.begin()) {
    Serial.println("BLE failed to start");
    showMessage("BLE failed", "Restart unit");
    while (1);
  }

  // give the unit a name and add the two characteristics to the service
  BLE.setLocalName("BedUnit");
  BLE.setAdvertisedService(bedService);
  bedService.addCharacteristic(alertChar);
  bedService.addCharacteristic(buttonChar);
  BLE.addService(bedService);

  // both start at 0 (no alarm, button not pressed)
  alertChar.writeValue(0);
  buttonChar.writeValue(0);

  // tell it which functions to run when the Jetson connects or disconnects
  BLE.setEventHandler(BLEConnected, onConnect);
  BLE.setEventHandler(BLEDisconnected, onDisconnect);

  // start advertising so the Jetson can find it
  BLE.advertise();
  Serial.println("BedUnit advertising...");
  showMessage("Waiting for", "Jetson...");
}

void loop() {
  BLE.poll();  // check for any Bluetooth events

  // has the Jetson sent something? 1 = alarm on, 0 = alarm off
  // also resets the button value ready for the new alert
  if (alertChar.written()) {
    alarmOn = alertChar.value() == 1;
    buttonChar.writeValue(0);
    Serial.println(alarmOn ? "ALERT received" : "Alert cleared");
    if (alarmOn) showMessage("ATTENTION!", "Patient at risk");
  }

  // button reads LOW when pressed because of the pull-up
  bool pressed = digitalRead(BUTTON) == LOW;

  // turns the alarm off and tells the Jetson a carer is seeing to the patient
  if (pressed && !lastPressed && alarmOn) {
    alarmOn = false;
    alertChar.writeValue(0);
    buttonChar.writeValue(1);
    Serial.println("Acknowledged by staff. Patient is being cared for");
    showMessage("Acknowledged", "Staff attending");
  }
  lastPressed = pressed;

  // flash the red LED and beep the buzzer together while the alarm is on
  bool on = alarmOn && (millis() / 250) % 2;
  digitalWrite(LED, on);
  if (on) tone(BUZZER, 2500); else noTone(BUZZER);  // 2500Hz beep

  // green light means the Jetsons connected and nothings wrong
  digitalWrite(GREEN, connected && !alarmOn);

  delay(20);  // short pause so the loop isn't running flat out
}