/*
  Case2_EMG_ESP32.ino

  Case 2: prosthetic hand, 5 actuators and a thumb servo
  Control signal: EMG (MyoWare 2.0, ENV output on GPIO 35). Contract = close, relax = open.

  Board:      ESP32 DevKit (WROOM-32), Arduino core "esp32" 3.x
  Libraries:  none
  Serial:     115200 baud. The application finds the board and starts by itself
  Wiring:     01_Hardware/ESP32_Universal_Board (the same board serves both cases)

  First start
    1. Motor supply off, Serial Monitor open. Type  help
    2. Motor supply on. Move every actuator with  jog 1 4 300  (actuator, volts, milliseconds)
       to the start of its stroke (hand open), then type  cal open
    3. Move every actuator to the end of its stroke, then type  cal close
    4. Press a fingertip with a known force and type  cal force 1 5  (finger, newton)
    5. Type  cal emg  and follow the text: 5 s at rest, 3 s of maximum contraction
  The values are kept in the flash memory. The motors stay off until the calibration is done.

  Without sensors the board sends a built-in test signal, marked TEST, and the motors stay off. In this way the
  application can be tried with nothing but the board and its USB cable.

  Status: compiled for the ESP32, tested on a PC against the simulated hand (Codes/Test_on_PC) and in an ESP32
          emulator together with the application. Not tested on a real board yet. Do the first tests without a person.
*/
#include <Arduino.h>
#include <Preferences.h>
#include <math.h>
#include <esp_adc/adc_cali_scheme.h>

// ===================================================================== DEVICE
const int   NA = 5;                                        // actuators: index, middle, ring, little, thumb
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
const int   FINGER_OF[5]  = {0, 1, 2, 3, 4};          // actuator that moves index, middle, ring, little, thumb

// ===================================================================== PINS
const int PIN_IN1[5] = {13, 16, 18, 23, 26};          // DRV8871 IN1 of motor 1..5 (Case 1 uses 1..3)
const int PIN_IN2[5] = { 4, 17, 19, 25, 27};          // DRV8871 IN2
const int PIN_MUX_S[4] = {33, 14, 5, 15};            // CD74HC4067 S0..S3
const int PIN_MUX   = 34;                            // CD74HC4067 SIG: 0-4 position, 5-9 fingertip force, 10 battery
const int PIN_EMG   = 35;                            // MyoWare 2.0 ENV
const int PIN_ESTOP = 39;                            // E-stop, normally closed to GND, 10 k pull-up: pressed or cut = HIGH
const int PIN_LED   = 2;
const int PIN_SERVO = 32;                            // thumb rotation servo
const float THUMB_DEG = 50.0f;                       // thumb opposite to the fingers
const float DT = 0.005f;                             // control period [s]
const float FSR_PULLDOWN = 3300.0f, FSR_PARALLEL = 33000.0f;   // the parallel resistor sits at the sensor: a cut wire reads 0 V

// ===================================================================== DATA
enum Mode { M_OPEN, M_GRASP, M_FORCE_LIMIT, M_LOST, M_WATCHDOG, M_DROWSY, M_ESTOP, M_FAULT, M_NOT_CALIBRATED, M_LOW_BATTERY, M_TEST };
const char *MODE_NAME[] = {"OPEN", "GRASP", "GRASP-FORCE-LIMIT", "SIGNAL-LOST", "WATCHDOG", "DROWSY-RELEASE", "E-STOP", "SENSOR-FAULT", "NOT-CALIBRATED", "LOW-BATTERY", "TEST-SIGNAL"};
enum State { NONE = -1, RELAXED = 0, FOCUSED = 1, SLEEPY = 2 };

struct Command { bool grasp; float level; Mode mode; };

Preferences flash;
struct Calibration {
  float open_mV[5], close_mV[5];                     // position sensors
  float siemens_per_N[5];                            // force sensors
  float emg_rest, emg_mvc;                           // [mV]
  bool  has_open, has_close, has_emg;
} cal;

