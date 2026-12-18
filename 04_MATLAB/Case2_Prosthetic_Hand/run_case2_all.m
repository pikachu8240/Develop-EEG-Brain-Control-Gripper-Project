% Runs the Case-2 MATLAB/Octave checks (no toolboxes).  Values should match 07_Software_Python/prosthesis_model.py
K = prosthesis_kinematics();
fprintf('T_total = %.1f N | excursion = %.2f mm | spool torque = %.3f N.m | motor torque = %.4f N.m | spool angle = %.3f rad\n', K.T_total, K.excursion_mm, K.spool_torque, K.motor_torque, K.spool_angle);
o = prosthesis_closed_loop();
fprintf('closed loop: peak tension %.1f N (analytic %.1f N), peak current %.2f A, final s = %.3f\n', o.peak_T, o.T_analytic, o.peak_i, o.s(find(o.t>11.9,1)));
r = csp_demo();
