#!/usr/bin/env python3
"""Case 2 (amputee, concept) - mathematical model of the tendon-driven prosthetic hand.
Planar finger: three phalanges (MCP, PIP, DIP), ONE tendon per finger (under-actuated), moment arms r_i, return springs k_i.
All numbers marked ASSUMED are design assumptions of this concept (nothing was built or measured).

 forward kinematics  p(q) = sum_i  L_i [cos(sum_{j<=i} q_j), sin(...)]
 Jacobian            J(q) (2x3),  tip force F -> joint torques  tau = J^T F
 tendon              excursion  d = sum r_i q_i ;  tension T balances  r_i T = tau_i + k_i q_i
 spool / motor       tau_spool = r_s * T_total ;  motor torque = tau_spool / (N eta)
 closure             s in [0,1]: q_i = s * q_i,grasp   (angles from the OpenSim hand posture)
Run:  python prosthesis_model.py      -> 11_Results/07_Case2/*.png and 06_OpenSim-style json in 11_Results/07_Case2/case2_model.json
"""
import json, sys
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
ROOT = HERE.parent.parent; OUT = ROOT / "11_Results" / "07_Case2"; OUT.mkdir(parents=True, exist_ok=True)

# ---- geometry [m] (same phalanx lengths as build_prosthesis.py) and grasp posture [deg] (OpenSim power grasp)
LEN = {"idx": (0.045, 0.025, 0.020), "mid": (0.050, 0.030, 0.022), "rng": (0.045, 0.028, 0.021), "lit": (0.036, 0.020, 0.018)}
GRASP = {"idx": (38, 35, 40), "mid": (39, 50, 53), "rng": (38, 39, 46), "lit": (38, 15, 20)}
R_ARM = np.array([0.008, 0.006, 0.005])        # ASSUMED tendon moment arms MCP/PIP/DIP [m]
K_RET = np.array([0.020, 0.015, 0.010])        # ASSUMED return-spring stiffness [N.m/rad]
R_SPOOL = 0.006                                # ASSUMED spool radius [m]
ETA_TENDON = 0.80                              # ASSUMED tendon/pulley efficiency
K_CONTACT = 80000.0                            # ASSUMED total (4 fingers x 20 N/mm) fingertip+pad+tendon stiffness after contact [N/m]
F_TIP_REQ = 5.0                                # requirement: 5 N per fingertip (like the pinch force used in the report)
N_GEAR, ETA_GEAR = 100.0, 0.70                 # ASSUMED, same class as Case 1

def fk(L, q):
    a = np.cumsum(q); x = np.cumsum(np.array(L) * np.cos(a)); y = np.cumsum(np.array(L) * np.sin(a)); return np.stack([x, y], 1)
def jac(L, q):
    a = np.cumsum(q); J = np.zeros((2, 3))
    for i in range(3):
        for j in range(i, 3):
            J[0, i] -= L[j] * np.sin(a[j]); J[1, i] += L[j] * np.cos(a[j])
    return J
def q_of(f, s): return np.radians(GRASP[f]) * s
def tendon_excursion(f, s): return float(R_ARM @ q_of(f, s))
def tip_force_dir(L, q):
    a = np.sum(q); return np.array([-np.sin(a), np.cos(a)])      # normal to the distal link (pad force direction)
def tension_for_tip_force(f, s, F):
    """tendon tension needed so that a fingertip normal force F is produced; limited by the weakest joint (conservative)."""
    L, q = LEN[f], q_of(f, s); tau = jac(L, q).T @ (F * tip_force_dir(L, q))
    return float(np.max((np.abs(tau) + K_RET * q) / R_ARM)), tau
def tip_force_for_tension(f, s, T):
    L, q = LEN[f], q_of(f, s); u = jac(L, q).T @ tip_force_dir(L, q)
    lim = (R_ARM * T - K_RET * q) / np.maximum(np.abs(u), 1e-9); return float(max(0.0, np.min(lim)))

