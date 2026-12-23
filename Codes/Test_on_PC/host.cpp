// Runs one sketch (SKETCH) against the simulated hand. Reads a scenario from stdin, one line per 10 ms:
//   ads_V emg_mV estop force_wire_cut position_stuck object_present [command text]
// Writes one line per 10 ms: time, mode, positions, fingertip forces, voltages.
#include "Arduino.h"
#include <cstdlib>
#include <iostream>
#include <sstream>
#include <vector>
Board board;
SerialPort Serial;
#include SKETCH
#include "plant.h"

Plant plant;
double emgStart = -1;                 // time at which the simulated user starts the EMG calibration: 5 s of rest, then maximum contraction
void advance_us(double us) {
  for (double k = 0; k < us; k += 250) {
    board.t_us += 250;
    plant.step(250e-6);
    if (emgStart >= 0) board.emg_mV = board.t_us * 1e-6 - emgStart < 5 ? 160 : 1900;
  }
}

int main(int argc, char **argv) {
#ifdef FEATURES                      // print the 13 features of one window (values on stdin, sampling rate as argument)
  float w[WIN], f[NF];
  for (auto &x : w) std::cin >> x;
  eegFeatures(w, atof(argv[1]), f);
  for (float x : f) printf("%.6g ", x);
  return 0;
#endif
  plant.step(0);
#ifndef FEATURES
  cal.has_open = cal.has_close = true;                         // a calibrated device
  for (int i = 0; i < 5; i++) { cal.open_mV[i] = 3300 * 1.2 / 15.1; cal.close_mV[i] = 3300 * 11.2 / 15.1; cal.siemens_per_N[i] = 5e-5f; }
  cal.has_emg = true; cal.emg_rest = argc > 2 ? atof(argv[1]) : 0; cal.emg_mvc = argc > 2 ? atof(argv[2]) : 2000;
  flash.putBytes("cal", &cal, sizeof(cal));
  if (argc == 2) flash.data.clear();                           // a new board: nothing is stored
#endif
  setup();
  std::string line;
  while (std::getline(std::cin, line)) {
    std::istringstream in(line);
    int estop, cut, stuck, object;
    in >> board.ads_V >> board.emg_mV >> estop >> cut >> stuck >> object;
    std::string command;
    std::getline(in, command);
    emgStart = command == " cal emg" ? board.t_us * 1e-6 : -1;
    if (command.size() > 1) board.rx += command.substr(1) + "\n";
    board.pin[39] = estop;
    plant.cut = cut; plant.stuck = stuck; plant.object = object;
    for (int k = 0; k < 40; k++) { loop(); advance_us(250); }
    printf("%.3f %s", board.t_us * 1e-6, MODE_NAME[mode]);
    for (int i = 0; i < NA; i++) printf(" %.4f", plant.s[i]);
    for (int i = 0; i < NA; i++) printf(" %.4f", plant.tip[i]);
    for (int i = 0; i < NA; i++) printf(" %.3f", volt[i]);
    printf("\n");
  }
  fprintf(stderr, "%s", board.tx.c_str());
}
