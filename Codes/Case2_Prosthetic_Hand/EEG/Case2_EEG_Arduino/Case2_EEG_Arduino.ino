/*
  Case2_EEG_Arduino.ino

  Case 2: prosthetic hand, 5 actuators and a thumb servo
  Control signal: EEG (ADS1115 on I2C, channel A1). The application on the PC finds the state and sends it back.
                  Focused = close, Relaxed or Sleepy = open.

  Board:      Arduino Mega 2560. The Uno and the Nano have too few PWM pins for 5 motors:
              on these boards the sketch sends the signals only, for the simulation in the application
  Libraries:  none (Wire and EEPROM come with the Arduino IDE)
  Serial:     115200 baud. The application finds the board and starts by itself
  Wiring:     01_Hardware/Arduino_Boards. The sensors use the 5 V pin, except the EEG stage (its own supply)

  First start
    1. Motor supply off, Serial Monitor open (115200, "Newline"). Type  help
    2. Motor supply on. Move every actuator with  jog 1 4 300  (actuator, volts, milliseconds)
       to the start of its stroke (hand open), then type  cal open
    3. Move every actuator to the end of its stroke, then type  cal close
    4. Press a fingertip with a known force and type  cal force 1 5  (finger, newton)
    5. In the application, page Boards, allow the PC to send the state to the board
  The values are kept in the EEPROM. The motors stay off until the calibration is done.

  Without sensors the board sends a built-in test signal, marked TEST, and the motors stay off. In this way the
  application can be tried with nothing but the board and its USB cable.

  Status: compiled for the boards above and tested in an AVR simulator (simavr) together with the application.
          Not tested on a real board yet. Do the first tests without a person.
*/
#include <Arduino.h>
#include <EEPROM.h>
#include <Wire.h>
#include <avr/wdt.h>
#include <math.h>

#if defined(__AVR_ATmega2560__)
#define BOARD "MEGA2560"
#define MOTORS 1
#elif defined(__AVR_ATmega328P__)
#define BOARD "ATMEGA328P"                            // Arduino Uno or Nano
#define MOTORS 0
#else
#error "Choose Arduino Uno, Nano or Mega 2560. For other boards use Codes/Other_Boards"
#endif

// ===================================================================== DEVICE
const uint8_t NA = 5;                                      // actuators: index, middle, ring, little, thumb
const float STROKE[NA]    = {20.0f, 20.0f, 20.0f, 20.0f, 20.0f};       // [mm]
const float S_OPEN[NA]    = {2.1f, 2.1f, 2.1f, 2.1f, 2.1f};       // open hand [mm]
const float S_CLOSED[NA]  = {9.67f, 11.8f, 9.67f, 8.32f, 10.93f};     // closing target without an object [mm]
const float V_REF[NA]     = {10.26f, 11.76f, 10.26f, 8.333f, 3.711f};        // speed before contact [mm/s]
const float V_TOUCH[NA]   = {1.333f, 1.529f, 1.333f, 1.083f, 0.4824f};      // speed after contact [mm/s]
const float V0            = 15.00f;                    // no-load speed at 12 V [mm/s]
const float N_LIMIT       = 7.0f;                     // force limit of every fingertip [N]
const float KP = 8.0f, KI = 2.0f, KD = 0.05f;             // PID [V/mm], [V/(mm s)], [V s/mm]
const float DEAD          = 0.03f;                    // dead band [mm]
const float V_MAX         = 12.0f;                    // [V]
const float WATCHDOG_S    = 2.5f;                     // no new data for this time -> open
// set by the application (command "set"), in % of the values above: speed 30 to 115, force 20 to 100 (never above N_LIMIT)
float speedK = 1.0f, forceK = 1.0f;
const uint8_t FINGER_OF[5] = {0, 1, 2, 3, 4};          // actuator that moves index, middle, ring, little, thumb

