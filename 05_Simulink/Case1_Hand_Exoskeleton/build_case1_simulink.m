function mdl = build_case1_simulink()
%BUILD_CASE1_SIMULINK  Builds and runs the Simulink model of Case 1, the HERO hand exoskeleton (3 actuators).
%
%   mdl = build_case1_simulink creates case1_hand_model.slx in this folder, simulates 10 s and shows the scopes.
%   Command: close from 1 s to 6 s, then open (the output of the EEG classifier or of the EMG threshold).
%   Loop per actuator: speed-limited reference -> PID -> +/-12 V -> actuator (first-order speed) -> load.
%   Parameters and equations are those of 04_MATLAB. Requires Simulink (no toolbox).
%   NOT YET RUN IN SIMULINK: this project had no MATLAB licence available. Compare with 04_MATLAB.
p.stroke = [50 60 40]; p.Vmax = 12; p.F0 = [81.9 81.9 81.9]; p.v0 = 320/60*1.0*(12/6);        % actuator
p.eta = exp(-0.150*pi); p.nf = [2 2 1]; p.r = p.stroke./([260 260 150]*pi/180);                    % Bowden cable, lever
p.share1 = 90/260; p.k = 0.25/(pi/2); p.tone = 0.5; p.kc = 0.10; p.Ltip = 60;                     % finger and object
p.sobj = 0.55*p.stroke; p.s1 = 0.92*p.stroke; p.v_ref = 9.0; p.kp = 6; p.ki = 1.5; p.kd = 0.05; p.tau = 0.05;
here = fileparts(mfilename('fullpath')); mdl = 'case1_hand_model';
if bdIsLoaded(mdl), close_system(mdl, 0); end
new_system(mdl); open_system(mdl);
set_param(mdl, 'Solver', 'ode4', 'FixedStep', '0.001', 'StopTime', '10');
ws = get_param(mdl, 'ModelWorkspace'); f = fieldnames(p); for k = 1:numel(f), ws.assignin(f{k}, p.(f{k})); end
add('Sources/Step', 'Close', [30 40 60 70], 'Time', '1', 'After', '1', 'SampleTime', '0');
add('Sources/Step', 'Open', [30 100 60 130], 'Time', '6', 'After', '1', 'SampleTime', '0');
add('Math Operations/Sum', 'Command', [90 60 110 100], 'Inputs', '+-');
add('Math Operations/Gain', 'Target', [140 65 190 95], 'Gain', 's1');
add('Discontinuities/Rate Limiter', 'Speed limit', [220 65 260 95], 'RisingSlewLimit', 'v_ref', 'FallingSlewLimit', '-v_ref');
add('Math Operations/Sum', 'Error', [290 70 310 90], 'Inputs', '+-');
add('Math Operations/Gain', 'Kp', [340 65 380 95], 'Gain', 'kp');
add('Continuous/Integrator', 'Integral', [340 120 380 150], 'LimitOutput', 'on', 'UpperSaturationLimit', 'Vmax/ki', 'LowerSaturationLimit', '-Vmax/ki');
add('Math Operations/Gain', 'Ki', [400 120 440 150], 'Gain', 'ki');
add('Math Operations/Gain', 'Kd', [400 170 440 200], 'Gain', 'kd');
add('Math Operations/Sum', 'PID', [470 70 490 130], 'Inputs', '++-');
add('Discontinuities/Saturation', 'Supply', [520 85 560 115], 'UpperLimit', 'Vmax', 'LowerLimit', '-Vmax');
add('Math Operations/Gain', 'Speed per volt', [590 85 640 115], 'Gain', 'v0/Vmax');
add('Math Operations/Gain', 'Speed lost by load', [590 160 640 190], 'Gain', 'v0./F0', 'Multiplication', 'Element-wise(K.*u)');
add('Math Operations/Sum', 'Loaded speed', [670 90 690 150], 'Inputs', '+-');
add('Discontinuities/Saturation', 'Not backwards', [710 105 750 135], 'UpperLimit', 'inf', 'LowerLimit', '0');
add('Signal Routing/Switch', 'Pushing', [790 80 830 160], 'Criteria', 'u2 > Threshold', 'Threshold', '0');
add('Math Operations/Sum', 'Speed error', [860 105 880 135], 'Inputs', '+-');
add('Math Operations/Gain', '1 over tau', [900 105 940 135], 'Gain', '1/tau');
add('Continuous/Integrator', 'Speed', [970 105 1000 135], 'InitialCondition', 'zeros(1,numel(s1))');
add('Continuous/Integrator', 'Position', [1040 105 1070 135], 'InitialCondition', 'zeros(1,numel(s1))', 'LimitOutput', 'on', 'UpperSaturationLimit', 'stroke', 'LowerSaturationLimit', '0');
% load: passive finger torque and contact torque -> cable force -> actuator force through the Bowden cable
add('Math Operations/Gain', 'Angle', [1040 200 1090 230], 'Gain', '1./r', 'Multiplication', 'Element-wise(K.*u)');
add('Math Operations/Bias', 'Past contact', [950 260 1000 290], 'Bias', '-sobj./r');
add('Discontinuities/Saturation', 'Contact only', [890 260 930 290], 'UpperLimit', 'inf', 'LowerLimit', '0');
add('Math Operations/Gain', 'Contact torque', [820 260 870 290], 'Gain', '2*kc');
add('Math Operations/Gain', 'Passive torque', [820 200 870 230], 'Gain', 'tone*k*share1');
add('Math Operations/Sum', 'Torque', [780 215 800 275], 'Inputs', '++');
add('Math Operations/Gain', 'Actuator force', [690 230 750 260], 'Gain', 'nf./(r*1e-3)/eta', 'Multiplication', 'Element-wise(K.*u)');
add('Math Operations/Gain', 'Fingertip force', [950 320 1010 350], 'Gain', '1/(Ltip*1e-3)');
wire('Position/1', 'Angle/1'); wire('Angle/1', 'Past contact/1'); wire('Past contact/1', 'Contact only/1'); wire('Contact only/1', 'Contact torque/1'); wire('Angle/1', 'Passive torque/1');
wire('Passive torque/1', 'Torque/1'); wire('Contact torque/1', 'Torque/2'); wire('Torque/1', 'Actuator force/1'); wire('Actuator force/1', 'Speed lost by load/1');
wire('Contact torque/1', 'Fingertip force/1'); wire('Fingertip force/1', 'Force [N]/1');
add('Sinks/Scope', 'Position [mm]', [1130 40 1170 80]); add('Sinks/Scope', 'Force [N]', [1130 260 1170 300]); add('Sinks/Scope', 'Voltage [V]', [590 20 630 60]);
wire('Close/1', 'Command/1'); wire('Open/1', 'Command/2'); wire('Command/1', 'Target/1'); wire('Target/1', 'Speed limit/1');
wire('Speed limit/1', 'Error/1'); wire('Position/1', 'Error/2'); wire('Error/1', 'Kp/1'); wire('Error/1', 'Integral/1'); wire('Integral/1', 'Ki/1');
wire('Speed/1', 'Kd/1'); wire('Kp/1', 'PID/1'); wire('Ki/1', 'PID/2'); wire('Kd/1', 'PID/3'); wire('PID/1', 'Supply/1');
wire('Supply/1', 'Speed per volt/1'); wire('Speed per volt/1', 'Loaded speed/1'); wire('Speed lost by load/1', 'Loaded speed/2'); wire('Loaded speed/1', 'Not backwards/1');
wire('Not backwards/1', 'Pushing/1'); wire('Supply/1', 'Pushing/2'); wire('Speed per volt/1', 'Pushing/3');
wire('Pushing/1', 'Speed error/1'); wire('Speed/1', 'Speed error/2'); wire('Speed error/1', '1 over tau/1'); wire('1 over tau/1', 'Speed/1'); wire('Speed/1', 'Position/1');
wire('Position/1', 'Position [mm]/1'); wire('Supply/1', 'Voltage [V]/1');
save_system(mdl, fullfile(here, [mdl '.slx'])); sim(mdl);
for s = {'Position [mm]', 'Force [N]', 'Voltage [V]'}, open_system([mdl '/' s{1}]); end

    function add(lib, name, pos, varargin)
        add_block(['simulink/' lib], [mdl '/' name], 'Position', pos, varargin{:});
    end
    function wire(a, b)
        add_line(mdl, a, b, 'autorouting', 'on');
    end
end
