function build_gripper_model(mdl)
%BUILD_GRIPPER_MODEL  Programmatically builds the Simulink model 'eeg_gripper.slx' (needs only core Simulink).
%  Chain:  EEG state -> target map -> rate limiter -> 1st-order smoother -> PID (clamping anti-windup)
%          -> current-limiting driver -> DC motor (L, R, Ke) -> gearbox N -> jaw + object contact -> q, force
%  Differences from the Python/MATLAB port (stated honestly): the PID block is the stock Simulink
%  PID Controller (derivative on error, clamping anti-windup, no integral-separation / integrator reset);
%  the supervisor (watchdog, E-stop, force ceiling) is NOT in this model: states are fed straight to the target map.
%  Mechanics are identical (same equations, same CAD numbers).
if nargin < 1, mdl = 'eeg_gripper'; end
gripper_workspace_params();
if bdIsLoaded(mdl), close_system(mdl,0); end
new_system(mdl); open_system(mdl);
set_param(mdl,'Solver','ode23tb','StopTime','26','MaxStep','1e-3','RelTol','1e-5');
A = @(type,name,pos,varargin) add_block(type,[mdl '/' name],'Position',pos,varargin{:});
L = @(a,b) add_line(mdl,a,b,'autorouting','on');

% ---------------- command path
A('simulink/Sources/From Workspace','EEG_state',[30 40 110 70],'VariableName','eeg_state_ts');
A('simulink/User-Defined Functions/Fcn','Target_map',[140 40 240 70],'Expr','q_grasp*(u(1)==1)');
A('simulink/Discontinuities/Rate Limiter','Rate_limit',[270 40 340 70],'RisingSlewLimit','1.5','FallingSlewLimit','-1.5');
A('simulink/Continuous/Transfer Fcn','Smoother',[370 40 450 70],'Numerator','1','Denominator','[0.08 1]');
A('simulink/Math Operations/Sum','Err',[490 45 510 65],'Inputs','+-');
A('simulink/Continuous/PID Controller','PID',[540 30 620 80],'P','Kp','I','Ki','D','Kd','N','50', ...
  'LimitOutput','on','UpperSaturationLimit','Vmax','LowerSaturationLimit','-Vmax','AntiWindupMode','clamping');
% ---------------- driver: current limiting  V in [Ke*w - R*Imax, Ke*w + R*Imax]
A('simulink/User-Defined Functions/Fcn','V_hi',[540 120 620 150],'Expr','Ke*u(1)+R*Imax');
A('simulink/User-Defined Functions/Fcn','V_lo',[540 160 620 190],'Expr','Ke*u(1)-R*Imax');
A('simulink/Discontinuities/Saturation Dynamic','Current_limit',[660 40 740 100]);
A('simulink/Discontinuities/Saturation','Supply_limit',[770 55 810 85],'UpperLimit','Vmax','LowerLimit','-Vmax');
% ---------------- electrical:  L di/dt = V - R i - Ke w
A('simulink/Math Operations/Sum','Sum_e',[850 55 870 95],'Inputs','+--');
A('simulink/Math Operations/Gain','invL',[890 60 930 90],'Gain','1/L');
A('simulink/Continuous/Integrator','Int_i',[950 60 990 90]);
A('simulink/Math Operations/Gain','R_gain',[900 130 940 160],'Gain','R','Orientation','left');
A('simulink/Math Operations/Gain','Ke_e',[900 175 940 205],'Gain','Ke','Orientation','left');
% ---------------- mechanical:  J_eq dw/dt = Kt i - b_eq w - tau_load/(N eta)
A('simulink/Math Operations/Gain','Kt_gain',[1020 60 1060 90],'Gain','Kt');
A('simulink/Math Operations/Sum','Sum_m',[1100 65 1120 105],'Inputs','+--');
A('simulink/Math Operations/Gain','invJ',[1140 70 1180 100],'Gain','1/J_eq');
A('simulink/Continuous/Integrator','Int_w',[1200 70 1240 100]);
A('simulink/Continuous/Integrator','Int_th',[1270 70 1310 100]);
A('simulink/Math Operations/Gain','b_gain',[1130 140 1170 170],'Gain','b_eq','Orientation','left');
A('simulink/Math Operations/Gain','invNeta',[1130 190 1170 220],'Gain','1/(N*eta)','Orientation','left');
A('simulink/Math Operations/Gain','th2q',[1340 70 1380 100],'Gain','1/N');
A('simulink/Math Operations/Gain','w2qd',[1270 250 1310 280],'Gain','1/N');
A('simulink/Signal Routing/Mux','Mux_q_qd',[1330 150 1335 200],'Inputs','2');
A('simulink/User-Defined Functions/Fcn','Load_torque',[1130 260 1250 300], ...
  'Expr','k_spring*u(1)+tau_coulomb*tanh(u(2)/0.02)+(u(1)>q_obj)*(k_obj*(u(1)-q_obj)+c_obj*(u(2)>0)*u(2))+(u(1)>q_max)*(300*(u(1)-q_max)+2*u(2))+(u(1)<0)*(300*u(1)+2*u(2))');
