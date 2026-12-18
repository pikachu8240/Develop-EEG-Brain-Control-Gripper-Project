function out = prosthesis_kinematics()
% Forward kinematics, Jacobian, tendon excursion and statics (sizing) of the Case-2 hand.  Equations:
%   p(q) = sum_i L_i [cos(a_i); sin(a_i)],  a_i = q_1+..+q_i        J = dp/dq (2x3)
%   tau = J' * F  (F = fingertip normal force)                       r_i T = tau_i + k_i q_i  -> T = max_i (|tau_i| + k_i q_i)/r_i
%   d = sum r_i q_i (tendon excursion)       tau_spool = rs*T_tot/eta_t      tau_motor = tau_spool/(N*eta_g)
P = prosthesis_params(); Ttot = 0; dmax = 0;
for f = 1:4
  q = deg2rad(P.grasp(f,:)); L = P.L(f,:); a = cumsum(q);
  J = zeros(2,3);
  for i = 1:3, for j = i:3, J(1,i) = J(1,i) - L(j)*sin(a(j)); J(2,i) = J(2,i) + L(j)*cos(a(j)); end, end
  n = [-sin(a(3)); cos(a(3))]; tau = (J' * (P.Ftip*n))';
  T = max((abs(tau) + P.k.*q) ./ P.r); d = sum(P.r.*q);
  tip = [sum(L.*cos(a)) sum(L.*sin(a))];
  out.finger(f).name = P.names{f}; out.finger(f).T = T; out.finger(f).d_mm = d*1e3; out.finger(f).tau_Nmm = tau*1e3; out.finger(f).tip_mm = tip*1e3;
  Ttot = Ttot + T; dmax = max(dmax, d);
end
out.T_total = Ttot; out.excursion_mm = dmax*1e3; out.spool_torque = P.rs*Ttot/P.eta_t; out.motor_torque = out.spool_torque/(P.N*P.eta_g);
out.spool_angle = dmax/P.rs; out.spool_speed = out.spool_angle/1.5; out.motor_rpm = out.spool_speed*P.N*60/(2*pi);
out.power_W = out.spool_torque*out.spool_speed;
end
function r = deg2rad(d), r = d*pi/180; end
