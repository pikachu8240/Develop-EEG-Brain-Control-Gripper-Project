// Actuators, hand and object: the same equations and values as 08_GUI/software/eegbio/hands.py and actuator.py.
#pragma once
struct Plant {
  double s[NA] = {}, v[NA] = {}, tip[NA] = {}, seen[NA] = {};
  bool cut = false, stuck = false, object = true;

  void load(int i, double &N, double &F) const {
    if (NA == 3) {
      const double stroke[3] = {50, 60, 40}, rom[3] = {260, 260, 150}, fingers[3] = {2, 2, 1};
      double r = stroke[i] / (rom[i] * M_PI / 180), q = s[i] / r;
      double tone = 0.5 * (0.25 / (M_PI / 2)) * q * 90 / 260, d = object ? std::max(q - 0.55 * stroke[i] / r, 0.0) : 0, c = 2 * 0.10 * d;
      N = c / 0.060; F = fingers[i] * (tone + c) / (r * 1e-3) / std::exp(-0.150 * M_PI);
    } else {
      const double G[5] = {1.95, 1.70, 1.95, 2.40, 5.39}, contact[5] = {5.67, 7.80, 5.67, 4.32, 6.93};
      double d = object ? std::max(s[i] - contact[i], 0.0) : 0;
      N = 2.0 * G[i] * d; F = std::min(N * G[i], 45.0) + 3.0;
    }
  }

  void step(double dt) {
    const double F0 = NA == 3 ? 81.9 : 30.0 * 15 / 7, tau = NA == 3 ? 0.05 : 0.04, supply = 12.0;
    for (int i = 0; i < NA; i++) {
      double V = supply * (board.duty[PIN_IN1[i]] - board.duty[PIN_IN2[i]]) / 1023.0, N, F;
      load(i, N, F);
      double speed = V0 * V / 12.0;
      if (V > 0) speed = std::max(0.0, speed - V0 / F0 * F);
      v[i] += dt / tau * (speed - v[i]);
      s[i] = std::min(std::max(s[i] + v[i] * dt, 0.0), (double)STROKE[i]);
      load(i, tip[i], F);
      if (!stuck) seen[i] = s[i];
      board.mux_mV[i] = 3300 * (1.2 + 10 * seen[i] / STROKE[i]) / 15.1;           // 10 k potentiometer, 1.2 k and 3.9 k resistors
    }
    for (int f = 0; f < 5; f++) {
      double g = 1 / 33000.0 + 5e-5 * tip[FINGER_OF[f]];                            // force sensor with its parallel resistor
      board.mux_mV[5 + f] = cut && f == 0 ? 0 : 3300 * 3300.0 / (3300.0 + 1 / g);
    }
    board.mux_mV[10] = supply * 1000 / 5.7;
  }
};