A('simulink/User-Defined Functions/Fcn','Grip_force',[1130 330 1250 370], ...
  'Expr','(u(1)>q_obj)*(k_obj*(u(1)-q_obj)+c_obj*(u(2)>0)*u(2))/arm');
% ---------------- feedback (encoder quantiser) and logging
A('simulink/Discontinuities/Quantizer','Encoder',[1400 20 1440 50],'QuantizationInterval','1/enc');
A('simulink/Sinks/To Workspace','log_q',[1420 70 1480 100],'VariableName','out_q','SaveFormat','Array');
A('simulink/Sinks/To Workspace','log_F',[1300 340 1360 370],'VariableName','out_F','SaveFormat','Array');
A('simulink/Sinks/To Workspace','log_i',[1020 130 1080 160],'VariableName','out_i','SaveFormat','Array');
A('simulink/Sinks/Scope','Scope_q',[1420 120 1460 160]);
% ---------------- wiring
L('EEG_state/1','Target_map/1'); L('Target_map/1','Rate_limit/1'); L('Rate_limit/1','Smoother/1');
L('Smoother/1','Err/1'); L('Err/1','PID/1');
L('PID/1','Current_limit/2'); L('V_hi/1','Current_limit/1'); L('V_lo/1','Current_limit/3');
L('Current_limit/1','Supply_limit/1'); L('Supply_limit/1','Sum_e/1');
L('Sum_e/1','invL/1'); L('invL/1','Int_i/1');
L('Int_i/1','R_gain/1'); L('R_gain/1','Sum_e/2'); L('Ke_e/1','Sum_e/3');
L('Int_i/1','Kt_gain/1'); L('Kt_gain/1','Sum_m/1');
L('Sum_m/1','invJ/1'); L('invJ/1','Int_w/1'); L('Int_w/1','Int_th/1'); L('Int_th/1','th2q/1');
L('Int_w/1','b_gain/1'); L('b_gain/1','Sum_m/2');
L('Int_w/1','Ke_e/1'); L('Int_w/1','V_hi/1'); L('Int_w/1','V_lo/1'); L('Int_w/1','w2qd/1');
L('th2q/1','Mux_q_qd/1'); L('w2qd/1','Mux_q_qd/2');
L('Mux_q_qd/1','Load_torque/1'); L('Mux_q_qd/1','Grip_force/1');
L('Load_torque/1','invNeta/1'); L('invNeta/1','Sum_m/3');
L('th2q/1','Encoder/1'); L('Encoder/1','Err/2');
L('th2q/1','log_q/1'); L('Grip_force/1','log_F/1'); L('Int_i/1','log_i/1'); L('th2q/1','Scope_q/1');
save_system(mdl, fullfile(fileparts(mfilename('fullpath')), [mdl '.slx']));
end
