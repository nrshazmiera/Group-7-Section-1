#include "DHT.h"
#include "BluetoothSerial.h"

#define DHTPIN 23      // D23 on ESP32 DevKit maps to GPIO 23
#define DHTTYPE DHT11  // Change to DHT11 if your working sensor is a DHT11
#define FAN_PIN 2      // GPIO 2 (onboard blue LED on most ESP32 boards)

DHT dht(DHTPIN, DHTTYPE);
BluetoothSerial SerialBT;

bool fanState = false;
unsigned long lastReadTime = 0;
const unsigned long readInterval = 2000; // Read every 2 seconds

void handleCommand(String cmd) {
  cmd.trim();
  cmd.toUpperCase();

  if (cmd == "FAN ON") {
    fanState = true;
    digitalWrite(FAN_PIN, HIGH);
    Serial.println("Command received -> FAN ON");
    SerialBT.println("STATUS: FAN ON");
  } else if (cmd == "FAN OFF") {
    fanState = false;
    digitalWrite(FAN_PIN, LOW);
    Serial.println("Command received -> FAN OFF");
    SerialBT.println("STATUS: FAN OFF");
  } else if (cmd.length() > 0) {
    Serial.println("Unknown command: " + cmd);
    SerialBT.println("UNKNOWN CMD: " + cmd + " (Use FAN ON or FAN OFF)");
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(FAN_PIN, OUTPUT);
  digitalWrite(FAN_PIN, LOW);

  dht.begin();

  if (!SerialBT.begin("ESP32_DHT_Control")) {
    Serial.println("ERROR: Failed to start Bluetooth!");
    while (true) {
      delay(1000);
    }
  }
  Serial.println("Bluetooth ready! Pair with ESP32_DHT_Control");
}

void loop() {
  // 1. Check for incoming commands from Serial Bluetooth Terminal
  if (SerialBT.available()) {
    String incoming = SerialBT.readStringUntil('\n');
    handleCommand(incoming);
  }

  // 2. Send temperature and humidity data every 2 seconds
  if (millis() - lastReadTime >= readInterval) {
    lastReadTime = millis();

    float humidity = dht.readHumidity();
    float tempC = dht.readTemperature();

    if (isnan(humidity) || isnan(tempC)) {
      Serial.println("ERROR: Failed to read from DHT sensor!");
      SerialBT.println("ERROR: Failed to read from DHT sensor!");
      return;
    }

    String msg = "Temp: " + String(tempC, 1) + " C | Hum: " + String(humidity, 1) + "% | Fan: " + (fanState ? "ON" : "OFF");
    Serial.println(msg);
    SerialBT.println(msg);
  }
}