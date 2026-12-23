#pragma once
#include "Arduino.h"
#define GAIN_ONE 0
#define RATE_ADS1115_250SPS 0
#define ADS1X15_REG_CONFIG_MUX_SINGLE_1 0
struct Adafruit_ADS1115 {
  bool begin() { return true; }
  void setGain(int) {}
  void setDataRate(int) {}
  void startADCReading(int, bool) {}
  int16_t getLastConversionResults() { return (int16_t)std::lround(board.ads_V / 0.125e-3); }
};