def summary():
    out = {"fingers": {}}; Ttot = 0.0
    for f in LEN:
        T, tau = tension_for_tip_force(f, 1.0, F_TIP_REQ); d = tendon_excursion(f, 1.0)
        out["fingers"][f] = dict(tension_N=T, joint_torque_Nmm=list((tau * 1e3).round(1)), excursion_mm=d * 1e3,
                                 tip_xy_mm=list((fk(LEN[f], q_of(f, 1.0))[-1] * 1e3).round(1)))
        Ttot += T
    d_full = max(v["excursion_mm"] for v in out["fingers"].values()) / 1e3
    out["T_total_N"] = Ttot; out["excursion_full_mm"] = d_full * 1e3
    tau_spool = R_SPOOL * Ttot / ETA_TENDON; out["spool_torque_Nm"] = tau_spool
    out["motor_torque_Nm"] = tau_spool / (N_GEAR * ETA_GEAR); out["spool_angle_full_rad"] = d_full / R_SPOOL
    out["close_time_target_s"] = 1.5; out["spool_speed_rad_s"] = out["spool_angle_full_rad"] / 1.5
    out["motor_speed_rpm"] = out["spool_speed_rad_s"] * N_GEAR * 60 / (2 * np.pi)
    out["mech_power_W"] = tau_spool * out["spool_speed_rad_s"]
    return out

def plant_params(sm):
    """Map the hand onto the Case-1 plant class: q := spool angle, 'force' := total tendon tension [N], arm := spool radius."""
    from eegbio.actuator import GripperParams
    s_c = 0.80                                           # ASSUMED: fingertips touch a 40 mm object at 80 % of the posture
    qs_full = sm["spool_angle_full_rad"]; Jm_spool = 2e-7
    # free closing: tension 4*sum(k_i q_i / r_i) at s=1 -> torque on the spool, linearised against the spool angle
    T_free1 = 4 * float(np.mean([np.sum(K_RET * q_of(f, 1.0) / R_ARM) for f in LEN]))
    p = GripperParams(N=N_GEAR, eta=ETA_GEAR * ETA_TENDON, J_load=Jm_spool, b_load=2e-4,
                      k_spring=R_SPOOL * T_free1 / qs_full, tau_coulomb=0.004, arm=R_SPOOL,
                      q_max=1.15 * qs_full, q_obj=s_c * qs_full, k_obj=K_CONTACT * R_SPOOL ** 2, c_obj=0.002,
                      Kt=0.03, R=2.2, L=1.0e-3, Jm=2.0e-6, I_max=1.0)     # ASSUMED larger motor class than Case 1 (Kt 30 mN.m/A, 1 A limit)
    return p, s_c, qs_full

def run_scenario(name="182556"):
    from run_closed_loop_demo import run
    from eegbio.simulation import simulate, load_gains
    from eegbio.controller import SupervisorCfg
    sm = summary(); p, s_c, qs = plant_params(sm); rec, dec, sim1 = run(name)
    # the supervisor commands closure q_grasp (spool rad); ceiling expressed as total tendon tension [N]
    T_ceiling = 1.15 * sm["T_total_N"]
    q_grasp = (s_c + sm["T_total_N"] / K_CONTACT / (sm["excursion_full_mm"] / 1e3)) * qs      # command just beyond first contact -> required tension
    cfg = SupervisorCfg(q_grasp=q_grasp, f_limit=T_ceiling)
    g = load_gains(); sim = simulate(dec, (dec[-1].t + 1.0), g, params=p, sup_cfg=cfg)
    return sm, p, s_c, qs, sim1, sim, T_ceiling

