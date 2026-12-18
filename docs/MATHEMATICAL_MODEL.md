# Mathematical model

This page collects the equations behind the project. The same equations are implemented three times, in Python (`08_GUI/software/eegbio`), in MATLAB/Octave (`04_MATLAB`) and in Simulink/Simscape (`05_Simulink_Simscape`). All mechanical constants come from one file, [`03_CAD_SolidWorks/cad_parameters.json`](../03_CAD_SolidWorks/cad_parameters.json), so the CAD, the controller and the simulations agree. Equation numbers follow the [technical report](../12_Report/Technical_Report.pdf). Back to the [README](../README.md).

## 1. Signal to command

**Windowing.** The EEG is cut into windows of 3 s that advance by 1 s. A quality gate rejects flat, saturated or motion-dominated windows.

**Features.** For each accepted window the pipeline computes 13 scale-free features: relative band powers (delta below 4 Hz, theta 4 to 8 Hz, alpha 8 to 13 Hz, beta above 13 Hz, using Welch's method [[12]](REFERENCES.md#ref-12)), the engagement index [[13]](REFERENCES.md#ref-13)

$$E = \frac{P_\beta}{P_\alpha + P_\theta}$$

and Hjorth parameters [[14]](REFERENCES.md#ref-14) (activity, mobility, complexity), plus zero-crossing rate and kurtosis.

**Classifier and supervisor.** A Random Forest [[15]](REFERENCES.md#ref-15) assigns Focused, Relaxed or Sleepy. The supervisor accepts a decision after three consecutive windows with confidence of at least 0.5 and maps it to a jaw target with fixed priorities:

| Priority | Condition | Command |
|---|---|---|
| 1 | E-STOP | open |
| 2 | watchdog (2.5 s without decision) or lost signal | open |
| 3 | Sleepy | open |
| 4 | Focused | grasp, $q = 0.60$ rad |
| 5 | Relaxed | open |

A force ceiling of 7 N backs the command off at 0.5 rad/s. The reference then passes a rate limiter (1.5 rad/s) and a first-order smoother (80 ms).

## 2. Case 1 gripper: electrical subsystem

The permanent-magnet DC motor obeys

$$L\,\frac{di}{dt} = V - R\,i - K_e\,\omega \qquad (1)$$

$$\tau_m = K_t \cdot \min(i,\, I_{max}) \qquad (2)$$

with $R = 3\ \Omega$, $L = 0.8$ mH, $K_t = 0.015$ N·m/A, a 6 V supply limit and a current limit $I_{max} = 0.6$ A. The electrical time constant $L/R = 0.27$ ms is two orders of magnitude shorter than the mechanical one.

## 3. Case 1 gripper: mechanics and gear train

The jaw angle is the motor angle divided by the reduction ratio $N = 100$:

$$q = \frac{\theta}{N} \qquad (3)$$

$$J_{eq}\,\frac{d\omega}{dt} = \tau_m - b_{eq}\,\omega - \frac{\tau_s + \tau_f + \tau_c}{N\,\eta} \qquad (4)$$

$$J_{eq} = J_m + \frac{J_{load}}{N^2}, \qquad b_{eq} = b_m + \frac{b_{load}}{N^2} \qquad (5)$$

where $\tau_s = k_s q$ is the return spring, $\tau_f = \tau_{coul}\,\mathrm{sgn}(\dot q)$ is Coulomb friction, $\tau_c$ is the contact torque and $\eta = 0.7$ is the gearbox efficiency. With these values $J_{eq} = 1.20\times10^{-6}$ kg·m² and $b_{eq} = 6\times10^{-7}$ N·m·s. The rotor dominates: the load inertia contributes only 0.06 %, which is why the tapered jaw of design V3 needed no re-tuning.

## 4. Contact with the object and grip force

Below the first-contact angle $q_{obj}$ the jaw is free. Above it the object acts as a spring and damper:

$$\tau_c = k_{obj}\,(q - q_{obj}) + c_{obj}\,\max(\dot q,\, 0) \quad (q > q_{obj}) \qquad (6)$$

$$F = \frac{\tau_c}{\text{arm}} \qquad (7)$$

In a static hold ($\dot q = 0$) the current limit caps the force at

$$F \approx \frac{N\,\eta\,K_t\,i}{\text{arm}} \qquad (8)$$

For the 40 mm object, $F_{max} = 100 \cdot 0.70 \cdot 0.015 \cdot 0.6 / 0.05816 = 10.83$ N. The 7 N software ceiling keeps normal holds below this capability.

## 5. State-space form and plant transfer function

With state $x = [i,\ \omega,\ q]^\top$ and input $V$, the equations form a third-order model, nonlinear only through saturation, Coulomb friction and the contact. Linearised about the free jaw:

$$G(s) = \frac{K_t / N}{\left(J_{eq} s^2 + b_{eq} s + k_s/N^2\right)\left(L s + R\right) + K_t K_e\, s} \qquad (9)$$

The poles are at $-3686$, $-64$ and $-0.04$ rad/s, so the plant behaves as an integrator with a 15.6 ms lag.

## 6. Gripper kinematics and statics

With jaw direction $\theta = \theta_0 - q/2$, jaw length $L$, pivot offset $y_p$ and pad offset $b$:

$$\text{tip} = \left(L\cos\theta,\ y_p + L\sin\theta\right) \qquad (10)$$

$$\text{gap}(u) = 2\left[y_p + u \sin\theta - \frac{b}{\cos\theta}\right] \qquad (11)$$

The contact angle for an object of diameter $D$ at distance $x_c$ is

$$q_c = 2\left(\theta_0 - \arcsin\frac{b + D/2}{R} + \psi\right), \quad R = \sqrt{x_c^2 + y_p^2},\ \ \psi = \operatorname{atan2}(y_p, x_c) \qquad (12)$$

and the lever arm and static force follow from

$$u_c = x_c\cos\theta - y_p\sin\theta, \qquad F = \frac{N\,\eta\,K_t\,i}{u_c} \qquad (13)$$

For the 40 mm object this gives $q_c = 0.550$ rad, a lever arm of 58.2 mm and $F_{max} = 10.83$ N. The static equation reproduces the simulated force within 0.27 N in the steady part of a grasp.

## 7. PID controller

The control law is a PID with derivative on measurement, conditional-integration anti-windup, integral separation ($|e| < 0.1$ rad) and an integrator reset on target jumps:

$$u(t) = K_p\, e(t) + K_i \int e\,dt - K_d\,\dot q, \qquad e = q_{ref} - q$$

The gains $K_p = 10.81$, $K_i = 2.19$, $K_d = 0.001$ were tuned by differential evolution [[16]](REFERENCES.md#ref-16), [[17]](REFERENCES.md#ref-17). The open loop $L(s) = C(s)\,G(s)$ has a phase margin of about 82° and a gain margin of about 54 dB [[35]](REFERENCES.md#ref-35), and the margins hold over 300 randomised plants.

| Controller | Rise time | Overshoot | Peak force |
|---|---|---|---|
| A: P only ($K_p = 3$) | never reaches 90 % | 0 % | 3.8 N |
| B: hand PI (20, 5) | 0.14 s | 0 % | 14.9 N (above $F_{max}$) |
| C: optimised PID | 0.28 s | 0 % | 10.8 N (at $F_{max}$) |

## 8. Finger kinematics (planar, Case 2 and OpenSim link)

Each finger has three phalanges with lengths $L_i$ and cumulative angles $a_i = q_1 + \dots + q_i$:

$$p(q) = \sum_{i} L_i \begin{bmatrix}\cos a_i \\ \sin a_i\end{bmatrix} \qquad (15)$$

The Jacobian $J$ maps joint rates to fingertip velocity [[36]](REFERENCES.md#ref-36). For the index finger (links 45, 25, 20 mm, DIP coupled to PIP) the constant-moment-arm tendon excursion is 24.5 mm, a first approximation to the 33.5 mm obtained in OpenSim with variable moment arms.

## 9. Case 2 tendon statics

Each finger is driven by one tendon with moment arms $r_i$ (assumed 8, 6, 5 mm) and return springs $k_i$ (assumed 0.020, 0.015, 0.010 N·m/rad). A closure variable $s \in [0, 1]$ scales the grasp posture, $q_i = s\,q_{i,grasp}$.

$$d = \sum_i r_i\, q_i \qquad (16)$$

$$\boldsymbol{\tau} = J^\top \mathbf{F} \qquad (17)$$

$$T = \max_i \frac{|\tau_i| + k_i q_i}{r_i} \qquad (18)$$

where $d$ is the tendon excursion, $\mathbf{F}$ the fingertip force and $T$ the tendon tension, a conservative estimate limited by the weakest joint. The spool and motor torques follow with spool radius $r_s = 6$ mm, tendon efficiency $\eta_t = 0.8$, gear ratio $N = 100$ and gear efficiency $\eta_g = 0.7$:

$$\tau_{spool} = \frac{r_s\, T_{total}}{\eta_t}, \qquad \tau_{motor} = \frac{\tau_{spool}}{N\,\eta_g} \qquad (19)$$

| Finger | Tension $T$ for 5 N fingertip force | Excursion | Joint torques MCP / PIP / DIP |
|---|---|---|---|
| Index | 34.2 N | 12.5 mm | 254 / 196 / 100 N·mm |
| Middle | 35.6 N | 15.3 mm | 144 / 200 / 110 N·mm |
| Ring | 35.4 N | 13.4 mm | 222 / 202 / 105 N·mm |
| Little | 43.1 N | 8.6 mm | 331 / 184 / 90 N·mm |

All four fingers together need about 148 N of tendon tension, a spool torque of 1.11 N·m and 2.55 rad of spool rotation. These are requirements for a future motor selection, not a component choice.

## 10. Common spatial patterns (Case 2, multichannel EEG)

A single EEG channel cannot separate movement intentions. For two classes with average covariance matrices $C_1$ and $C_2$, CSP [[22]](REFERENCES.md#ref-22), [[26]](REFERENCES.md#ref-26) solves

$$C_1\, w = \lambda\,(C_1 + C_2)\, w$$

and uses the log-normalised variances of the first and last filtered components as features of a linear classifier. A synthetic demonstration gives a two-class accuracy of 0.59 with one channel and 0.89, 0.95, 1.00, 1.00 with CSP on 2, 4, 6 and 8 channels. These numbers come from synthetic data and are not a performance estimate for real users.

A hybrid EEG and EMG scheme is proposed for a real prosthesis [[33]](REFERENCES.md#ref-33), [[34]](REFERENCES.md#ref-34):

$$u = w\,u_{EMG} + (1 - w)\,u_{EEG}$$

with a quality-dependent weight $w$ and the supervisor remaining the last layer (E-STOP, watchdog, force ceiling). This scheme has not been implemented or tested.

## 11. Musculoskeletal estimate (OpenSim)

OpenSim [[19]](REFERENCES.md#ref-19), [[30]](REFERENCES.md#ref-30) with a Thelen-type muscle model [[31]](REFERENCES.md#ref-31), [[18]](REFERENCES.md#ref-18) is used to estimate the muscle force behind a fingertip force. Under the stated assumptions a 5 N pinch requires about 20 N from flexor digitorum profundus and 34 N from flexor pollicis longus. The models are planar and simplified (one muscle per direction, no pulleys), so the values indicate orders of magnitude.