// ===================================================================== PINS
#if MOTORS
const uint8_t PIN_IN1[NA] = {2, 4, 6, 8, 10};        // DRV8871 IN1 of motor 1..5
const uint8_t PIN_IN2[NA] = {3, 5, 7, 9, 11};        // DRV8871 IN2
const uint8_t PIN_MUX_S[4] = {22, 24, 26, 28};       // CD74HC4067 S0..S3
const uint8_t PIN_SERVO = 46;                        // thumb rotation servo (Timer 5)
const float   THUMB_DEG = 50.0f;                     // thumb opposite to the fingers
#endif
const uint8_t PIN_MUX   = A0;                        // CD74HC4067 SIG: 0-4 position, 5-9 fingertip force, 10 battery
const uint8_t PIN_EMG   = A1;                        // MyoWare 2.0 ENV
const uint8_t PIN_ESTOP = A2;                        // E-stop, normally closed to GND: pressed or cut = HIGH (internal pull-up)

const float DT = 0.010f;                             // control period [s]
const float FSR_PULLDOWN = 3300.0f, FSR_PARALLEL = 33000.0f;   // the parallel resistor sits at the sensor: a cut wire reads 0 V

// ===================================================================== DATA
enum Mode { M_OPEN, M_GRASP, M_FORCE_LIMIT, M_LOST, M_WATCHDOG, M_DROWSY, M_ESTOP, M_FAULT, M_NOT_CALIBRATED, M_LOW_BATTERY, M_TEST, M_SIGNAL_ONLY };
enum State { NONE = -1, RELAXED = 0, FOCUSED = 1, SLEEPY = 2 };
enum Test { T_AUTO, T_ON, T_OFF } test = T_AUTO;          // test signal: AUTO = when no sensor is there

struct Command { bool grasp; float level; Mode mode; };

struct Calibration {
  uint16_t magic;
  float open_mV[5], close_mV[5];                     // position sensors
  float siemens_per_N[5];                            // force sensors
  float emg_rest, emg_mvc;                           // [mV]
  bool  has_open, has_close, has_emg;
} cal;
const uint16_t MAGIC = 0xE7A2;

float pos[NA], force[NA], battery = 12.0f, volt[NA];
bool  sensorOk = true, pcEstop = false, pcOverride = false;
int8_t pcState = NONE;
float now_s = 0, pcTime = -100, batteryLow = 0;
Mode  mode = MOTORS ? M_NOT_CALIBRATED : M_SIGNAL_ONLY;

void printMode() {
  switch (mode) {
    case M_OPEN:           Serial.print(F("OPEN")); break;
    case M_GRASP:          Serial.print(F("GRASP")); break;
    case M_FORCE_LIMIT:    Serial.print(F("GRASP-FORCE-LIMIT")); break;
    case M_LOST:           Serial.print(F("SIGNAL-LOST")); break;
    case M_WATCHDOG:       Serial.print(F("WATCHDOG")); break;
    case M_DROWSY:         Serial.print(F("DROWSY-RELEASE")); break;
    case M_ESTOP:          Serial.print(F("E-STOP")); break;
    case M_FAULT:          Serial.print(F("SENSOR-FAULT")); break;
    case M_NOT_CALIBRATED: Serial.print(F("NOT-CALIBRATED")); break;
    case M_LOW_BATTERY:    Serial.print(F("LOW-BATTERY")); break;
    case M_TEST:           Serial.print(F("TEST-SIGNAL")); break;
    case M_SIGNAL_ONLY:    Serial.print(F("SIGNAL-ONLY")); break;
  }
}

// ===================================================================== HARDWARE
// The sensors get the same 5 V as the converter, so a reading is a share of the supply. It is written as mV of 3300,
// the numbers are then the same as on the ESP32 board.
float share(uint8_t pin) { return analogRead(pin) * (3300.0f / 1023.0f); }

bool estopPressed() { return digitalRead(PIN_ESTOP) == HIGH || pcEstop; }

#if MOTORS
float readMux(uint8_t ch) {                           // mean of two readings
  for (uint8_t i = 0; i < 4; i++) digitalWrite(PIN_MUX_S[i], (ch >> i) & 1);
  delayMicroseconds(10);
  return 0.5f * (share(PIN_MUX) + share(PIN_MUX));
}

float fsrForce(float mV, uint8_t finger) {            // fingertip force [N]; NAN = cut wire
  if (mV < 180) return NAN;
  float r = FSR_PULLDOWN * (3300.0f - mV) / mV;
  return max(0.0f, (1.0f / r - 1.0f / FSR_PARALLEL) / cal.siemens_per_N[finger]);
}

