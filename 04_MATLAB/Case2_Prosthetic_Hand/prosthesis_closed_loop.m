function out = prosthesis_closed_loop(s_goal)
% Closed loop (scripted EEG command: close at 2 s, open at 12 s) of the tendon-driven hand: PID on spool angle + DC motor + spool + contact.
%   L di/dt = V - R i - Kt w ;  J dw/dt = Kt i - b w - tau_load/(N eta) ;  q = theta/N (spool angle)
%   tau_load = rs*(T_free(q) + Kc*rs*max(q - q_c,0)) + Coulomb ;  total tendon tension T = tau_load_contact/rs
P = prosthesis_params(); K = prosthesis_kinematics();
if nargin < 1, s_goal = P.s_contact + K.T_total/P.Kc/(K.excursion_mm*1e-3); end
qs = K.spool_angle; qc = P.s_contact*qs; qg = s_goal*qs; T1 = 0;
for f = 1:4, T1 = T1 + sum(P.k.*(P.grasp(f,:)*pi/180)./P.r); end
Tfree = @(q) T1*min(max(q/qs,0),1);
dt = 1e-4; ctl = 10; t_end = 16; n = round(t_end/dt); eta = P.eta_g*P.eta_t;
Kp = 10.812; Ki = 2.188; Kd = 0.001; I = 0; th = 0; w = 0; i = 0; r = 0; yprev = 0; V = 0; dflt = 0;
log = zeros(n/ctl, 5); m = 0;
for k = 1:n
  t = (k-1)*dt; tgt = 0; if t >= 2 && t < 12, tgt = qg; end
  r = r + max(min(tgt - r, 1.5*dt), -1.5*dt);                 % rate limiter 1.5 rad/s (same as Case 1)
  q = th/P.N; qd = w/P.N;
  if mod(k-1,ctl) == 0                                       % 1 kHz controller
    e = r - q; dflt = dflt + 0.05*((q-yprev)/(ctl*dt) - dflt); yprev = q;
    if abs(e) < 0.1, I = min(max(I + ctl*dt*Ki*e, -2), 2); end
    V = min(max(Kp*e + I - Kd*dflt, -P.Vmax), P.Vmax);
  end
  lo = P.Kt*w - P.R*P.Imax; hi = P.Kt*w + P.R*P.Imax; Vc = min(max(V, lo), hi);   % current-limiting driver
  Tc = 0; if q > qc, Tc = P.Kc*P.rs*(q - qc); end
  tau_load = P.rs*(Tfree(q) + Tc) + 0.004*tanh(qd/0.02);
  di = (Vc - P.R*i - P.Kt*w)/P.L_m; dw = (P.Kt*i - P.bm*w - tau_load/(P.N*eta))/(P.Jm + 2e-7/P.N^2);
  i = i + dt*di; w = w + dt*dw; th = th + dt*w;
  if mod(k-1,ctl) == 0, m = m + 1; log(m,:) = [t q/qs Tc i tgt/qs]; end
end
out.t = log(1:m,1); out.s = log(1:m,2); out.T = log(1:m,3); out.i = log(1:m,4); out.target = log(1:m,5);
out.peak_T = max(out.T); out.peak_i = max(abs(out.i)); out.s_goal = s_goal; out.T_analytic = P.Kc*P.rs*(qg-qc);
end
