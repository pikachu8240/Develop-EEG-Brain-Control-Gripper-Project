%RUN_SIMULINK_MODEL  Builds + runs the Simulink model with the scripted scenario and compares with Python.
%  Requires MATLAB + Simulink (NOT run by the author - see README). Octave cannot run Simulink.
here = fileparts(mfilename('fullpath')); addpath(here);
mdl = 'eeg_gripper'; build_gripper_model(mdl);
S = dlmread(fullfile(here,'..','..','04_MATLAB','Case1_Gripper','data','scenario_decisions.csv'), ',', 1, 0);
t = (0:0.001:26)'; st = zeros(size(t));
for k = 1:size(S,1), st(t >= S(k,1)) = S(k,2); end
eeg_state_ts = [t st]; assignin('base','eeg_state_ts',eeg_state_ts);
sim(mdl);
ref = dlmread(fullfile(here,'..','..','04_MATLAB','Case1_Gripper','data','python_reference_scenario.csv'), ',', 1, 0);
tt = linspace(0,26,numel(out_q))';
figure; subplot(2,1,1); plot(tt,out_q,ref(:,1),ref(:,2),'--'); legend('Simulink','Python'); ylabel('q [rad]'); grid on;
subplot(2,1,2); plot(tt,out_F,ref(:,1),ref(:,3),'--'); ylabel('force [N]'); xlabel('t [s]'); grid on;
saveas(gcf, fullfile(here,'results','simulink_vs_python.png'));