float pos[NA], force[NA], battery = 12.0f, volt[NA];
bool  sensorOk = true, pcEstop = false, pcOverride = false;
int   pcState = NONE;
float now_s = 0, pcTime = -100, batteryLow = 0;
Mode  mode = M_NOT_CALIBRATED;
enum Test { T_AUTO, T_ON, T_OFF } test = T_AUTO;     // test signal: AUTO = when no sensor is there

// ===================================================================== HARDWARE
adc_cali_handle_t adcCurve = NULL;

void adcBegin() {                                     // own curve: chips without calibration fuses use the typical 1100 mV reference
  adc_cali_line_fitting_config_t c = {};
  c.unit_id = ADC_UNIT_1; c.atten = ADC_ATTEN_DB_12; c.bitwidth = ADC_BITWIDTH_12; c.default_vref = 1100;
  adc_cali_create_scheme_line_fitting(&c, &adcCurve);
}

float milliVolts(int pin) {
  int mV = 0;
  adc_cali_raw_to_voltage(adcCurve, analogRead(pin), &mV);
  return mV;
}

float readMux(int ch) {                               // [mV], mean of two readings
  for (int i = 0; i < 4; i++) digitalWrite(PIN_MUX_S[i], (ch >> i) & 1);
  delayMicroseconds(10);
  return 0.5f * (milliVolts(PIN_MUX) + milliVolts(PIN_MUX));
}

float fsrForce(float mV, int finger) {                // fingertip force [N]; NAN = cut wire
  if (mV < 180) return NAN;
  float r = FSR_PULLDOWN * (3300.0f - mV) / mV;
  return max(0.0f, (1.0f / r - 1.0f / FSR_PARALLEL) / cal.siemens_per_N[finger]);
}

void readSensors() {
  sensorOk = true;
  for (int i = 0; i < NA; i++) {
    float mV = readMux(i);
    if (mV < 180 || mV > 2700) sensorOk = false;      // the resistors keep a healthy sensor inside 260..2450 mV
    pos[i] = (mV - cal.open_mV[i]) / (cal.close_mV[i] - cal.open_mV[i]) * STROKE[i];
    force[i] = 0;
  }
  for (int f = 0; f < 5; f++) {                       // strongest finger of every actuator
    float N = fsrForce(readMux(5 + f), f);
    if (isnan(N)) sensorOk = false;
    else force[FINGER_OF[f]] = max(force[FINGER_OF[f]], N);
  }
  battery += 0.02f * (readMux(10) * 1e-3f * 5.7f - battery);      // divider 47 k / 10 k
}

void drive(int i, float V) {                          // V > 0 closes the hand
  volt[i] = V;
  int duty = (int)(min(fabsf(V) / max(battery, 6.0f), 1.0f) * 1023);
  ledcWrite(PIN_IN1[i], V > 0 ? duty : 0);
  ledcWrite(PIN_IN2[i], V < 0 ? duty : 0);
}

bool estopPressed() { return digitalRead(PIN_ESTOP) == HIGH || pcEstop; }

void thumb(float deg) {                               // 0.5 to 2.5 ms pulse, 50 Hz
  static bool attached = false;
  if (!attached) { ledcAttach(PIN_SERVO, 50, 14); attached = true; }
  ledcWrite(PIN_SERVO, (int)((0.5f + constrain(deg, 0.0f, 90.0f) / 180.0f * 2.0f) / 20.0f * 16383));
}

// ===================================================================== CONTROLLER (same rules as the application and MATLAB)
struct Controller {
  float ref[NA], I[NA], d[NA], yPrev[NA], anchor[NA], tStuck[NA], tFault, tWire;
  bool  touch[NA], started = false, fault = false, limiting = false;

  void start() {                                      // begin from the real position, so that the hand never jumps
    for (int i = 0; i < NA; i++) { ref[i] = yPrev[i] = anchor[i] = pos[i]; I[i] = d[i] = tStuck[i] = 0; touch[i] = false; }
    tFault = tWire = 0; started = true; fault = limiting = false;
  }

