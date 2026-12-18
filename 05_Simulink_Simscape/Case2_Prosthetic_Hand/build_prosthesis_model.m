function build_prosthesis_model()
% Builds a Simulink model of the Case-2 tendon-driven hand (UNTESTED: generated without MATLAB/Simulink available).
% Chain: command(closure s*) -> gain qs -> Rate Limiter -> PID -> Saturation(Vmax) -> electrical -> torque -> mechanical -> q (spool angle)
%        tension = Kc*rs*max(q-qc,0)/rs -> load torque feedback.   Parameters come from 04_MATLAB/Case2_Prosthetic_Hand/prosthesis_params.m
addpath(fullfile(fileparts(mfilename('fullpath')),'..','..','04_MATLAB','Case2_Prosthetic_Hand'));
P = prosthesis_params(); K = prosthesis_kinematics(); qs = K.spool_angle; qc = P.s_contact*qs; eta = P.eta_g*P.eta_t;
assignin('base','P',P); assignin('base','qs',qs); assignin('base','qc',qc); assignin('base','eta',eta);
m = 'Case2_Prosthesis'; if bdIsLoaded(m), close_system(m,0); end; new_system(m); open_system(m);
add_block('simulink/Sources/Step',[m '/closure_cmd'],'Time','2','Before','0','After',num2str(P.s_contact+K.T_total/P.Kc/(K.excursion_mm*1e-3)));
add_block('simulink/Math Operations/Gain',[m '/to_spool_angle'],'Gain','qs');
add_block('simulink/Discontinuities/Rate Limiter',[m '/rate_limiter'],'RisingSlewLimit','1.5','FallingSlewLimit','-1.5');
add_block('simulink/Math Operations/Sum',[m '/err'],'Inputs','+-');
add_block('simulink/Continuous/PID Controller',[m '/PID'],'P','10.812','I','2.188','D','0.001','LimitOutput','on','UpperSaturationLimit','P.Vmax','LowerSaturationLimit','-P.Vmax','AntiWindupMode','clamping');
add_block('simulink/Math Operations/Sum',[m '/Vminus'],'Inputs','+--');           % V - R i - Kt w
add_block('simulink/Continuous/Transfer Fcn',[m '/electrical_i'],'Numerator','1','Denominator','[P.L_m P.R]');
add_block('simulink/Math Operations/Gain',[m '/Kt_torque'],'Gain','P.Kt');
add_block('simulink/Math Operations/Gain',[m '/Ke_backemf'],'Gain','P.Kt');
add_block('simulink/Math Operations/Sum',[m '/torque_balance'],'Inputs','+-');    % Kt i - tau_load/(N eta)
add_block('simulink/Continuous/Transfer Fcn',[m '/mech_w'],'Numerator','1','Denominator','[P.Jm+2e-7/P.N^2 P.bm]');
add_block('simulink/Continuous/Integrator',[m '/theta']);
add_block('simulink/Math Operations/Gain',[m '/q_spool'],'Gain','1/P.N');
add_block('simulink/Math Operations/Sum',[m '/q_minus_qc'],'Inputs','+-');
add_block('simulink/Sources/Constant',[m '/qc_const'],'Value','qc');
add_block('simulink/Discontinuities/Saturation',[m '/contact'],'LowerLimit','0','UpperLimit','inf');   % max(q-qc,0)
add_block('simulink/Math Operations/Gain',[m '/contact_torque'],'Gain','P.Kc*P.rs^2');
add_block('simulink/Math Operations/Gain',[m '/load_to_motor'],'Gain','1/(P.N*eta)');
add_block('simulink/Sinks/Scope',[m '/scope']);
% wiring (main loop)
add_line(m,'closure_cmd/1','to_spool_angle/1'); add_line(m,'to_spool_angle/1','rate_limiter/1'); add_line(m,'rate_limiter/1','err/1');
add_line(m,'q_spool/1','err/2'); add_line(m,'err/1','PID/1'); add_line(m,'PID/1','Vminus/1');
add_line(m,'Vminus/1','electrical_i/1'); add_line(m,'electrical_i/1','Kt_torque/1'); add_line(m,'electrical_i/1','scope/1');
add_line(m,'Kt_torque/1','torque_balance/1'); add_line(m,'torque_balance/1','mech_w/1'); add_line(m,'mech_w/1','theta/1'); add_line(m,'mech_w/1','Ke_backemf/1');
add_line(m,'Ke_backemf/1','Vminus/3'); add_line(m,'theta/1','q_spool/1');
add_line(m,'q_spool/1','q_minus_qc/1'); add_line(m,'qc_const/1','q_minus_qc/2'); add_line(m,'q_minus_qc/1','contact/1'); add_line(m,'contact/1','contact_torque/1');
add_line(m,'contact_torque/1','load_to_motor/1'); add_line(m,'load_to_motor/1','torque_balance/2');
% NOTE: the free-closing spring torque and the current-limit dynamic saturation of Case 1 (build_gripper_model.m) are also not included here. Open and fix in Simulink.
set_param(m,'StopTime','16'); save_system(m, fullfile(fileparts(mfilename('fullpath')), [m '.slx']));
disp('Case2_Prosthesis.slx generated (untested). Expect to fix port numbers/blocks when you open it in Simulink.');
end
