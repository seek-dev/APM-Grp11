#include <Arduino.h>

constexpr uint8_t COIN_SIGNAL_PIN = 2;
constexpr uint32_t PULSE_DEBOUNCE_US = 15000;
constexpr uint32_t COIN_GROUP_GAP_US = 300000;
constexpr float PESOS_PER_PULSE = 1.0f;

volatile uint16_t pendingCoinPulses = 0;
volatile uint32_t lastCoinPulseMicros = 0;
volatile uint32_t previousPulseMicros = 0;

void onCoinPulse() {
  const uint32_t now = micros();
  if (static_cast<uint32_t>(now - previousPulseMicros) < PULSE_DEBOUNCE_US) {
    return;
  }

  previousPulseMicros = now;
  lastCoinPulseMicros = now;
  if (pendingCoinPulses < UINT16_MAX) {
    ++pendingCoinPulses;
  }
}

void setup() {
  pinMode(COIN_SIGNAL_PIN, INPUT_PULLUP);
  Serial.begin(9600);
  attachInterrupt(digitalPinToInterrupt(COIN_SIGNAL_PIN), onCoinPulse, FALLING);
}

void loop() {
  uint16_t pulseCount = 0;

  noInterrupts();
  if (pendingCoinPulses > 0 &&
      static_cast<uint32_t>(micros() - lastCoinPulseMicros) >= COIN_GROUP_GAP_US) {
    pulseCount = pendingCoinPulses;
    pendingCoinPulses = 0;
  }
  interrupts();

  if (pulseCount > 0) {
    const float amount = pulseCount * PESOS_PER_PULSE;
    Serial.print(F("C:"));
    Serial.println(amount, 2);
  }
}