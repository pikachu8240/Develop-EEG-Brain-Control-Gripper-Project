// Small stand-in for the Arduino core: lets the sketches run on a PC against a simulated hand. See test_firmware.py.
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdarg>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
using std::min;
using std::max;
#define PI 3.14159265358979f
#define HIGH 1
#define LOW 0
#define INPUT 0
#define OUTPUT 1
#define constrain(x, a, b) ((x) < (a) ? (a) : (x) > (b) ? (b) : (x))
inline float fabsf_(float x) { return std::fabs(x); }

struct Board {                       // the simulated board, filled in by plant.h
  double t_us = 0;
  bool   pin[40] = {};
  int    duty[40] = {};
  double mux_mV[16] = {}, emg_mV = 0, ads_V = 1.5;
  std::string rx, tx;
};
extern Board board;

inline unsigned long micros() { return (unsigned long)board.t_us; }
inline unsigned long millis() { return (unsigned long)(board.t_us / 1000); }
void advance_us(double us);          // moves the simulated time (and the hand) forward
inline void delay(int ms) { advance_us(1000.0 * ms); }
inline void delayMicroseconds(int us) {}
inline void pinMode(int, int) {}
inline void digitalWrite(int p, int v) { board.pin[p] = v; }
inline int  digitalRead(int p) { return board.pin[p]; }
inline bool ledcAttach(int, int, int) { return true; }
inline void ledcWrite(int p, int d) { board.duty[p] = d; }
inline void enableLoopWDT() {}
inline void feedLoopWDT() {}
inline long random(long a, long b) { return a + std::rand() % (b - a); }
inline int analogRead(int p) {
  int ch = board.pin[33] | board.pin[14] << 1 | board.pin[5] << 2 | board.pin[15] << 3;
  double mV = p == 34 ? board.mux_mV[ch] : board.emg_mV;
  return (int)std::lround(std::min(std::max(mV, 142.0), 3150.0));      // the ADC of the ESP32 does not see less than about 142 mV
}

struct String : std::string {
  using std::string::string;
  void trim() { while (size() && isspace(back())) pop_back(); while (size() && isspace(front())) erase(begin()); }
};
struct SerialPort {
  void setTxBufferSize(int) {}
  void begin(long) {}
  int  available() { return (int)board.rx.size(); }
  char read() { char c = board.rx[0]; board.rx.erase(0, 1); return c; }
  void println(const char *s) { board.tx += s; board.tx += '\n'; }
  void printf(const char *f, ...) { char b[400]; va_list a; va_start(a, f); vsnprintf(b, sizeof b, f, a); va_end(a); board.tx += b; }
};
extern SerialPort Serial;
