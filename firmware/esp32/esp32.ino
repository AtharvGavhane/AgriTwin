#include <Arduino.h>
#include "DHT.h"

// Sensor pin configuration
#define DHTPIN 13
#define DHTTYPE DHT11
#define SOIL_PIN 32

// New provisional soil calibration
#define DRY_VALUE 2255
#define WET_VALUE 1649

DHT dht(DHTPIN, DHTTYPE);

void setup() {

    Serial.begin(115200);

    dht.begin();

    analogReadResolution(12);

    delay(2000);
}

void loop() {

    // Read DHT11 sensor
    float temperature = dht.readTemperature();
    float humidity = dht.readHumidity();

    // Validate DHT11 readings
    if (isnan(temperature) || isnan(humidity)) {

        Serial.println(
            "{\"error\":\"DHT11 sensor reading failed\"}"
        );

        delay(10000);
        return;
    }

    // Average 20 soil sensor readings
    long total = 0;

    for (int i = 0; i < 20; i++) {

        total += analogRead(SOIL_PIN);

        delay(20);
    }

    int raw = total / 20;

    // Calculate relative soil moisture
    float soilMoisture =
        (DRY_VALUE - raw) * 100.0 /
        (DRY_VALUE - WET_VALUE);

    soilMoisture = constrain(
        soilMoisture, 0.0, 100.0
    );

    // Send JSON data to Python backend
    Serial.print("{\"temperature\":");
    Serial.print(temperature, 2);

    Serial.print(",\"humidity\":");
    Serial.print(humidity, 2);

    Serial.print(",\"soil_moisture_raw\":");
    Serial.print(raw);

    Serial.print(",\"soil_moisture\":");
    Serial.print(soilMoisture, 2);

    Serial.println("}");

    delay(10000);
}