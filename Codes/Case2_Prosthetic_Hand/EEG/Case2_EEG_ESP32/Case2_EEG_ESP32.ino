/*
  Case2_EEG_ESP32.ino

  Case 2: prosthetic hand, 5 actuators and a thumb servo
  Control signal: EEG (ADS1115 on I2C, channel A1). Focused = close, Relaxed or Sleepy = open.

  Board:      ESP32 DevKit (WROOM-32), Arduino core "esp32" 3.x
  Libraries:  Adafruit ADS1X15 (Library Manager)
  Serial:     115200 baud. The application finds the board and starts by itself
  Wiring:     01_Hardware/ESP32_Universal_Board (the same board serves both cases)

  First start
    1. Motor supply off, Serial Monitor open. Type  help
    2. Motor supply on. Move every actuator with  jog 1 4 300  (actuator, volts, milliseconds)
       to the start of its stroke (hand open), then type  cal open
    3. Move every actuator to the end of its stroke, then type  cal close
    4. Press a fingertip with a known force and type  cal force 1 5  (finger, newton)
    5. Wear the electrodes. The first decision comes after 5 to 6 s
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
#include <Wire.h>
#include <Adafruit_ADS1X15.h>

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

// ===================================================================== EEG: SAMPLES -> STATE
// 250 samples/s. The mean of 5 samples (20 ms) removes the 50 Hz mains. Every 7th value is kept: 35.7 samples/s,
// close to the 37 samples/s of the recordings that trained the model.
Adafruit_ADS1115 ads;
const int   DECIMATE = 7;
const float FS = 250.0f / DECIMATE;
const int   WIN = 107, HOP = 36, NPER = 71, NF = 13;      // 3 s window, 1 s step, 2 s Welch segments

// Nearest-centroid model (mean, std, Relaxed, Focused, Sleepy), the same numbers as in 04_MATLAB.
// The training labels are pseudo-labels from clustering. Train it again with labelled recordings of the user.
const float MODEL[NF][5] = {
  {0.194117f, 0.162371f, 2.70051f, -0.938366f, -0.0651657f},   // rel_delta
  {0.142981f, 0.108308f, 0.0595388f, -1.08938f, 0.173314f},   // rel_theta
  {0.36568f, 0.209365f, -1.31776f, -1.38768f, 0.333583f},   // rel_alpha
  {0.27036f, 0.239432f, -0.663879f, 2.36227f, -0.332535f},   // rel_beta
  {-0.457858f, 0.491396f, 1.47479f, -0.293101f, -0.0714568f},   // log_theta_alpha
  {-0.140309f, 0.620343f, 0.215681f, 2.09108f, -0.35939f},   // log_beta_alpha
  {-0.320465f, 0.606052f, -0.277057f, 2.21427f, -0.339646f},   // log_engagement
  {0.744212f, 0.219577f, 0.0827451f, -2.00956f, 0.321903f},   // spec_entropy
  {14.2647f, 1.74747f, -2.04508f, -0.3302f, 0.219542f},   // sef90
  {1.7277f, 0.153537f, -3.4024f, 0.22112f, 0.239267f},   // hjorth_mobility
  {1.04039f, 0.129741f, 3.07888f, -0.194239f, -0.217473f},   // hjorth_complexity
  {0.674605f, 0.109633f, -3.27131f, 0.147585f, 0.240679f},   // zcr
  {-0.369736f, 3.682f, 2.2423f, -0.0274478f, -0.177026f},   // kurtosis
};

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
  return TEST_MEAN[s] + TEST_STEP[s] * (int8_t)TEST_EEG[s][k % TEST_N];
}

float ring[WIN], last5[5];
int   ringPos = 0, ringCount = 0, sampleCount = 0, hopCount = 0, badWindows = 0, candidate = NONE, candidateCount = 0;
int   eegState = NONE;
float eegConf = 0, eegTime = 0;
bool  eegLost = false, adsFound = false;

bool testSignal() { return test == T_ON || (test == T_AUTO && !adsFound); }

bool windowOk(const float *x) {                            // rail, flat or movement
  float lo = 1e9, hi = -1e9, m = 0, v = 0;
  for (int i = 0; i < WIN; i++) { lo = min(lo, x[i]); hi = max(hi, x[i]); m += x[i] / WIN; }
  for (int i = 0; i < WIN; i++) v += (x[i] - m) * (x[i] - m) / WIN;
  return lo >= 0.05f && hi <= 3.25f && sqrtf(v) >= 0.002f && hi - lo <= 1.0f;
}

float variance(const float *x, int n) {
  double m = 0, v = 0;
  for (int i = 0; i < n; i++) m += x[i];
  m /= n;
  for (int i = 0; i < n; i++) v += (x[i] - m) * (x[i] - m);
  return v / n + 1e-18;
}

void eegFeatures(const float *w, float fs, float *f) {     // 13 features that do not depend on the gain
  static float x[WIN], dx[WIN], ddx[WIN], P[NPER / 2 + 1], cosT[NPER], sinT[NPER], hann[NPER];
  static bool  ready = false;
  if (!ready) {
    for (int i = 0; i < NPER; i++) { float a = 2 * PI * i / NPER; cosT[i] = cosf(a); sinT[i] = sinf(a); hann[i] = 0.5f - 0.5f * cosf(a); }
    ready = true;
  }
  double st = 0, sx = 0, stt = 0, stx = 0;                 // remove the straight line
  for (int i = 0; i < WIN; i++) { st += i; sx += w[i]; stt += (double)i * i; stx += (double)i * w[i]; }
  double b = (WIN * stx - st * sx) / (WIN * stt - st * st), a = (sx - b * st) / WIN;
  for (int i = 0; i < WIN; i++) x[i] = w[i] - a - b * i;
  float W2 = 0;                                            // Welch spectrum: Hann window, half overlap
  for (int i = 0; i < NPER; i++) W2 += hann[i] * hann[i];
  int step = NPER - NPER / 2, seg = (WIN - NPER) / step + 1;
  for (int k = 0; k <= NPER / 2; k++) {
    P[k] = 0;
    for (int s = 0; s < seg; s++) {
      float re = 0, im = 0;
      for (int i = 0; i < NPER; i++) { float q = x[s * step + i] * hann[i]; int j = (k * i) % NPER; re += q * cosT[j]; im -= q * sinT[j]; }
      P[k] += (re * re + im * im) / (seg * fs * W2);
    }
    if (k > 0) P[k] *= 2;                                  // NPER is odd: no bin at the Nyquist frequency
  }
  float df = fs / NPER, top = min(30.0f, 0.45f * fs), alias = fmodf(50.0f, fs), total = 0, band[4] = {0, 0, 0, 0};
  alias = min(alias, fs - alias);                          // 50 Hz mains after sampling
  bool skip = alias > 0.3f && alias < fs / 2 - 0.2f;
  int  n = 0;
  auto keep = [&](int k) { float q = k * df; return q >= 0.5f && q <= top && !(skip && fabsf(q - alias) <= 0.7f); };
  for (int k = 0; k <= NPER / 2; k++) if (keep(k)) {
    float q = k * df; total += P[k]; n++;
    if (q < 4) band[0] += P[k]; else if (q < 8) band[1] += P[k]; else if (q < 12) band[2] += P[k]; else if (q >= 13 && q < top) band[3] += P[k];
  }
  float H = 0, c = 0, sef = 0; bool found = false;
  for (int k = 0; k <= NPER / 2; k++) if (keep(k)) {       // spectral entropy and 90 % edge
    float p = P[k] / (total + 1e-18f); H -= p * logf(p + 1e-18f); c += p;
    if (!found) { sef = k * df; found = c >= 0.9f; }
  }
  float D = band[0] * df, T = band[1] * df, A = band[2] * df, B = band[3] * df, e = 1e-12f;
  for (int i = 0; i < 4; i++) f[i] = band[i] / total;
  f[4] = log10f((T + e) / (A + e)); f[5] = log10f((B + e) / (A + e)); f[6] = log10f((B + e) / (A + T + e));
  f[7] = H / logf(max(n, 2)); f[8] = sef; (void)D;
  for (int i = 0; i < WIN - 1; i++) dx[i] = x[i + 1] - x[i];
  for (int i = 0; i < WIN - 2; i++) ddx[i] = dx[i + 1] - dx[i];
  float vx = variance(x, WIN), v1 = variance(dx, WIN - 1), v2 = variance(ddx, WIN - 2);
  f[9] = sqrtf(v1 / vx); f[10] = sqrtf(v2 / v1) / f[9];
  int cross = 0;
  for (int i = 0; i < WIN - 1; i++) cross += (x[i] < 0) != (x[i + 1] < 0);
  f[11] = (float)cross / (WIN - 1);
  double m4 = 0;
  for (int i = 0; i < WIN; i++) m4 += pow(x[i], 4) / WIN;
  f[12] = m4 / ((double)vx * vx) - 3;
}

int classify(const float *f, float *conf) {
  float d2[3] = {0, 0, 0}, p[3], sum = 0;
  for (int i = 0; i < NF; i++) for (int s = 0; s < 3; s++) { float q = MODEL[i][2 + s] - (f[i] - MODEL[i][0]) / MODEL[i][1]; d2[s] += q * q; }
  int best = 0;
  for (int s = 1; s < 3; s++) if (d2[s] < d2[best]) best = s;
  for (int s = 0; s < 3; s++) { p[s] = expf(-0.5f * (d2[s] - d2[best])); sum += p[s]; }
  *conf = p[best] / sum;
  return best;
}

void eegWindow() {                                         // once per second
  static float x[WIN], f[NF];
  for (int i = 0; i < WIN; i++) x[i] = ring[(ringPos + i) % WIN];
  eegTime = now_s;
  if (!windowOk(x)) {
    candidate = NONE; candidateCount = 0;
    if (++badWindows >= 5) { eegLost = true; eegState = NONE; }
    return;
  }
  badWindows = 0; eegLost = false;
  eegFeatures(x, FS, f);
  int s = classify(f, &eegConf);
  if (eegConf < 0.5f) return;
  if (s == eegState) { candidate = NONE; candidateCount = 0; }
  else if (s == candidate) { if (++candidateCount >= 3) { eegState = s; candidate = NONE; candidateCount = 0; } }   // 3 equal results change the state
  else { candidate = s; candidateCount = 1; }
}

void eegSample() {                                         // every 4 ms
  int16_t raw = testSignal() ? testEeg() : ads.getLastConversionResults();
  Serial.printf("%lu,%d\n", (unsigned long)micros(), raw);   // the application reads this line
  last5[sampleCount % 5] = raw * 0.125e-3f;                // gain 1: 0.125 mV per count
  if (++sampleCount % DECIMATE) return;
  float m = 0;
  for (int i = 0; i < 5; i++) m += last5[i] / 5;
  ring[ringPos] = m; ringPos = (ringPos + 1) % WIN;
  if (ringCount < WIN) ringCount++;
  if (++hopCount >= HOP && ringCount == WIN) { hopCount = 0; eegWindow(); }
}

// ===================================================================== SUPERVISOR
Command supervisor() {
  static float t0 = now_s;
  bool pc = pcOverride && now_s - pcTime < WATCHDOG_S;      // a classifier on the PC may send the state: "state 1"
  int  s = pc ? pcState : eegState;
  Command c = {s == FOCUSED, 1.0f, M_OPEN};
  if (estopPressed())                                        c.mode = M_ESTOP;
  else if (batteryLow > 3)                                   c.mode = M_LOW_BATTERY;
  else if (!pc && eegLost)                                   c.mode = M_LOST;
  else if (!pc && now_s - eegTime > WATCHDOG_S && now_s - t0 > 3 + WATCHDOG_S) c.mode = M_WATCHDOG;
  else if (s == SLEEPY)                                      c.mode = M_DROWSY;
  else if (c.grasp)                                          c.mode = M_GRASP;
  if (c.mode != M_GRASP) { c.grasp = false; c.level = 0; }
  return c;
}

// ===================================================================== SERIAL COMMANDS
void identity() {                                           // #ID,board,case,signal,version,source of the signal
  Serial.printf("#ID,ESP32,2,EEG,2.1,%s\n", testSignal() ? "TEST" : "SENSOR");
}

void help() {
  Serial.println("# cal open | cal close | cal force <finger 1-5> <N> | jog <actuator> <V> <ms>");
  Serial.println("# state 0|1|2 (command from the PC) | auto | estop | run | thumb <deg> | test on|off|auto | id | help");
  Serial.println("# set speed <30-115 %> | set force <20-100 %>");
}

void handle(String s) {
  s.trim();
  float a = 0, b = 0;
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

void printStatus() {                                         // 5 times per second: #S,time,mode,state,confidence,positions,forces,battery
  Serial.printf("#S,%.2f,%s,%d,%.2f", now_s, MODE_NAME[mode], pcOverride ? pcState : eegState, eegConf);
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

  }
  thumb(THUMB_DEG);
  Wire.begin(21, 22);
  Wire.setClock(400000);
  adsFound = ads.begin();
  if (adsFound) {
    ads.setGain(GAIN_ONE);
    ads.setDataRate(RATE_ADS1115_250SPS);
    ads.startADCReading(ADS1X15_REG_CONFIG_MUX_SINGLE_1, true);                     // continuous, channel A1
  } else {
    Serial.println("# ADS1115 not found: check SDA 21, SCL 22 and 3.3 V");          // the test signal is used instead
  }
  adcBegin();
  enableLoopWDT();                                            // a frozen program restarts the board, the drivers then switch off
  help();
  identity();
}

void control() {                                             // every 5 ms
  readSensors();
  batteryLow = battery < 9.0f ? batteryLow + DT : 0;          // 3 V per lithium cell
  if (!(cal.has_open && cal.has_close)) {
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
  if (t - tSignal >= 4000) { tSignal += 4000; eegSample(); }
  if (t - tControl >= 5000) { tControl += 5000; now_s += DT; control(); }
  if (millis() - tStatus >= 200) {
    tStatus += 200;
    printStatus();
    digitalWrite(PIN_LED, mode == M_GRASP || mode == M_FORCE_LIMIT || (mode > M_FORCE_LIMIT && mode != M_TEST && (millis() / 200) % 2));    // on = grasp, blinking = safety stop
  }
  readSerial();
}
