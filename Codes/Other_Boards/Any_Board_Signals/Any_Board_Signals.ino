/*
  Any_Board_Signals.ino

  One program for every board: ESP32, ESP32-S2, S3, C3, ESP8266, Raspberry Pi Pico and Pico 2, Arduino Uno, Nano, Mega,
  Leonardo, Micro, and every other board with an Arduino core (Uno R4, Nano Every, STM32, Teensy ...).
  It reads the EEG, the EMG or both and sends them to the application, which decides and moves the simulated hand of
  Case 1 or Case 2. It does not drive motors.

  Wiring:     EMG envelope (MyoWare 2.0) on A0, amplified EEG on A1. Without sensors the test signal is used.
              ESP32: EMG on GPIO 35, EEG on GPIO 34. ESP8266: one analog input, one sensor at a time, 0 to 3.3 V on A0 of the module
  Serial:     115200 baud. The application asks for the identity and chooses with  signal eeg | emg | both  and  test on | off

  The application installs this program by itself. The Arduino IDE is only needed for boards that are not in its list.
  Status: compiled for 11 boards, tested in simulators (Documentation_MD/BOARDS_GUIDE.md). Not tested on a real board yet.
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
#if defined(CONFIG_IDF_TARGET_ESP32)
const int PIN_EMG = 35, PIN_EEG = 34;
#elif defined(CONFIG_IDF_TARGET_ESP32S2) || defined(CONFIG_IDF_TARGET_ESP32S3)
const int PIN_EMG = 1, PIN_EEG = 2;
#elif defined(CONFIG_IDF_TARGET_ESP32C3)
const int PIN_EMG = 0, PIN_EEG = 1;
#elif defined(ESP8266)
const int PIN_EMG = A0, PIN_EEG = A0;                // one analog input: connect one sensor at a time
#else
const int PIN_EMG = A0, PIN_EEG = A1;
#endif
const float EMG_REST = 160.0f, EMG_MVC = 1900.0f;    // [mV], change them to your own values (rest and maximum contraction)

#if defined(CONFIG_IDF_TARGET_ESP32)
#define BOARD "ESP32"
#elif defined(CONFIG_IDF_TARGET_ESP32S2)
#define BOARD "ESP32S2"
#elif defined(CONFIG_IDF_TARGET_ESP32S3)
#define BOARD "ESP32S3"
#elif defined(CONFIG_IDF_TARGET_ESP32C3)
#define BOARD "ESP32C3"
#elif defined(ESP8266)
#define BOARD "ESP8266"
#elif defined(PICO_RP2350)
#define BOARD "RP2350"
#elif defined(ARDUINO_ARCH_RP2040)
#define BOARD "RP2040"
#elif defined(__AVR_ATmega32U4__)
#define BOARD "ATMEGA32U4"
#elif defined(__AVR_ATmega2560__)
#define BOARD "MEGA2560"
#elif defined(__AVR_ATmega328P__)
#define BOARD "ATMEGA328P"
#else
#define BOARD "OTHER"
#endif

#if ARDUINO_USB_CDC_ON_BOOT                          // these boards have two USB sockets: talk on both
struct TwoPorts : public Print {
  void   begin(long baud) { Serial.begin(baud); Serial0.begin(baud); }
  int    available() { return Serial.available() + Serial0.available(); }
  int    read() { return Serial.available() ? Serial.read() : Serial0.read(); }
  size_t write(uint8_t c) override { return write(&c, 1); }
  size_t write(const uint8_t *d, size_t n) override { if (Serial.availableForWrite() >= (int)n) Serial.write(d, n); return Serial0.write(d, n); }
} port;
#else
#define port Serial
#endif

bool sendEeg = true, sendEmg = false, testSignal = true;      // "test off" switches to the sensors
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
  port.print("#ID," BOARD ",0,"); port.print(sendEeg && sendEmg ? "BOTH" : sendEmg ? "EMG" : "EEG"); port.print(",2.1,"); port.println(testSignal ? "TEST" : "SENSOR");
}

void handle(const char *s) {
  if (!strcmp(s, "id")) identity();
  else if (!strcmp(s, "signal emg"))  { sendEeg = false; sendEmg = true; identity(); }
  else if (!strcmp(s, "signal eeg"))  { sendEeg = true; sendEmg = false; identity(); }
  else if (!strcmp(s, "signal both")) { sendEeg = sendEmg = true; identity(); }
  else if (!strcmp(s, "test on"))  { testSignal = true; identity(); }
  else if (!strcmp(s, "test off")) { testSignal = false; identity(); }
  else if (!strcmp(s, "help")) port.println("# id | signal eeg|emg|both | test on|off");
}

void setup() { port.begin(115200); delay(200); identity(); }

void loop() {
  static uint32_t tEeg = micros(), tEmg = micros();
  static char line[40];
  static uint8_t n = 0, k = 0;
  uint32_t t = micros();
  if (t - tEeg > 100000UL) tEeg = t;
  if (t - tEmg > 100000UL) tEmg = t;
  if (t - tEeg >= 4000UL) {                            // 250 lines per second: time in us,value in steps of 0.125 mV
    tEeg += 4000UL;
    if (sendEeg) { port.print(t); port.print(','); port.println(testSignal ? testEeg() : (int)(milliVolts(PIN_EEG) / 0.125f)); }
  }
  if (t - tEmg >= 10000UL) {                           // 50 lines per second: #E,envelope in mV,0 to 1.2
    tEmg += 10000UL;
    if (sendEmg) {
      float mV = testSignal ? testEmg() : milliVolts(PIN_EMG);
      emgU = constrain((mV - EMG_REST) / (EMG_MVC - EMG_REST), 0.0f, 1.2f);
      if (++k % 2 == 0) { port.print("#E,"); port.print(mV, 0); port.print(','); port.println(emgU, 3); }
    }
  }
  while (port.available()) {
    char ch = port.read();
    if (ch == '\n' || ch == '\r') { line[n] = 0; if (n) handle(line); n = 0; }
    else if (n < sizeof(line) - 1) line[n++] = ch;
  }
}
