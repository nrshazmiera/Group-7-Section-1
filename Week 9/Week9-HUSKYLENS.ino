#include <SoftwareSerial.h>
#include "HUSKYLENS.h"

HUSKYLENS huskylens;
SoftwareSerial mySerial(4, 5); // RX = D4 (HuskyLens TX), TX = D5 (HuskyLens RX)

void setup() {
  Serial.begin(115200);
  mySerial.begin(9600);

  while (!huskylens.begin(mySerial)) {
    Serial.println("HuskyLens not connected!");
    delay(1000);
  }

  Serial.println("HuskyLens Ready.");
}

void loop() {
  if (!huskylens.request()) {
    Serial.println("Request failed!");
    delay(100);
    return;
  }

  if (!huskylens.available()) {
    delay(100);
    return;
  }

  while (huskylens.available()) {
    HUSKYLENSResult result = huskylens.read();

    Serial.print("Detected Color ID: ");
    Serial.println(result.ID);

    if (result.ID == 1) {
      // Color 1 detected
    } else if (result.ID == 2) {
      // Color 2 detected
    } else if (result.ID == 3) {
      // Color 3 detected
    }
  }

  delay(150);
}