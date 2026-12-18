%RUN_DEMO_SCENARIO  Scripted EEG scenario through the MATLAB closed loop; compares with the Python reference.
%  Run in MATLAB or GNU Octave:   >> run_demo_scenario
here = fileparts(mfilename('fullpath')); addpath(here);
p = gripper_params(); g = jsondecode(fileread(fullfile(here,'data','gains.json'))); gains = [g.kp g.ki g.kd];
S = dlmread(fullfile(here,'data','scenario_decisions.csv'), ',', 1, 0);
R = gripper_closed_loop(S(:,1), S(:,2), false(size(S,1),1), 26, gains, p);
ref = dlmread(fullfile(here,'data','python_reference_scenario.csv'), ',', 1, 0);   % t q force i V ref
nn = min(numel(R.t), size(ref,1));
errq = max(abs(R.q(1:nn) - ref(1:nn,2))); errF = max(abs(R.force(1:nn) - ref(1:nn,3)));
fprintf('F_max (current limit) = %.2f N\n', p.F_max);
fprintf('MATLAB peak force = %.2f N   Python peak force = %.2f N\n', max(R.force), max(ref(:,3)));
fprintf('max |q_MATLAB - q_Python| = %.4f rad,  max |F_MATLAB - F_Python| = %.3f N\n', errq, errF);
fig = figure('visible','off','position',[100 100 900 650]);
subplot(3,1,1); plot(R.t,R.q,'b',ref(:,1),ref(:,2),'r--',R.t,R.ref,'k:'); grid on; ylabel('jaw angle q [rad]'); legend('MATLAB/Octave','Python','shaped ref','location','east');
title('Closed loop: EEG state sequence -> jaw (MATLAB port vs Python)');
subplot(3,1,2); plot(R.t,R.force,'b',ref(:,1),ref(:,3),'r--'); grid on; ylabel('grip force [N]');
subplot(3,1,3); stairs(S(:,1),S(:,2),'k'); grid on; ylabel('EEG state (0 R,1 F,2 S)'); xlabel('time [s]'); ylim([-0.2 2.2]);
print(fig, fullfile(here,'results','scenario_matlab_vs_python.png'), '-dpng', '-r110');
save('-text', fullfile(here,'results','scenario_result.txt'), 'errq', 'errF');