def main():
    sm = summary(); p, s_c, qs = plant_params(sm)
    print(json.dumps({k: v for k, v in sm.items() if k != "fingers"}, indent=1)); print("F_max tendon [N] =", round(p.F_max, 1))
    sm2, p, s_c, qs, sim1, sim, Tc = run_scenario()
    # ---------- figure 1: finger kinematics, tendon excursion and force requirement
    fig, ax = plt.subplots(1, 3, figsize=(17, 5))
    for f, c in zip(LEN, ("#2563eb", "#16a34a", "#f59e0b", "#dc2626")):
        for s in (0, .5, 1.0):
            P = np.vstack([[0, 0], fk(LEN[f], q_of(f, s))]) * 1e3; ax[0].plot(P[:, 1] * 0 + P[:, 0], P[:, 1], "-o", color=c, alpha=.25 + .75 * s, ms=3, label=f if s == 1 else None)
    ax[0].set_aspect("equal"); ax[0].set_title("Planar finger poses (s = 0, 0.5, 1)"); ax[0].set_xlabel("x [mm]"); ax[0].set_ylabel("y [mm]"); ax[0].legend(fontsize=8); ax[0].grid(alpha=.3)
    ss = np.linspace(0, 1, 60)
    for f, c in zip(LEN, ("#2563eb", "#16a34a", "#f59e0b", "#dc2626")): ax[1].plot(ss, [tendon_excursion(f, s) * 1e3 for s in ss], color=c, label=f)
    ax[1].set_title("Tendon excursion d = sum r_i q_i"); ax[1].set_xlabel("closure s"); ax[1].set_ylabel("d [mm]"); ax[1].legend(); ax[1].grid(alpha=.3)
    for f, c in zip(LEN, ("#2563eb", "#16a34a", "#f59e0b", "#dc2626")): ax[2].plot(ss, [tension_for_tip_force(f, s, F_TIP_REQ)[0] for s in ss], color=c, label=f)
    ax[2].set_title(f"Tendon tension needed for {F_TIP_REQ:.0f} N at the fingertip"); ax[2].set_xlabel("closure s"); ax[2].set_ylabel("T [N]"); ax[2].legend(); ax[2].grid(alpha=.3)
    fig.suptitle("Case 2: finger kinematics and tendon statics (assumed moment arms 8/6/5 mm)", weight="bold"); fig.tight_layout(); fig.savefig(OUT / "01_finger_kinematics_statics.png", dpi=130); plt.close(fig)
    # ---------- figure 2: closed loop on the real recording with the Case-2 plant
    t = sim["t"]; s = sim["q"] / qs; F_tip = np.array([tip_force_for_tension("idx", min(max(si, 0), 1), Tt / 4) for si, Tt in zip(s, sim["force"])])
    fig, ax = plt.subplots(4, 1, figsize=(12, 10), sharex=True)
    ax[0].plot(sim1["t"], sim1["state"], ".", ms=2, color="#6b7280"); ax[0].set_yticks([0, 1, 2]); ax[0].set_yticklabels(["Relaxed", "Focused", "Sleepy"]); ax[0].set_ylabel("EEG state")
    ax[1].plot(t, sim["target"] / qs, "k--", label="supervisor target"); ax[1].plot(t, s, color="#2563eb", label="closure s"); ax[1].axhline(s_c, color="#9ca3af", ls=":", label="first contact (assumed)"); ax[1].legend(fontsize=8); ax[1].set_ylabel("closure s")
    ax[2].plot(t, sim["force"], color="#dc2626", label="total tendon tension"); ax[2].plot(t, F_tip * 4, color="#7c3aed", lw=1, label="4 x fingertip force (index estimate)"); ax[2].axhline(Tc, color="#9ca3af", ls=":", label="software ceiling"); ax[2].legend(fontsize=8); ax[2].set_ylabel("[N]")
    ax[3].plot(t, sim["i"], color="#059669"); ax[3].set_ylabel("motor current [A]"); ax[3].set_xlabel("time [s]")
    for a in ax: a.grid(alpha=.3)
    fig.suptitle("Case 2 closed loop: real EEG recording 182556 -> state -> supervisor -> PID -> tendon-driven hand (simulation)", weight="bold"); fig.tight_layout(); fig.savefig(OUT / "02_case2_closed_loop.png", dpi=130); plt.close(fig)
    res = dict(summary=sm, F_max_tension_N=p.F_max, ceiling_tension_N=Tc, spool_angle_full_rad=qs, s_contact=s_c,
               peak_tension_N=float(sim["force"].max()), peak_current_A=float(np.abs(sim["i"]).max()), peak_s=float(s.max()),
               fingertip_force_index_peak_N=float(F_tip.max()),
               assumptions=dict(R_ARM_mm=(R_ARM * 1e3).tolist(), K_RET=K_RET.tolist(), R_SPOOL_mm=R_SPOOL * 1e3, ETA_TENDON=ETA_TENDON, K_CONTACT=K_CONTACT, N=N_GEAR, eta=ETA_GEAR, F_TIP_REQ=F_TIP_REQ))
    json.dump(res, open(OUT / "case2_model.json", "w"), indent=1, default=float); print(json.dumps({k: v for k, v in res.items() if k not in ("summary", "assumptions")}, indent=1))

if __name__ == "__main__":
    main()
