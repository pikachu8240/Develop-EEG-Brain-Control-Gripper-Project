/*
  Any_Board_Signals.ino

  For boards that have no sketch of their own: Arduino Leonardo, Micro, Uno R4, Nano Every, Raspberry Pi Pico, STM32,
  ESP8266, ESP32-S3, ESP32-C3, Teensy and others with an Arduino core.
  It sends the EEG and EMG signals to the application, which then simulates Case 1 or Case 2. It does not drive motors.

  Wiring:     EMG envelope (MyoWare 2.0) on A0, amplified EEG on A1. Without sensors the test signal is used
  Serial:     115200 baud. The application asks for the identity and chooses the signal with  signal eeg  or  signal emg

  Status: compiled for the Leonardo, Uno and ESP32 and tested in two simulators. Not tested on a real board yet.
*/
#include <Arduino.h>
#include <math.h>

#if defined(__AVR__) || defined(ARDUINO_ARCH_RENESAS)
const float VREF_MV = 5000.0f;                       // reference of the converter
#else
const float VREF_MV = 3300.0f;
#endif
#if defined(ESP32)
const float ADC_MAX = 4095.0f;
#else
const float ADC_MAX = 1023.0f;                       // 10 bits: the default of analogRead() on the other cores
#endif
#if defined(ESP32) && !defined(CONFIG_IDF_TARGET_ESP32S3) && !defined(CONFIG_IDF_TARGET_ESP32C3)
const int PIN_EMG = 35, PIN_EEG = 34;
#elif defined(ESP8266)
const int PIN_EMG = A0, PIN_EEG = A0;                // one analog input: connect one sensor at a time
#else
const int PIN_EMG = A0, PIN_EEG = A1;
#endif
const float EMG_REST = 160.0f, EMG_MVC = 1900.0f;    // [mV], change them to your own values (rest and maximum contraction)

bool sendEmg = false, testSignal = true;             // "test off" switches to the sensors
float emgU = 0;

// Test signal: 7 s of "Relaxed" and 7 s of "Focused" from two recordings of 2 December 2026 (35.7 values/s, each repeated twice)
const int  TEST_N = 252;
const int  TEST_MEAN[2] = {13268, 13261}, TEST_STEP[2] = {16, 8};       // ADC counts
const int8_t TEST_EEG[2][TEST_N] = {{
  -4, -4, 1, -4, -4, 1, -4, 1, 0, -4, 1, 1, 1, 1, 1, 1, 1, 1, -4, 1, -4, -4, 1, -4, -4, -4, -4, -4, 1, 1, 1, -4, -4, -4, -4, -4,
  -4, -4, -4, -4, -4, 1, -89, -24, -69, -104, 36, -59, -49, 71, -74, -9, 61, -54, 16, 51, -24, 66, 76, 81, 56, 36, 26, 16, 6, -14, 11, -79, -39, 26, -69, 41,
  56, 41, 26, 16, 11, 6, 6, 6, 1, -34, -94, -4, -119, -4, 71, 56, 36, 26, 16, 11, 6, 6, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1,
  1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, -4,
  -4, -4, 1, 1, 1, -4, -54, -54, -124, 1, -29, -69, 61, -29, -39, 96, 56, 96, 66, 41, 26, 16, 11, 6, 6, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1,
  1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, -4, -4, -4, -4,
  1, 1, 1, 1, 1, -4, -4, -4, -4, 1, 1, -4, -4, -4, -4, -4, -4, -4, -4, 1, 1, 1, -4, 1, -4, -4, -4, -4, -4, -4, -4, 1, 1, 1, -4, 1}, {
  -8, -69, 108, -41, -57, 108, -74, -33, 99, -88, -8, 82, -88, 22, 42, -88, 62, 12, -78, 102, -28, -58, 122, -68, -38, 102, -98, -8, 72, -88, 32, 42, -88, 72, 2, -78,
  102, -38, -58, 122, -78, -28, 92, -88, 2, 72, -88, 32, 42, -88, 72, 2, -78, 102, -38, -58, 112, -78, -28, 92, -88, 2, 62, -88, 42, 32, -88, 72, -8, -68, 112, -48,
  -48, 112, -88, -28, 92, -88, 12, 62, -88, 42, 32, -78, 82, -8, -68, 112, -48, -48, 112, -88, -18, 92, -88, 12, 62, -88, 52, 22, -78, 82, -8, -68, 112, -58, -48, 102,
  -88, -18, 82, -88, 22, 52, -88, 52, 22, -78, 92, -18, -68, 122, -58, -38, 102, -88, -8, 82, -88, 22, 42, -88, 62, 12, -78, 92, -28, -68, 122, -58, -38, 102, -88, -8,
  72, -88, 32, 42, -88, 62, 12, -78, 102, -28, -58, 122, -78, -38, 102, -88, 2, 72, -88, 32, 42, -88, 72, 2, -78, 102, -38, -58, 122, -78, -28, 92, -88, 2, 72, -88,
  42, 32, -88, 72, 2, -78, 112, -48, -58, 112, -78, -28, 92, -88, 2, 62, -88, 42, 32, -88, 82, -8, -68, 112, -48, -48, 112, -78, -28, 92, -88, 12, 62, -88, 42, 32,
  -78, 82, -8, -68, 112, -48, -48, 112, -88, -18, 82, -88, 12, 52, -88, 52, 22, -78, 82, -18, -68, 112, -58, -48, 112, -88, -18, 82, -88, 22, 52, -78, 52, 12, -78, 82}};

