function out = gripper_kinematics()
%GRIPPER_KINEMATICS  Forward/inverse kinematics, lever arm and statics of the gripper + planar finger.
%  Same equations as 07_Software_Python/kinematics_equations.py (checked against it in the report).
%  Geometry is read from the CAD parameter file, so CAD, MATLAB and Python share the numbers.
here = fileparts(mfilename('fullpath'));
cad  = jsondecode(fileread(fullfile(here,'..','..','03_CAD_SolidWorks','cad_parameters.json')));
dp = cad.design_parameters_mm; yp = dp.pivot_half; L = dp.jaw_len; th0 = dp.theta0;
b = cad.contact.pad_face_offset_mm; r = dp.obj_r; xc = cad.contact.object_distance_xc_mm; p = gripper_params();

theta = @(q) th0 - q/2;                                   % jaw direction (upper jaw), rad
tip   = @(q) [L*cos(theta(q)); yp + L*sin(theta(q))];     % FORWARD kinematics of the jaw tip [mm]
gap   = @(q,u) 2*(yp + u*sin(theta(q)) - b./cos(theta(q)));% pad gap at distance u along the jaw [mm]
lever = @(q) xc*cos(theta(q)) - yp*sin(theta(q));         % lever arm pivot -> contact [mm]
R = hypot(xc, yp); psi = atan2(yp, xc);
ikq   = @(D) 2*(th0 - (asin((b + D/2)/R) - psi));         % INVERSE kinematics (closed form): object diameter -> q

qc = ikq(40);
Fcap = p.N*p.eta*p.Kt*p.I_max/(lever(qc)/1000);           % statics: F = N eta Kt i / lever
% forward / backward motion: q from 0 to qc (closing) and back (opening), minimum-jerk profile
t = linspace(0,1,101); s = 10*t.^3 - 15*t.^4 + 6*t.^5; qt = qc*s;
gaps = arrayfun(@(q) gap(q, dp.pad_u1), qt); tips = cell2mat(arrayfun(@(q) tip(q), qt, 'UniformOutput', false));
% planar finger: 3 links, DIP = 2/3 PIP
LF = [45 25 20]; fk = @(t1,t2) cumsum(LF.*[cos(t1), cos(t1+t2), cos(t1+t2+2/3*t2)]);
fy = @(t1,t2) cumsum(LF.*[sin(t1), sin(t1+t2), sin(t1+t2+2/3*t2)]);
xe = fk(0.8,1.1); ye = fy(0.8,1.1);

out.q_contact_40mm = qc; out.gap_open_mm = gap(0, dp.pad_u1); out.gap_closed_mm = gap(p.q_max, dp.pad_u1);
out.lever_at_contact_mm = lever(qc); out.F_cap_N = Fcap; out.tip_open = tip(0)'; out.tip_closed = tip(p.q_max)';
out.finger_tip_mm = [xe(end) ye(end)];
fprintf('q(40 mm object) = %.4f rad | lever = %.2f mm | F_cap = %.2f N | gap open/closed = %.1f / %.1f mm\n', qc, lever(qc), Fcap, out.gap_open_mm, out.gap_closed_mm);
fprintf('finger tip (MCP 46 deg, PIP 63 deg) = (%.1f, %.1f) mm\n', xe(end), ye(end));
if exist('OCTAVE_VERSION','builtin') == 0 || true
  try
    f = figure('Visible','off'); subplot(1,2,1); plot(t, gaps); xlabel('normalized time'); ylabel('pad gap [mm]'); title('closing motion');
    subplot(1,2,2); plot(tips(1,:), tips(2,:)); axis equal; title('jaw-tip path'); print(f, fullfile(here,'results','gripper_kinematics_matlab.png'), '-dpng'); close(f);
  catch, end
end
end