  void checkSensors() {
    tWire = sensorOk ? 0 : tWire + DT;                // cut wire for 0.1 s
    if (!fault && tWire >= 0.1f) { fault = true; tFault = 0; }
    for (int i = 0; i < NA; i++) {                    // voltage but no motion and no contact for 0.4 s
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
      for (int i = 0; i < NA; i++) drive(i, tFault < 2.4f * STROKE[i] / V0 ? -0.5f * V_MAX : 0);
      return;
    }
    float limit = N_LIMIT * forceK * max(c.level, 0.2f), peak = 0;
    for (int i = 0; i < NA; i++) peak = max(peak, force[i]);
    limiting = c.grasp && peak / limit > (limiting ? 0.60f : 0.80f);
    for (int i = 0; i < NA; i++) {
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

// ===================================================================== EMG: ENVELOPE -> CLOSE OR OPEN
float emgOn = 0.20f, emgOff = 0.12f, emgHold = 0.25f;     // thresholds of the normalised envelope, confirmation time [s]; command "set emg"
float emgEnvelope = 0, emgU = 0, emgLevel = 0, emgTime = 0;
bool  emgGrasp = false, emgLost = false;
int   emgCount = 0;

float readEmg() {                                          // [mV], mean of 8 readings
  float m = 0;
  for (int i = 0; i < 8; i++) m += milliVolts(PIN_EMG) / 8.0f;
  return m;
}

bool testSignal() { return test == T_ON || (test == T_AUTO && !cal.has_emg); }

float testEmg() {                                          // 3 s of rest, 5 s of contraction, first weak and then strong
  static float u = 0;
  float t = fmodf(now_s, 16.0f), goal = t < 3 ? 0 : t < 8 ? 0.45f : t < 11 ? 0 : 0.85f;
  u += 0.08f * (goal - u);
  return cal.emg_rest + (u + random(-25, 26) * 1e-3f * (0.2f + u)) * (cal.emg_mvc - cal.emg_rest);
}

void emgSample() {                                         // every 10 ms
  static int high = 0, n = 0;
  emgEnvelope = testSignal() ? testEmg() : readEmg();
  if (++n % 2 == 0) Serial.printf("#E,%.0f,%.3f\n", emgEnvelope, emgU);          // the application reads this line
  emgTime = now_s;
  high = emgEnvelope > 3000 ? high + 1 : 0;                // at the supply rail for 0.1 s: electrode off
  emgLost = high >= 10;
  if (emgLost) { emgGrasp = false; emgCount = 0; emgU = emgLevel = 0; return; }
  emgU = constrain((emgEnvelope - cal.emg_rest) / (cal.emg_mvc - cal.emg_rest), 0.0f, 1.2f);
  bool change = emgGrasp ? emgU < emgOff : emgU > emgOn;
  emgCount = change ? emgCount + 1 : 0;
  if (emgCount >= emgHold * 100) { emgGrasp = !emgGrasp; emgCount = 0; }
  emgLevel = emgGrasp ? constrain((emgU - 0.10f) / 0.70f, 0.2f, 1.0f) : 0;       // stronger contraction = stronger grip
}

void calibrateEmg() {
  for (int i = 0; i < NA; i++) drive(i, 0);
  float sum[2] = {0, 0};
  const int seconds[2] = {5, 3};
  for (int part = 0; part < 2; part++) {
    Serial.println(part ? "# contract as strongly as you can (3 s)" : "# relax the forearm (5 s)");
    int n = 0;
    for (int k = 0; k < seconds[part] * 100; k++) {
      float mV = readEmg();
      if (k >= seconds[part] * 50) { sum[part] += mV; n++; }                     // the second half counts
      delay(10);
      feedLoopWDT();
    }
    sum[part] /= n;
  }
  if (sum[1] < sum[0] + 100) { Serial.println("# failed: the contraction is not clear. Check the electrodes and the gain"); return; }
  cal.emg_rest = sum[0]; cal.emg_mvc = sum[1]; cal.has_emg = true;
  Serial.printf("# EMG rest %.0f mV, maximum %.0f mV\n", cal.emg_rest, cal.emg_mvc);
}

// ===================================================================== SUPERVISOR
Command supervisor() {
  bool pc = pcOverride && now_s - pcTime < WATCHDOG_S;      // the PC may send a command: "state 1" = close, "state 0" = open
  Command c = {pc ? pcState == FOCUSED : emgGrasp, pc ? 1.0f : emgLevel, M_OPEN};
  if (estopPressed())                                        c.mode = M_ESTOP;
  else if (batteryLow > 3)                                   c.mode = M_LOW_BATTERY;
  else if (!pc && emgLost)                                   c.mode = M_LOST;
  else if (!pc && now_s - emgTime > WATCHDOG_S)              c.mode = M_WATCHDOG;
  else if (c.grasp)                                          c.mode = M_GRASP;
  if (c.mode != M_GRASP) { c.grasp = false; c.level = 0; }
  return c;
}

// ===================================================================== SERIAL COMMANDS
void identity() {                                           // #ID,board,case,signal,version,source of the signal
  Serial.printf("#ID,ESP32,2,EMG,2.1,%s\n", testSignal() ? "TEST" : "SENSOR");
}

void help() {
  Serial.println("# cal open | cal close | cal force <finger 1-5> <N> | cal emg | jog <actuator> <V> <ms>");
  Serial.println("# state 0|1|2 (command from the PC) | auto | estop | run | thumb <deg> | test on|off|auto | id | help");
  Serial.println("# set speed <30-115 %> | set force <20-100 %> | set emg <on %> <off %> <ms> | set cal <rest mV> <maximum mV>");
}

void handle(String s) {
  s.trim();
  float a = 0, b = 0, h = 0;
  int   i = 0, f = 0;
  if (s == "cal open" || s == "cal close") {
    bool open = s == "cal open";
    for (int k = 0; k < NA; k++) (open ? cal.open_mV : cal.close_mV)[k] = readMux(k);
    (open ? cal.has_open : cal.has_close) = true;
    controller.started = false;
    for (int k = 0; k < NA; k++)
      if (cal.has_open && cal.has_close && fabsf(cal.close_mV[k] - cal.open_mV[k]) < 300) {
        cal.has_close = false;
        Serial.printf("# actuator %d: start and end are too close to each other, repeat the calibration\n", k + 1);
      }
  } else if (sscanf(s.c_str(), "cal force %d %f", &f, &a) == 2 && f >= 1 && f <= 5 && a > 0) {
    float mV = readMux(4 + f), r = FSR_PULLDOWN * (3300.0f - mV) / max(mV, 1.0f), g = (1.0f / r - 1.0f / FSR_PARALLEL) / a;
    if (g < 1e-6f) { Serial.println("# failed: no force on this finger"); return; }
    cal.siemens_per_N[f - 1] = g;
  } else if (s == "cal emg") {
    calibrateEmg();
  } else if (sscanf(s.c_str(), "jog %d %f %f", &i, &a, &b) == 3 && i >= 1 && i <= NA) {
    if (estopPressed()) { Serial.println("# E-STOP is active"); return; }
    drive(i - 1, constrain(a, -6.0f, 6.0f));                 // slow and short, for the calibration only
    delay((int)constrain(b, 0.0f, 1000.0f));
    drive(i - 1, 0);
    controller.started = false;
    Serial.printf("# position sensor %d: %.0f mV\n", i, readMux(i - 1));
    return;
  } else if (sscanf(s.c_str(), "state %d", &i) == 1 && i >= 0 && i <= 2) {
    pcState = i; pcTime = now_s; pcOverride = true;
    return;
  } else if (sscanf(s.c_str(), "set speed %d", &i) == 1) { speedK = constrain(i, 30, 115) / 100.0f; return; }
  else if (sscanf(s.c_str(), "set force %d", &i) == 1) { forceK = constrain(i, 20, 100) / 100.0f; return; }
  else if (sscanf(s.c_str(), "set emg %f %f %f", &a, &b, &h) == 3 && b < a) {       // on [%], off [%], confirmation time [ms]
    emgOn = constrain(a, 5.0f, 60.0f) / 100; emgOff = constrain(b, 2.0f, 50.0f) / 100; emgHold = constrain(h, 150.0f, 600.0f) / 1000;
    return;
  }
  else if (sscanf(s.c_str(), "set cal %f %f", &a, &b) == 2 && b > a + 60) {         // EMG at rest and at maximum contraction [mV], measured by the application
    cal.emg_rest = a; cal.emg_mvc = b; cal.has_emg = true;
    return;
  }
  else if (s == "auto")  { pcOverride = false; return; }
  else if (s == "estop") { pcEstop = true; return; }
  else if (s == "run")   { pcEstop = false; return; }
  else if (s == "id")    { identity(); return; }
  else if (s == "test on" || s == "test off" || s == "test auto") { test = s == "test on" ? T_ON : s == "test off" ? T_OFF : T_AUTO; identity(); return; }
  else if (sscanf(s.c_str(), "thumb %f", &a) == 1) { thumb(a); return; }
  else { help(); return; }
  flash.putBytes("cal", &cal, sizeof(cal));
  Serial.println("# saved");
  identity();
}

void readSerial() {
  static String line;
  while (Serial.available()) {
    char ch = Serial.read();
    if (ch == '\n' || ch == '\r') { if (line.length()) handle(line); line = ""; }
    else if (line.length() < 60) line += ch;
  }
}

void printStatus() {                                         // 5 times per second: #S,time,mode,command,envelope,positions,forces,battery
  Serial.printf("#S,%.2f,%s,%d,%.2f", now_s, MODE_NAME[mode], emgGrasp, emgU);
  for (int i = 0; i < NA; i++) Serial.printf(",%.2f", pos[i]);
  for (int i = 0; i < NA; i++) Serial.printf(",%.2f", force[i]);
  Serial.printf(",%.1f\n", battery);
}

// ===================================================================== START AND MAIN LOOP
void setup() {
  for (int i = 0; i < 5; i++) {                              // motors off first
    ledcAttach(PIN_IN1[i], 20000, 10); ledcWrite(PIN_IN1[i], 0);
    ledcAttach(PIN_IN2[i], 20000, 10); ledcWrite(PIN_IN2[i], 0);
  }
  for (int i = 0; i < 4; i++) pinMode(PIN_MUX_S[i], OUTPUT);
  pinMode(PIN_ESTOP, INPUT);
  pinMode(PIN_LED, OUTPUT);
  Serial.setTxBufferSize(1024);
  Serial.begin(115200);
  flash.begin("hand");
  if (flash.getBytes("cal", &cal, sizeof(cal)) != sizeof(cal)) {
    memset(&cal, 0, sizeof(cal));
    for (int i = 0; i < 5; i++) { cal.close_mV[i] = 2500; cal.siemens_per_N[i] = 5e-5f; }     // typical FSR 402
    cal.emg_rest = 160; cal.emg_mvc = 1900;
  }
  thumb(THUMB_DEG);
  adcBegin();
  enableLoopWDT();                                            // a frozen program restarts the board, the drivers then switch off
  help();
  identity();
}

void control() {                                             // every 5 ms
  readSensors();
  batteryLow = battery < 9.0f ? batteryLow + DT : 0;          // 3 V per lithium cell
  if (!(cal.has_open && cal.has_close && cal.has_emg)) {
    mode = M_NOT_CALIBRATED;
    for (int i = 0; i < NA; i++) drive(i, 0);
    return;
  }
  if (testSignal()) {                                         // the test signal never moves the motors
    mode = estopPressed() ? M_ESTOP : M_TEST;
    controller.started = false;
    for (int i = 0; i < NA; i++) drive(i, 0);
    return;
  }
  Command c = supervisor();
  controller.update(c);
  mode = controller.fault ? M_FAULT : (c.mode == M_GRASP && controller.limiting) ? M_FORCE_LIMIT : c.mode;
}

void loop() {
  static uint32_t tControl = micros(), tSignal = micros(), tStatus = millis();
  uint32_t t = micros();
  if (t - tControl > 100000) { tControl = t; tSignal = t; }      // after a pause (jog, calibration) go on from now
  if (t - tSignal >= 10000) { tSignal += 10000; emgSample(); }
  if (t - tControl >= 5000) { tControl += 5000; now_s += DT; control(); }
  if (millis() - tStatus >= 200) {
    tStatus += 200;
    printStatus();
    digitalWrite(PIN_LED, mode == M_GRASP || mode == M_FORCE_LIMIT || (mode > M_FORCE_LIMIT && mode != M_TEST && (millis() / 200) % 2));    // on = grasp, blinking = safety stop
  }
  readSerial();
}