void readSensors() {
  sensorOk = true;
  for (uint8_t i = 0; i < NA; i++) {
    float mV = readMux(i);
    if (mV < 180 || mV > 2700) sensorOk = false;      // the resistors keep a healthy sensor inside 260..2450
    pos[i] = (mV - cal.open_mV[i]) / (cal.close_mV[i] - cal.open_mV[i]) * STROKE[i];
    force[i] = 0;
  }
  for (uint8_t f = 0; f < 5; f++) {                   // strongest finger of every actuator
    float N = fsrForce(readMux(5 + f), f);
    if (isnan(N)) sensorOk = false;
    else force[FINGER_OF[f]] = max(force[FINGER_OF[f]], N);
  }
  battery += 0.04f * (readMux(10) * (5.0f / 3300.0f) * 5.7f - battery);      // divider 47 k / 10 k, 5 V reference
}

void drive(uint8_t i, float V) {                      // V > 0 closes the hand
  volt[i] = V;
  int duty = (int)(min(fabs(V) / max(battery, 6.0f), 1.0f) * 255);
  analogWrite(PIN_IN1[i], V > 0 ? duty : 0);
  analogWrite(PIN_IN2[i], V < 0 ? duty : 0);
}

ISR(WDT_vect) {                                       // the program is frozen for 1 s: all motors off
  for (uint8_t i = 0; i < NA; i++) { digitalWrite(PIN_IN1[i], LOW); digitalWrite(PIN_IN2[i], LOW); }
}

void thumb(float deg) {                               // 0.5 to 2.5 ms pulse, 50 Hz, Timer 5
  pinMode(PIN_SERVO, OUTPUT);
  TCCR5A = _BV(COM5A1) | _BV(WGM51);
  TCCR5B = _BV(WGM53) | _BV(WGM52) | _BV(CS51);       // 2 counts per microsecond
  ICR5 = 39999;
  OCR5A = (uint16_t)(2000.0f * (0.5f + constrain(deg, 0.0f, 90.0f) / 180.0f * 2.0f));
}
#else
void drive(uint8_t i, float V) { volt[i] = V; }
#endif

#if MOTORS
// ===================================================================== CONTROLLER (same rules as the application and MATLAB)
struct Controller {
  float ref[NA], I[NA], d[NA], yPrev[NA], anchor[NA], tStuck[NA], tFault, tWire;
  bool  touch[NA], started = false, fault = false, limiting = false;

  void start() {                                      // begin from the real position, so that the hand never jumps
    for (uint8_t i = 0; i < NA; i++) { ref[i] = yPrev[i] = anchor[i] = pos[i]; I[i] = d[i] = tStuck[i] = 0; touch[i] = false; }
    tFault = tWire = 0; started = true; fault = limiting = false;
  }

  void checkSensors() {
    tWire = sensorOk ? 0 : tWire + DT;                // cut wire for 0.1 s
    if (!fault && tWire >= 0.1f) { fault = true; tFault = 0; }
    for (uint8_t i = 0; i < NA; i++) {                    // voltage but no motion and no contact for 0.4 s
      bool stuck = fabsf(volt[i]) > 0.5f * V_MAX && fabsf(pos[i] - anchor[i]) < 0.1f && !(force[i] > 0.1f);
      if (!stuck) anchor[i] = pos[i];
      tStuck[i] = stuck ? tStuck[i] + DT : 0;
      if (!fault && tStuck[i] >= 0.4f) { fault = true; tFault = 0; }
    }
  }

