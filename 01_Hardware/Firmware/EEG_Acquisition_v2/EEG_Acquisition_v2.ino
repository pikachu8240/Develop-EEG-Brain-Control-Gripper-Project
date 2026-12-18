/*
 * EEG_Acquisition_v2.ino  -  fixes found while analysing the 2026-12-02 recordings
 * ---------------------------------------------------------------------------------
 * Problems in the original sketch (see 15_Docs/Arabic_Full_Project_Book.pdf, Part 3):
 *   1. 9600 baud + "Raw: ..\tVoltage: .." text  -> only ~37 samples/s actually reached the PC
 *      (the serial line, not delay(), was the bottleneck).  At fs = 37 Hz the 50 Hz mains
 *      interference ALIASES to |50-37| = 13 Hz, i.e. inside the EEG alpha/beta range.
 *   2. Voltage was printed with 2 decimals -> 10 mV steps, although one ADS1115 LSB is 0.125 mV.
 *
 * What this version does:
 *   - ADS1115 in CONTINUOUS mode at 250 SPS (fs = 250 Hz  ->  Nyquist 125 Hz, 50 Hz mains is a true 50 Hz
 *     tone that a digital notch can remove).
 *   - 115200 baud and a compact line  "<micros>,<raw>\n"  (~14 bytes -> 250 lines/s uses ~30 % of the link).
 *   - Raw 16-bit counts are sent; the PC converts to volts (raw * 0.125 mV at GAIN_ONE) so no resolution is lost.
 *
 * Wiring is unchanged: ADS1115 on I2C (A4/A5), EEG channel on A1 (single-ended).
 * STATUS: written to the Adafruit_ADS1X15 v2 API but NOT tested on hardware (no board in the authoring
 *         environment).  Test with the serial monitor first: you should see ~250 lines per second.
 */
#include <Wire.h>
#include <Adafruit_ADS1X15.h>

Adafruit_ADS1115 ads;

const unsigned long PERIOD_US = 4000UL;   // 250 Hz
unsigned long nextT;

void setup() {
  Serial.begin(115200);
  Wire.begin();
  Wire.setClock(400000);                  // I2C fast mode: needed for >250 SPS reads
  if (!ads.begin()) {
    Serial.println("Failed to find ADS1115!");
    while (1);
  }
  ads.setGain(GAIN_ONE);                  // +-4.096 V, 0.125 mV / LSB
  ads.setDataRate(RATE_ADS1115_250SPS);
  ads.startADCReading(ADS1X15_REG_CONFIG_MUX_SINGLE_1, /*continuous=*/true);
  nextT = micros() + PERIOD_US;
}

void loop() {
  while ((long)(micros() - nextT) < 0) { }   // wait for the next 4 ms tick
  unsigned long t = micros();
  nextT += PERIOD_US;
  int16_t raw = ads.getLastConversionResults();
  Serial.print(t);
  Serial.print(',');
  Serial.println(raw);
}