int testEeg() {                                             // called 250 times per second
  static uint32_t n = 7L * TEST_N;                         // the first "Relaxed" part is played once
  uint32_t k = n++ / 7 % (4L * TEST_N);
  int s = k >= 2 * TEST_N;
  return TEST_MEAN[s] + TEST_STEP[s] * TEST_EEG[s][k % TEST_N];
}

float testEmg() {                                      // 3 s of rest, 5 s of contraction, first weak and then strong
  static float u = 0;
  float t = (millis() % 16000UL) / 1000.0f, goal = t < 3 ? 0 : t < 8 ? 0.45f : t < 11 ? 0 : 0.85f;
  u += 0.08f * (goal - u);
  return EMG_REST + (u + random(-25, 26) * 1e-3f * (0.2f + u)) * (EMG_MVC - EMG_REST);
}

float milliVolts(int pin) { return analogRead(pin) * VREF_MV / ADC_MAX; }

void identity() {                                      // #ID,board,case (0 = both),signal,version,source of the signal
  Serial.print("#ID,OTHER,0,"); Serial.print(sendEmg ? "EMG" : "EEG"); Serial.print(",2.0,"); Serial.println(testSignal ? "TEST" : "SENSOR");
}

void handle(const char *s) {
  if (!strcmp(s, "id")) identity();
  else if (!strcmp(s, "signal emg")) { sendEmg = true; identity(); }
  else if (!strcmp(s, "signal eeg")) { sendEmg = false; identity(); }
  else if (!strcmp(s, "test on"))  { testSignal = true; identity(); }
  else if (!strcmp(s, "test off")) { testSignal = false; identity(); }
  else if (!strcmp(s, "help")) Serial.println("# id | signal eeg|emg | test on|off");
}

void setup() { Serial.begin(115200); delay(200); identity(); }

void loop() {
  static uint32_t tSignal = micros();
  static char line[40];
  static uint8_t n = 0, k = 0;
  uint32_t t = micros(), period = sendEmg ? 10000UL : 4000UL;
  if (t - tSignal > 100000UL) tSignal = t;
  if (t - tSignal >= period) {
    tSignal += period;
    if (sendEmg) {                                     // 50 lines per second: #E,envelope in mV,0 to 1.2
      float mV = testSignal ? testEmg() : milliVolts(PIN_EMG);
      emgU = constrain((mV - EMG_REST) / (EMG_MVC - EMG_REST), 0.0f, 1.2f);
      if (++k % 2 == 0) { Serial.print("#E,"); Serial.print(mV, 0); Serial.print(','); Serial.println(emgU, 3); }
    } else {                                           // 250 lines per second: time in us,value in steps of 0.125 mV
      Serial.print(t); Serial.print(','); Serial.println(testSignal ? testEeg() : (int)(milliVolts(PIN_EEG) / 0.125f));
    }
  }
  while (Serial.available()) {
    char ch = Serial.read();
    if (ch == '\n' || ch == '\r') { line[n] = 0; if (n) handle(line); n = 0; }
    else if (n < sizeof(line) - 1) line[n++] = ch;
  }
}
