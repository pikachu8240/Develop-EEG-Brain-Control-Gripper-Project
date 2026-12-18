%RUN_EEG_PIPELINE  Real recording -> features -> state decisions -> gripper closed loop (MATLAB/Octave).
here = fileparts(mfilename('fullpath')); addpath(here);
if ~exist('rec','var'), rec = 'eeg_20261202_182556'; end
[v, fs] = eeg_load_recording(fullfile(here,'..','..','09_Data','raw_recordings',[rec '.csv']));
M = eeg_load_model(); D = eeg_decisions(v, fs, M);
p = gripper_params(); g = jsondecode(fileread(fullfile(here,'data','gains.json')));
st = [D.state]'; R = gripper_closed_loop([D.t]', st, [D.signal_lost]', D(end).t+1, [g.kp g.ki g.kd], p);
fprintf('%s: fs = %.2f Hz, %d samples, %d windows\n', rec, fs, numel(v), numel(D));
fprintf('decisions: Relaxed %d, Focused %d, Sleepy %d, none %d\n', sum(st==0), sum(st==1), sum(st==2), sum(isnan(st)));
fprintf('peak grip force %.2f N (limit capability %.2f N)\n', max(R.force), p.F_max);
fig = figure('visible','off','position',[100 100 900 700]);
subplot(3,1,1); plot((0:numel(v)-1)/fs, v); grid on; ylabel('EEG front-end [V]'); title(['Recording ' strrep(rec,'_','\_')]);
subplot(3,1,2); stairs([D.t], st, 'k'); grid on; ylabel('state (0 R,1 F,2 S)'); ylim([-0.2 2.2]);
subplot(3,1,3); plotyy_ = plot(R.t, R.q, 'b', R.t, R.force/10, 'r'); grid on; ylabel('q [rad] / F/10'); xlabel('time [s]'); legend('jaw q','force/10 [N]');
print(fig, fullfile(here,'results',['pipeline_' rec '.png']), '-dpng', '-r110');
