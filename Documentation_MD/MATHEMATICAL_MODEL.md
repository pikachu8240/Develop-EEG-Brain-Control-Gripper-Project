# Mathematical model

This page collects the equations behind the project. They are implemented in Python ([`08_GUI/software/eegbio`](../08_GUI/software/eegbio)), in MATLAB ([`04_MATLAB`](../04_MATLAB)) and in the programs of the boards ([`Codes`](../Codes)). Python and MATLAB give the same results within 0.1 s and 0.1 N. The equations of the [technical report](../12_Report/Technical_Report/Technical_Report.pdf) are the same and are explained there with worked examples. Back to the [README](../README.md).

## 1. EEG: from the signal to a state

The EEG is cut into windows of 3 s that advance by 1 s. A quality gate rejects flat, saturated or motion-dominated windows. Each accepted window gives 13 scale-free features: relative band powers (delta, theta, alpha, beta, with Welch's method [[44]](REFERENCES.md#ref-44)), the engagement index [[41]](REFERENCES.md#ref-41)

$$E = \frac{P_\beta}{P_\alpha + P_\theta} \qquad (1)$$

the Hjorth parameters [[45]](REFERENCES.md#ref-45), the zero-crossing rate and the kurtosis. A Random Forest [[46]](REFERENCES.md#ref-46) (Python) or a nearest-centroid classifier (MATLAB, boards) assigns *Focused*, *Relaxed* or *Sleepy*. A state is accepted after three equal windows with a confidence of at least 0.5.

## 2. EMG: from the envelope to a command (simulated)

The envelope $y$ is normalised with the level at rest and at maximum contraction:

$$u = \frac{y - y_{rest}}{y_{MVC} - y_{rest}} \qquad (2)$$

The hand closes when $u > 0.20$ for 0.25 s and opens when $u < 0.12$ for 0.25 s. While the hand is closed, the level of the contraction scales the force limit:

$$\ell = \min\left(\max\left(\frac{u - 0.10}{0.70},\ 0.2\right),\ 1\right), \qquad N_{lim} = \ell\, N_{max} \qquad (3)$$

## 3. Fusion and supervisor

$$u_f = w\, u_{EMG} + (1 - w)\, u_{EEG}, \qquad w = 0.6 \qquad (4)$$

Here $u_{EEG}$ is 1 in the state *Focused* and 0 otherwise. The muscle starts the grasp; the grasp ends when $u_f < 0.12$. Combining both signals in this way follows the idea of [[14]](REFERENCES.md#ref-14). The weight was not optimised with data.

| Priority | Condition | Command |
|---|---|---|
| 1 | E-STOP | open |
| 2 | A signal in use is lost | open |
| 3 | No data for 2.5 s (watchdog) | open |
| 4 | Sleepy | open |
| 5 | The selected source asks for a grasp | close, up to the force limit |
| 6 | Otherwise | open |

## 4. Position control with a force limit

Every actuator has its own PID controller [[48]](REFERENCES.md#ref-48) with the derivative on the filtered measurement and anti-windup:

$$V = K_p\, e + K_i \int e\,dt - K_d\,\frac{dy}{dt}, \qquad |V| \le 12\ \text{V} \qquad (5)$$

Every $T$ = 5 ms the reference $r$ moves towards the goal $g$ by at most the allowed speed, $v_{ref}$ before and $v_{touch}$ after the contact:

$$r_k = r_{k-1} + \mathrm{clip}\left(g_k - r_{k-1},\ -v_{ref}T,\ v_{max}T\right)$$

| Situation | Goal $g$ |
|---|---|
| Command *open* | $s_{open}$ |
| Command *close*, $N \le 0.95\,N_{lim}$ | $s_{closed}$ |
| $0.95\,N_{lim} < N \le 1.05\,N_{lim}$ | the present position $s$ |
| $N > 1.05\,N_{lim}$ | $s - 0.2$ mm |

At the first contact, the reference is set back to the measured position. This removes the lag of the actuator, which would otherwise press the finger into the object.

**ESP32 circuit.** Motor current limit, battery divider, position and force sensor:

$$I_{max} = \frac{64\ \text{kV}}{R_{LIM}}, \qquad V_{ADC} = \frac{10}{57}\,V_B, \qquad V_{pos} = 3.3\ \text{V}\cdot\frac{1.2 + 10x}{15.1}, \qquad N = c\left(\frac{1}{3.3\ \text{k}\Omega}\cdot\frac{V}{3.3\ \text{V} - V} - \frac{1}{33\ \text{k}\Omega}\right)$$

## 5. Linear actuator

With travel $s$, speed $v$ and load $F$:

$$\tau\,\frac{dv}{dt} = v_0\,\frac{V}{V_{max}} - \frac{v_0}{F_0}\,F - v, \qquad \frac{ds}{dt} = v \qquad (6)$$

| Parameter | Case 1: exoskeleton | Case 2: prosthetic hand |
|---|---|---|
| $K_p$ [V/mm], $K_i$ [V/(mm s)], $K_d$ [V s/mm] | 6.0, 1.5, 0.05 | 8.0, 2.0, 0.05 |
| No-load speed $v_0$ at 12 V | 10.7 mm/s (M6 × 1 screw) [[15]](REFERENCES.md#ref-15) | 15 mm/s (assumed type) [[50]](REFERENCES.md#ref-50) |
| Stall force $F_0$ at 12 V | 81.9 N (measured by the HERO authors) | 64 N; 45 N maximum lifting force |
| Time constant $\tau$ (assumed) | 0.05 s | 0.04 s |
| Reference speed before / after contact | 9.0 / 4.0 mm/s at the cable | 20 / 2.6 mm/s at the fingertip, converted to the rod |
| Stroke | 50, 60, 40 mm | 20 mm |
| Fingertip force limit $N_{max}$ | 3 N | 7 N |

## 6. Case 1: exoskeleton with Bowden cables

The total flexion $q$ of the three finger joints is proportional to the cable travel. A full stroke is assumed to bend a finger by 260° (90° MCP, 100° PIP, 70° DIP) and the thumb by 150°:

$$q = \frac{s}{r}, \qquad r = \frac{\text{stroke}}{q_{max}} \qquad (7)$$

The hand resists like a spring with stiffness $k$ (0.25 N·m at 90° of MCP flexion), scaled by $\kappa$ (0.5 in the simulations). After the contact at $q_c$, the object adds a torque with stiffness $k_c$. With the finger length $L$ = 60 mm, the fingertip force is

$$N = \frac{2\,k_c\,(q - q_c)}{L} \qquad (8)$$

and the actuator force for $n$ fingers, including the friction of the cable over a bend of 180°, is

$$F = \frac{n}{\eta}\cdot\frac{\kappa\, k\, q_{MCP} + N L}{r}, \qquad \eta = e^{-\mu\theta} = e^{-0.150\,\pi} = 0.62 \qquad (9)$$

Only 62 % of the actuator force arrives at the glove. At the full design stiffness, free closing needs 73 N of the available 81.9 N.

## 7. Case 2: prosthetic finger with linkages

For a rod extension $s$, every pin position follows from the intersection of two circles, from the actuator to the fingertip. The transmission ratio $G$ is the fingertip speed divided by the rod speed. Virtual work gives the relation between the forces:

$$N = k_c\, G\,(s - s_c), \qquad F = N\,G + F_{friction}, \qquad G = \frac{dx}{ds} \qquad (10)$$

| Contact with a 40 mm cylinder | Index | Middle | Ring | Little | Thumb |
|---|---|---|---|---|---|
| Rod extension $s_c$ [mm] | 5.67 | 7.80 | 5.67 | 4.32 | 6.93 |
| Ratio $G$ [mm/mm] | 1.95 | 1.70 | 1.95 | 2.40 | 5.39 |
| Highest contact force at 45 N rod force [N] | 23.1 | 26.5 | 23.1 | 18.8 | 8.3 |

The thumb limits the grip; the limit of 7 N per fingertip was chosen for this reason.

## 8. More EEG electrodes: common spatial patterns

One channel cannot separate movement intentions. For two classes with the average covariance matrices $C_1$ and $C_2$, the spatial filters $w$ [[58]](REFERENCES.md#ref-58) [[59]](REFERENCES.md#ref-59) solve

$$C_1\, w = \lambda\,(C_1 + C_2)\, w \qquad (11)$$

With **synthetic** motor-imagery signals this gave 80, 98 and 100 % correct decisions for one, four and eight channels.

## 9. Musculoskeletal models (OpenSim)

OpenSim [[54]](REFERENCES.md#ref-54) [[55]](REFERENCES.md#ref-55) computes the muscle forces with the Millard muscle model [[56]](REFERENCES.md#ref-56). For a muscle with the activation $a$, the maximum isometric force $F_{iso}$, the active and passive force-length curves $f_L$ and $f_P$, the force-velocity curve $f_V$ and the pennation angle $\alpha$:

$$F_m = F_{iso}\left(a\, f_L(\tilde l)\, f_V(\tilde v) + f_P(\tilde l)\right)\cos\alpha \qquad (12)$$

Static optimisation finds the activations that hold a posture with the joint torques $\tau_j$ and the moment arms $r_{jm}$:

$$\min \sum_m a_m^2 \quad \text{subject to} \quad \sum_m r_{jm}\,F_m(a_m) = \tau_j \qquad (13)$$

Muscle strengths are rounded from [[57]](REFERENCES.md#ref-57). The models are simplified and were not validated against a person.
