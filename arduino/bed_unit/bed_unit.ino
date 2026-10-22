#include <SPI.h>
#include "ThingSpeak.h"
#include <WiFiS3.h>

const int pinLight = A0;

const char ssid[] = "JAS-WIFI-MOB";
const char password[] = "Texas123";

const unsigned long channel_id = 3517996;
const char write_api_key[] = "RGNVRCEUDDUPDG6Z";

WiFiClient client;

void setup()
{
    Serial.begin(9600);
    while (!Serial);
    Serial.print("Connecting to ");
    Serial.println(ssid);

    WiFi.begin(ssid, password);
    while (WiFi.status() != WL_CONNECTED)
    {
        delay(500);
        Serial.print(".");
    }
    Serial.println("\nConnected to WiFi.");
    ThingSpeak.begin(client);
}

void loop()
{
    int lightLevel = analogRead(pinLight);
    Serial.print("Light Level: ");
    Serial.println(lightLevel);

    ThingSpeak.setField(1, lightLevel);
    ThingSpeak.writeFields(channel_id, write_api_key);

    delay(30000); // Wait 30 seconds
}




