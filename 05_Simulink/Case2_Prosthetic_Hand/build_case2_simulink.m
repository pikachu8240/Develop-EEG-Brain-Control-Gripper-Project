function mdl = build_case2_simulink()
%BUILD_CASE2_SIMULINK  Builds and runs the Simulink model of Case 2, the prosthetic hand (5 actuators).
%
%   mdl = build_case2_simulink creates case2_hand_model.slx in this folder, simulates 10 s and shows the scopes.
%   Command: close from 1 s to 6 s, then open (the output of the EEG classifier or of the EMG threshold).
%   Loop per actuator: speed-limited reference -> PID -> +/-12 V -> actuator (first-order speed) -> load.
%   Parameters and equations are those of 04_MATLAB. Requires Simulink (no toolbox).
%   NOT YET RUN IN SIMULINK: this project had no MATLAB licence available. Compare with 04_MATLAB.
p.stroke = 20*ones(1,5); p.Vmax = 12; p.v0 = 15; p.F0 = (30*15/(15-8))*ones(1,5);                 % linear actuators
p.G = [1.95 1.70 1.95 2.40 5.39]; p.sobj = [5.67 7.80 5.67 4.32 6.93]; p.s1 = p.sobj + 4.0;        % fingers (CAD)
p.kc = 2.0; p.fr = 3.0; p.v_ref = 20./p.G; p.kp = 8; p.ki = 2; p.kd = 0.05; p.tau = 0.04;
here = fileparts(mfilename('fullpath')); mdl = 'case2_hand_model';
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
% load (virtual work): rod force = fingertip force x G, plus the friction of the linkage
add('Math Operations/Bias', 'Past contact', [950 260 1000 290], 'Bias', '-sobj');
add('Discontinuities/Saturation', 'Contact only', [890 260 930 290], 'UpperLimit', 'inf', 'LowerLimit', '0');
add('Math Operations/Gain', 'Fingertip force', [820 260 870 290], 'Gain', 'kc*G', 'Multiplication', 'Element-wise(K.*u)');
add('Math Operations/Gain', 'Times G', [760 260 800 290], 'Gain', 'G', 'Multiplication', 'Element-wise(K.*u)');
add('Discontinuities/Saturation', 'Force limit', [720 260 750 290], 'UpperLimit', '45', 'LowerLimit', '0');
add('Math Operations/Bias', 'Friction', [700 230 750 260], 'Bias', 'fr');
wire('Position/1', 'Past contact/1'); wire('Past contact/1', 'Contact only/1'); wire('Contact only/1', 'Fingertip force/1'); wire('Fingertip force/1', 'Times G/1');
wire('Times G/1', 'Force limit/1'); wire('Force limit/1', 'Friction/1'); wire('Friction/1', 'Speed lost by load/1'); wire('Fingertip force/1', 'Force [N]/1');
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