  void update(const Command &c) {
    if (!started || (fault && c.mode == M_ESTOP && sensorOk)) start();      // the E-stop clears a fault
    checkSensors();
    if (fault) {                                      // open slowly without feedback, then stop
      limiting = false; tFault += DT;
      for (uint8_t i = 0; i < NA; i++) drive(i, tFault < 2.4f * STROKE[i] / V0 ? -0.5f * V_MAX : 0);
      return;
    }
    float limit = N_LIMIT * forceK * max(c.level, 0.2f), peak = 0;
    for (uint8_t i = 0; i < NA; i++) peak = max(peak, force[i]);
    limiting = c.grasp && peak / limit > (limiting ? 0.60f : 0.80f);
    for (uint8_t i = 0; i < NA; i++) {
      float goal = c.grasp ? S_CLOSED[i] : S_OPEN[i];
      bool  high = c.grasp && force[i] > 1.05f * limit;
      if (c.grasp && force[i] > 0.95f * limit) goal = min(goal, pos[i]);
      if (high) goal = pos[i] - 0.2f;
      bool t = force[i] > 0.1f;
      if (t && !touch[i]) ref[i] = min(ref[i], pos[i]);                     // contact brake
      touch[i] = t;
      ref[i] += constrain(goal - ref[i], -V_REF[i] * speedK * DT, (t ? V_TOUCH[i] * min(speedK, 1.0f) : V_REF[i] * speedK) * DT);
      if (high) ref[i] = min(ref[i], pos[i]);
      // PID: derivative on the filtered measurement, integral only near the target and without saturation
      float e = ref[i] - pos[i];
      d[i] = (d[i] + (pos[i] - yPrev[i]) / 0.03f) / (1 + DT / 0.03f);
      yPrev[i] = pos[i];
      float raw = KP * e + I[i] - KD * d[i], u = constrain(raw, -V_MAX, V_MAX);
      if (u == raw && fabsf(e) < 1) I[i] = constrain(I[i] + KI * e * DT, -4.0f, 4.0f);
      drive(i, fabsf(e) < DEAD ? 0 : u);
    }
  }
} controller;
#endif

// ===================================================================== EEG: SAMPLES TO THE PC, STATE FROM THE PC
// Test signal: 7 s of "Relaxed" and 7 s of "Focused" from two recordings of 2 December 2026 (35.7 values/s, each repeated twice)
const int  TEST_N = 252;
const int  TEST_MEAN[2] = {13268, 13261}, TEST_STEP[2] = {16, 8};       // ADC counts
const int8_t TEST_EEG[2][TEST_N] PROGMEM = {{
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
  return TEST_MEAN[s] + TEST_STEP[s] * (int8_t)pgm_read_byte(&TEST_EEG[s][k % TEST_N]);
}

const uint8_t ADS = 0x48;                            // ADS1115 with ADDR on GND
bool adsFound = false;

bool testSignal() { return test == T_ON || (test == T_AUTO && !adsFound); }

void adsBegin() {                                     // continuous, channel A1, +-4.096 V (0.125 mV per count), 250 samples/s
  Wire.begin();
  Wire.setWireTimeout(3000, true);                    // a broken I2C cable must not stop the program
  Wire.setClock(400000);
  Wire.beginTransmission(ADS);
  Wire.write(0x01); Wire.write(0x52); Wire.write(0xA3);
  adsFound = Wire.endTransmission() == 0;
  if (!adsFound) { Serial.println(F("# ADS1115 not found: check SDA, SCL and the supply. The test signal is used")); return; }
  Wire.beginTransmission(ADS); Wire.write(0x00); Wire.endTransmission();
}

void signalSample() {                                 // every 4 ms
  int raw = 0;
  if (testSignal()) raw = testEeg();
  else if (Wire.requestFrom(ADS, (uint8_t)2) == 2) { raw = Wire.read() << 8; raw |= Wire.read(); }     // no answer = 0 V = signal lost
  Serial.print(micros()); Serial.print(','); Serial.println(raw);        // the application reads this line
}

// ===================================================================== SUPERVISOR
#if MOTORS
Command supervisor() {                                // the state comes from the PC: "state 1" = Focused
  bool fresh = pcOverride && now_s - pcTime < WATCHDOG_S;
  Command c = {fresh && pcState == FOCUSED, 1.0f, M_OPEN};
  if (estopPressed())                 c.mode = M_ESTOP;
  else if (batteryLow > 3)            c.mode = M_LOW_BATTERY;
  else if (!fresh)                    c.mode = pcOverride ? M_WATCHDOG : M_OPEN;
  else if (pcState == SLEEPY)         c.mode = M_DROWSY;
  else if (c.grasp)                   c.mode = M_GRASP;
  if (c.mode != M_GRASP) { c.grasp = false; c.level = 0; }
  return c;
}
#endif

// ===================================================================== SERIAL COMMANDS
void identity() {                                      // #ID,board,case,signal,version,source of the signal
  Serial.print(F("#ID," BOARD ",2,EEG,2.1,"));
  Serial.println(testSignal() ? F("TEST") : F("SENSOR"));
}

void help() {
#if MOTORS
  Serial.println(F("# cal open | cal close | cal force <finger 1-5> <N> | jog <actuator> <V> <ms>"));
#endif
  Serial.println(F("# state 0|1|2 (from the PC) | auto | estop | run | test on|off|auto | thumb <deg> | id | help"));
  Serial.println(F("# set speed <30-115 %> | set force <20-100 %>"));
}

void save() {
  cal.magic = MAGIC;
  EEPROM.put(0, cal);
  Serial.println(F("# saved"));
  identity();
}

void handle(char *line) {
  char *w = strtok(line, " "), *a1 = strtok(NULL, " "), *a2 = strtok(NULL, " "), *a3 = strtok(NULL, " ");
  if (!w) return;
  auto is = [](const char *a, const char *b) { return a && !strcmp(a, b); };
  if (is(w, "state") && a1) { int s = atoi(a1); if (s >= 0 && s <= 2) { pcState = s; pcTime = now_s; pcOverride = true; } }
  else if (is(w, "auto"))  pcOverride = false;
  else if (is(w, "estop")) pcEstop = true;
  else if (is(w, "run"))   pcEstop = false;
  else if (is(w, "id"))    identity();
  else if (is(w, "set") && is(a1, "speed") && a2) speedK = constrain(atoi(a2), 30, 115) / 100.0f;
  else if (is(w, "set") && is(a1, "force") && a2) forceK = constrain(atoi(a2), 20, 100) / 100.0f;
  else if (is(w, "test") && a1) { test = is(a1, "on") ? T_ON : is(a1, "off") ? T_OFF : T_AUTO; identity(); }
#if MOTORS
  else if (is(w, "thumb") && a1) thumb(atof(a1));
  else if (is(w, "cal") && (is(a1, "open") || is(a1, "close"))) {
    bool open = is(a1, "open");
    for (uint8_t k = 0; k < NA; k++) (open ? cal.open_mV : cal.close_mV)[k] = readMux(k);
    (open ? cal.has_open : cal.has_close) = true;
    controller.started = false;
    for (uint8_t k = 0; k < NA; k++)
      if (cal.has_open && cal.has_close && fabs(cal.close_mV[k] - cal.open_mV[k]) < 300) {
        cal.has_close = false;
        Serial.print(F("# start and end are too close to each other, repeat the calibration of actuator ")); Serial.println(k + 1);
      }
    save();
  } else if (is(w, "cal") && is(a1, "force") && a2 && a3) {
    int f = atoi(a2);
    float N = atof(a3);
    if (f < 1 || f > 5 || N <= 0) return;
    float mV = readMux(4 + f), r = FSR_PULLDOWN * (3300.0f - mV) / max(mV, 1.0f), g = (1.0f / r - 1.0f / FSR_PARALLEL) / N;
    if (g < 1e-6f) { Serial.println(F("# failed: no force on this finger")); return; }
    cal.siemens_per_N[f - 1] = g;
    save();
  } else if (is(w, "jog") && a1 && a2 && a3) {
    int i = atoi(a1);
    if (i < 1 || i > NA) return;
    if (estopPressed()) { Serial.println(F("# E-STOP is active")); return; }
    drive(i - 1, constrain(atof(a2), -6.0, 6.0));          // slow and short, for the calibration only
    delay((unsigned long)constrain(atof(a3), 0.0, 900.0));
    drive(i - 1, 0);
    wdt_reset();
    controller.started = false;
    Serial.print(F("# position sensor ")); Serial.print(i); Serial.print(F(": ")); Serial.println(readMux(i - 1), 0);
  }
#endif
  else help();
}

void readSerial() {
  static char line[40];
  static uint8_t n = 0;
  while (Serial.available()) {
    char ch = Serial.read();
    if (ch == '\n' || ch == '\r') { line[n] = 0; if (n) handle(line); n = 0; }
    else if (n < sizeof(line) - 1) line[n++] = ch;
  }
}

void printStatus() {                                   // 5 times per second: #S,time,mode,state,0,positions,forces,battery
  Serial.print(F("#S,")); Serial.print(now_s, 2); Serial.print(','); printMode();
  Serial.print(','); Serial.print(pcOverride ? pcState : NONE); Serial.print(','); Serial.print(0);
#if MOTORS
  for (uint8_t i = 0; i < NA; i++) { Serial.print(','); Serial.print(pos[i], 1); }
  for (uint8_t i = 0; i < NA; i++) { Serial.print(','); Serial.print(force[i], 1); }
#endif
  Serial.print(','); Serial.println(MOTORS ? battery : 0.0f, 1);
}

// ===================================================================== START AND MAIN LOOP
void setup() {
#if MOTORS
  for (uint8_t i = 0; i < NA; i++) {                    // motors off first
    pinMode(PIN_IN1[i], OUTPUT); digitalWrite(PIN_IN1[i], LOW);
    pinMode(PIN_IN2[i], OUTPUT); digitalWrite(PIN_IN2[i], LOW);
  }
  for (uint8_t i = 0; i < 4; i++) pinMode(PIN_MUX_S[i], OUTPUT);
#endif
  pinMode(PIN_ESTOP, INPUT_PULLUP);
  pinMode(LED_BUILTIN, OUTPUT);
  Serial.begin(115200);
  EEPROM.get(0, cal);
  if (cal.magic != MAGIC) {                             // a new board
    memset(&cal, 0, sizeof(cal));
    for (uint8_t i = 0; i < 5; i++) { cal.close_mV[i] = 2500; cal.siemens_per_N[i] = 5e-5f; }     // typical FSR 402
    cal.emg_rest = 160; cal.emg_mvc = 1900;
  }
  adsBegin();
#if MOTORS
  thumb(THUMB_DEG);
  ADCSRA = (ADCSRA & 0xF8) | 5;                        // converter clock 500 kHz: 26 us per reading
  cli();                                               // watchdog as an interrupt after 1 s (no reset: old Nano bootloaders cannot leave it)
  wdt_reset();
  WDTCSR = _BV(WDCE) | _BV(WDE);
  WDTCSR = _BV(WDIE) | _BV(WDP2) | _BV(WDP1);
  sei();
#endif
  help();
  identity();
}

void control() {                                       // every 10 ms
#if MOTORS
  readSensors();
  batteryLow = battery < 9.0f ? batteryLow + DT : 0;    // 3 V per lithium cell
  bool ready = cal.has_open && cal.has_close;
  if (!ready || testSignal()) {                         // the test signal never moves the motors
    mode = !ready ? M_NOT_CALIBRATED : estopPressed() ? M_ESTOP : M_TEST;
    controller.started = false;
    for (uint8_t i = 0; i < NA; i++) drive(i, 0);
    return;
  }
  Command c = supervisor();
  controller.update(c);
  mode = controller.fault ? M_FAULT : (c.mode == M_GRASP && controller.limiting) ? M_FORCE_LIMIT : c.mode;
#endif
}

void loop() {
  static uint32_t tControl = micros(), tSignal = micros(), tStatus = millis();
  uint32_t t = micros();
  wdt_reset();
  if (t - tControl > 100000UL) { tControl = t; tSignal = t; }      // after a pause (jog, calibration) go on from now
  if (t - tSignal >= 4000UL) { tSignal += 4000UL; signalSample(); }
  if (t - tControl >= 10000UL) { tControl += 10000UL; now_s += DT; control(); }
  if (millis() - tStatus >= 200) {
    tStatus += 200;
    printStatus();
    digitalWrite(LED_BUILTIN, mode == M_GRASP || mode == M_FORCE_LIMIT || (mode > M_FORCE_LIMIT && mode < M_TEST && (millis() / 200) % 2));    // on = grasp, blinking = safety stop
  }
  readSerial();
}
