function S = case2_hand_emg()
%CASE2_HAND_EMG  Case 2 prosthetic hand driven by EMG. One file with the whole chain: run it and read the results folder.
%
%   muscle activation -> surface EMG -> MyoWare 2.0 type sensor -> calibration -> close/open command -> supervisor -> PID -> hand
%
%   User: forearm amputation; EMG of the finger flexors that remain in the residual forearm
%   EVERYTHING HERE IS SIMULATED. No EMG was recorded in this project; the EMG is synthetic and reproducible (fixed seed).
%   Runs in MATLAB (no toolbox) and GNU Octave. Figures and tables are written to ./results.
here = fileparts(mfilename('fullpath')); S.out = fullfile(here, 'results'); S.figs = {}; if ~exist(S.out, 'dir'), mkdir(S.out); end

%% 1. Sensor and calibration
E = emg_params(); K = emg_calibrate(E, 101);

%% 2. A session of 40 s: three contractions, one short twitch, one cable-movement artefact
T = 40; t = (0:T*E.fs-1)'/E.fs; seg = [4 11 .40; 15 15.12 .5; 19 27 .65; 31 36 .95]; act = activation(t, seg);
[raw, env, tc] = emg_sensor(act, E, 777, 29); C = emg_command(env, tc, K, E);
MC = emg_monte_carlo(E, K, [.10 .15 .20 .25 .30 .40 .60 .80], 25); S = fig_emg(S, t, act, raw, env, C, E, K, MC);

%% 3. Mechanics of the hand
p = plant(); S = fig_mech(S, p);

%% 4. Closed loop driven by the EMG command
R = simulate(C, p, T, []); q1 = metrics(R, p); S = fig_loop(S, R, p, '04_closed_loop_emg', 'Case 2 prosthetic hand, driven by simulated EMG');

%% 5. Safety test: E-STOP, electrode off (envelope at the rail), sensor cable cut (no data)
X = C; X.t = (0:1/E.fc:60)'; X.grasp = double((X.t >= 5 & X.t < 18) | (X.t >= 21 & X.t < 55)); X.level = X.grasp; X.lost = X.t >= 28 & X.t < 31; keep = ~(X.t > 38 & X.t < 46); X.t = X.t(keep); X.grasp = X.grasp(keep); X.level = X.level(keep); X.lost = X.lost(keep);
Q = simulate(X, p, 60, [12 15]); q2 = metrics(Q, p); S = fig_loop(S, Q, p, '05_safety_test', 'Safety test: E-STOP 12-15 s, electrode off 28-31 s, cable cut 38-46 s');
twd = Q.t(find(Q.mode == 4, 1)) - 38; tes = Q.t(find(Q.t >= 12 & Q.t < 15 & all(Q.N < 0.05, 2), 1)) - 12;

%% 6. EEG + EMG together: u = w*uEMG + (1-w)*uEEG, muscle gets tired after 8 s
Tf = 30; tf = (0:Tf*E.fs-1)'/E.fs; a = activation(tf, [4 24 .55]); fade = min(1, max(0.12, 1 - 0.16*(tf-12))); fade(tf < 12) = 1; a = a.*fade;   % activation fades from 12 s
[~, e2, t2] = emg_sensor(a, E, 991, []); C1 = emg_command(e2, t2, K, E); eeg = double(t2 >= 6 & t2 < 27);                   % EEG "Focused" arrives 2 s later and leaves 3 s later (window + debounce)
w = 0.6; C2 = C1; uf = w*C1.u + (1-w)*eeg; s = 0; for k = 1:numel(uf), if s == 0, s = C1.u(k) > E.on; else, s = uf(k) > E.off; end, C2.grasp(k) = s; end   % the muscle starts the grasp, both signals keep it
C2.level = max(C1.level, double(C2.grasp > 0).*0.85); C1r = simulate(C1, p, Tf, []); C2r = simulate(C2, p, Tf, []); m1 = metrics(C1r, p); m2 = metrics(C2r, p); h1 = m1.thold; h2 = m2.thold;
c = palette(); fig = new_fig(10, 6.4); subplot(2,1,1); plot(t2, C1.u, 'color', c.orange, 'linewidth', 1.6); hold on; plot(t2, eeg, 'color', c.teal, 'linewidth', 1.6); plot(t2, uf, 'color', c.black, 'linewidth', 1.8); plot([0 Tf], [E.off E.off], 'r:', 'linewidth', 1.5); grid on; ylim([0 1.15]); xlim([0 Tf]); ylabel('command (0..1)'); legend({'EMG, tired','EEG: Focused','fused','open threshold'}, 'location', 'eastoutside'); title('EEG + EMG: the grasp is kept when the muscle gets tired (simulation)');
subplot(2,1,2); plot(C1r.t, mean(C1r.N(:,p.main),2), 'color', c.orange, 'linewidth', 1.8); hold on; plot(C2r.t, mean(C2r.N(:,p.main),2), 'color', c.black, 'linewidth', 1.8); grid on; xlim([0 Tf]); xlabel('time [s]'); ylabel('mean fingertip force [N]'); legend({'EMG alone  ','EMG + EEG   '}, 'location', 'eastoutside'); align_axes(fig, 2); S = save_fig(S, fig, '06_eeg_emg_fusion');

%% Results
i = find(MC.det >= 95, 1); tw = any(C.grasp(tc > 14.5 & tc < 17) > 0); ar = any(C.grasp(tc > 28.9 & tc < 30.5) > 0); yn = {'ignored','caused a closing'};
write_results(S, 'results.txt', { ...
  'CASE 2 PROSTHETIC HAND - EMG (SIMULATED SIGNAL)', ...
  sprintf('Calibration: rest %.3f V, maximum contraction %.2f V, ENV gain %.0f', K.rest, K.mvc, 200*E.Rgain), ...
  sprintf('Smallest contraction detected in at least 95 %% of the trials: %.0f %% of maximum (decision delay %.0f ms)', 100*MC.amp(i), 1000*MC.lat(i)), ...
  sprintf('False closing at rest: %.0f %% of %d trials', mean(MC.fa), 25*numel(MC.amp)), ...
  sprintf('Short twitch: %s.  Cable movement: %s.', yn{1+tw}, yn{1+ar}), ...
  sprintf('Closing commands: %d, time holding the object: %.1f s', q1.nclose, q1.thold), ...
  sprintf('Close command to contact of the four fingers: %.2f s', q1.tclose), ...
  sprintf('Fingertip force: mean while holding %.2f N, peak %.2f N (limit %.1f N)', q1.meanN, q1.peakN, p.N_limit), ...
  sprintf('Peak actuator force: %.1f N, position error RMS in free motion: %.2f mm', q1.peakF, q1.rms), ...
  sprintf('Safety test: watchdog opens %.2f s after the cable is cut; object released %.2f s after E-STOP; peak force %.2f N', twd, tes, q2.peakN), ...
  sprintf('Fatigue test (20 s hold): EMG alone holds %.1f s, EMG + EEG holds %.1f s', h1, h2), ...
  'Everything in this folder is simulated: EMG, sensor, actuators, hand and contact.'});
write_csv(S, 'closed_loop.csv', ['time_s,' strjoin(strcat('pos_', strrep(p.names,' ','')), ',') ',' strjoin(strcat('force_', strrep(p.names,' ','')), ',') ',mode'], [R.t(1:20:end) R.s(1:20:end,:) R.N(1:20:end,:) R.mode(1:20:end)]);
ia = min(round(tc*E.fs)+1, numel(act)); k = 1:5:numel(tc); write_csv(S, 'emg_command.csv', 'time_s,activation,envelope_V,normalised,grasp,level', [tc(k) act(ia(k)) env(k) C.u(k) C.grasp(k) C.level(k)]);
write_csv(S, 'detection_statistics.csv', 'contraction_fraction,detected_percent,false_close_percent,close_delay_s,open_delay_s', [MC.amp MC.det MC.fa MC.lat MC.rel]);
S.session = q1; S.safety = q2;
end

%% ===================================================================== HELPERS
function S = save_fig(S, fig, name)
set(findall(fig,'-property','FontSize'),'FontSize',10);
ax = findall(fig,'type','axes'); set(ax,'gridcolor',[.86 .88 .91],'layer','bottom'); try, set(ax,'gridalpha',1); catch, end
print(fig, fullfile(S.out, [name '.png']), '-dpng', '-r200'); close(fig); S.figs{end+1} = [name '.png'];
end

function fig = new_fig(w, h)
fig = figure('visible','off','color','w','paperunits','inches','paperposition',[0 0 w h],'position',[60 60 round(100*w) round(100*h)]);
end

function align_axes(fig, n)
% same left edge and width for stacked plots, legends in the right margin
ax = findobj(fig, 'type', 'axes'); ax = ax(~strcmp(get(ax,'tag'), 'legend')); y = cellfun(@(q) q(2), get(ax, 'position')); [~, o] = sort(-y); ax = ax(o);
for k = 1:n, set(ax(k), 'position', [.10 .99-k*.93/n+.02 .66 .93/n-.07]); end
end

function c = palette()
c.blue = [.15 .39 .92]; c.red = [.86 .15 .15]; c.green = [.09 .64 .29]; c.orange = [.90 .47 .10];
c.teal = [.05 .58 .53]; c.purple = [.49 .23 .93]; c.grey = [.45 .50 .56]; c.black = [.07 .09 .15];
end

function write_results(S, name, lines)
fid = fopen(fullfile(S.out, name), 'w');
for k = 1:numel(lines), fprintf(fid, '%s\n', lines{k}); fprintf('%s\n', lines{k}); end
fclose(fid);
end

function write_csv(S, name, header, M)
fid = fopen(fullfile(S.out, name), 'w'); fprintf(fid, '%s\n', header);
fmt = [repmat('%.5g,', 1, size(M,2)-1) '%.5g\n']; fprintf(fid, fmt, M'); fclose(fid);
end

function shade_grasp(t, on, yl)
% light green background while the command is "close"
d = diff([0; on(:); 0]); a = find(d == 1); b = min(find(d == -1), numel(t));
for k = 1:numel(a)
  x = [t(a(k)) t(b(k)) t(b(k)) t(a(k))]; patch(x, [yl(1) yl(1) yl(2) yl(2)], [.88 .96 .89], 'edgecolor', 'none');
end
end

%% ===================================================================== REPRODUCIBLE NOISE
function [z, seed] = noise(n, seed)
% Gaussian noise from a Park-Miller generator + Box-Muller: the same numbers in MATLAB and Octave.
m = 2*ceil(n/2); u = zeros(m,1);
for k = 1:m, seed = mod(16807*seed, 2147483647); u(k) = seed/2147483647; end
a = u(1:m/2); b = u(m/2+1:m); r = sqrt(-2*log(a)); z = [r.*cos(2*pi*b); r.*sin(2*pi*b)]; z = z(1:n);
end

%% ===================================================================== EMG: MUSCLE -> SENSOR -> COMMAND
function E = emg_params()
E.fs = 2000;            % simulation rate [Hz]
E.fc = 100;             % rate at which the ESP32 reads the envelope [Hz]
E.hp = 20.8; E.lp = 498.4; E.env = 3.6;   % MyoWare 2.0 corner frequencies [Hz], first order (manufacturer's guide)
E.Rgain = 30;       % ENV gain potentiometer [kOhm]; ENV gain = 200*R/1k
E.Vs = 3.3; E.adc = 4095;                 % supply of the sensor and 12-bit ADC of the ESP32
E.mvc_mV = 0.50;     % surface EMG at maximum contraction [mV RMS] (assumption for this user)
E.base_mV = 0.010; E.mains_mV = 0.015;    % electrode noise and 50 Hz pick-up (assumptions)
E.on = 0.20; E.off = 0.12; E.hold = 0.25; % hysteresis thresholds on the normalised envelope, confirmation time [s]
end

function [raw, env, tc, seed] = emg_sensor(act, E, seed, spikes)
% act: muscle activation 0..1 at E.fs.  raw: electrode signal [mV].  env: ENV pin after the ADC [V], sampled at E.fc.
n = numel(act); dt = 1/E.fs; t = (0:n-1)'*dt; [g, seed] = noise(n, seed); [b, seed] = noise(n, seed);
g = lp1(hp1(g, 30, dt), 150, dt); g = g/std(g);                                 % surface-EMG-like spectrum, energy mostly 30-150 Hz
raw = E.mvc_mV*act(:).*g + E.base_mV*b + E.mains_mV*sin(2*pi*50*t);
for k = 1:numel(spikes), i = t >= spikes(k) & t < spikes(k)+0.12; raw(i) = raw(i) + 0.6*E.mvc_mV*sin(2*pi*35*(t(i)-spikes(k))); end  % cable movement
x = lp1(hp1(raw, E.hp, dt), E.lp, dt); y = lp1(abs(x), E.env, dt)*1e-3*200*E.Rgain;   % band-pass, rectify, smooth, amplify
y = round(min(max(y,0),E.Vs)/E.Vs*E.adc)/E.adc*E.Vs; q = round(E.fs/E.fc); env = y(1:q:end); tc = t(1:q:end);
end

function y = lp1(x, f, dt), a = 1 - exp(-2*pi*f*dt); y = filter(a, [1 a-1], x); end
function y = hp1(x, f, dt), y = x - lp1(x, f, dt); end

function K = emg_calibrate(E, seed)
% 5 s rest and 3 s maximum contraction, as the user would do when putting the sensor on
n = 5*E.fs; [~, e] = emg_sensor(zeros(n,1), E, seed, []); K.rest = mean(e(end/2:end)); K.sd = std(e(end/2:end));
n = 3*E.fs; [~, e] = emg_sensor(ones(n,1), E, seed+7, []); K.mvc = mean(e(end/2:end));
end

function C = emg_command(env, tc, K, E)
% normalised envelope u -> close/open with hysteresis; level = how strongly the user contracts
u = min(max((env - K.rest)/(K.mvc - K.rest), 0), 1.2); n = numel(u); g = zeros(n,1); s = 0; cnt = 0; need = round(E.hold*E.fc);
for k = 1:n
  if s == 0, want = u(k) > E.on; else, want = u(k) < E.off; end
  if want, cnt = cnt + 1; else, cnt = 0; end
  if cnt >= need, s = 1 - s; cnt = 0; end
  g(k) = s;
end
C.t = tc; C.u = u; C.grasp = g; C.lost = env > 0.98*E.Vs; C.level = g.*min(max((u - 0.10)/0.70, 0.2), 1);   % proportional: a stronger contraction presses harder
end

function a = activation(t, seg)
% seg rows: [t_on t_off amplitude]; first-order muscle activation (60 ms rise, 90 ms fall)
x = zeros(size(t)); for k = 1:size(seg,1), x(t >= seg(k,1) & t < seg(k,2)) = seg(k,3); end
a = x; for k = 2:numel(x), tau = 0.06 + 0.03*(x(k) < a(k-1)); a(k) = a(k-1) + (x(k)-a(k-1))*(1-exp(-(t(k)-t(k-1))/tau)); end
end

function R = emg_monte_carlo(E, K, amps, nrep)
% detection statistics: one contraction of 3 s in a 9 s window, repeated for every contraction strength
R.amp = amps(:); R.det = zeros(numel(amps),1); R.lat = nan(numel(amps),1); R.rel = nan(numel(amps),1); R.fa = zeros(numel(amps),1); seed = 4242; T = 9; t = (0:T*E.fs-1)'/E.fs;
for i = 1:numel(amps)
  L = []; Q = []; ok = 0; fa = 0;
  for r = 1:nrep
    [~, env, tc, seed] = emg_sensor(activation(t, [3 6 amps(i)]), E, seed, []); C = emg_command(env, tc, K, E);
    pre = any(C.grasp(tc < 3) > 0); on = find(C.grasp > 0 & tc >= 3 & tc < 6, 1); fa = fa + pre;
    if ~isempty(on), ok = ok + 1; L(end+1) = tc(on)-3; off = find(C.grasp == 0 & tc > 6, 1); if ~isempty(off), Q(end+1) = tc(off)-6; end, end
  end
  R.det(i) = 100*ok/nrep; R.fa(i) = 100*fa/nrep; if ~isempty(L), R.lat(i) = mean(L); end, if ~isempty(Q), R.rel(i) = mean(Q); end
end
end

function S = fig_emg(S, t, act, raw, env, C, E, K, R)
c = palette(); fig = new_fig(10, 9); T = t(end);
subplot(4,1,1); plot(t, act, 'color', c.teal, 'linewidth', 1.8); grid on; ylabel('activation'); ylim([-.05 1.05]); xlim([0 T]); title('Simulated muscle activation (no EMG was recorded in this project)');
subplot(4,1,2); plot(t, raw, 'color', [.55 .6 .68]); grid on; ylabel('electrode [mV]'); xlim([0 T]);
subplot(4,1,3); plot(C.t, env, 'color', c.orange, 'linewidth', 1.6); hold on; plot([0 T], [K.rest K.rest], '--', 'color', c.grey); plot([0 T], [K.mvc K.mvc], '--', 'color', c.red, 'linewidth', 1.4); grid on; ylabel('ENV pin [V]'); xlim([0 T]); legend({'envelope','rest','maximum'}, 'location', 'eastoutside');
subplot(4,1,4); shade_grasp(C.t, C.grasp, [0 1.1]); hold on; plot(C.t, C.u, 'color', c.orange, 'linewidth', 1.6); plot([0 T], [E.on E.on], ':', 'color', c.green, 'linewidth', 1.5); plot([0 T], [E.off E.off], ':', 'color', c.red, 'linewidth', 1.5); grid on; ylim([0 1.1]); xlim([0 T]); ylabel('u (0..1)'); xlabel('time [s]'); title('Normalised envelope with the close (green) and open (red) thresholds; shaded = close command');
align_axes(fig, 4); S = save_fig(S, fig, '01_emg_signal_chain');
fig = new_fig(10, 4.4); subplot(1,2,1); plot(100*R.amp, R.det, '-o', 'color', c.green, 'linewidth', 2); hold on; plot(100*R.amp, R.fa, '-s', 'color', c.red, 'linewidth', 1.6); grid on; ylim([-5 105]); xlabel('contraction strength [% of maximum]'); ylabel('trials [%]'); legend({'detected','false close at rest'}, 'location', 'east'); title('Detection of a contraction');
subplot(1,2,2); plot(100*R.amp, 1000*R.lat, '-o', 'color', c.blue, 'linewidth', 2); hold on; plot(100*R.amp, 1000*R.rel, '-s', 'color', c.purple, 'linewidth', 1.6); grid on; xlabel('contraction strength [% of maximum]'); ylabel('mean delay [ms]'); ylim([0 1900]); legend({'start of contraction to close','end of contraction to open'}, 'location', 'northeast'); title('Decision delay');
S = save_fig(S, fig, '02_emg_detection_statistics');
end

%% ===================================================================== SUPERVISOR + PID + ACTUATORS
function R = simulate(C, p, T, estop)
% C: command (t, grasp, level, lost).  estop: [t_on t_off] or [].  Control step 5 ms, one PID per actuator.
dt = 0.005; n = round(T/dt); m = numel(p.s0); s = p.s0; v = zeros(1,m); I = zeros(1,m); ref = p.s0; j = 0; nc = numel(C.t); yp = s; df = zeros(1,m); was = false(1,m);
R.t = (0:n-1)'*dt; R.s = zeros(n,m); R.ref = R.s; R.V = R.s; R.N = R.s; R.Fa = R.s; R.on = zeros(n,1); R.mode = zeros(n,1);   % mode 0 open, 1 grasp, 2 force limit, 3 signal lost, 4 watchdog, 5 E-STOP
for k = 1:n
  t = R.t(k); while j < nc && C.t(j+1) <= t, j = j + 1; end
  [N, Fload] = p.load(s, p);
  % ---- supervisor
  g = 0; lev = 0; mode = 0; if j > 0, g = C.grasp(j); lev = C.level(j); mode = g; end
  if ~isempty(estop) && t >= estop(1) && t < estop(2), g = 0; mode = 5;
  elseif j > 0 && C.lost(j), g = 0; mode = 3;
  elseif j > 0 && t - C.t(j) > p.watchdog, g = 0; mode = 4; end
  % the level (0..1) sets the grip-force limit of every finger
  goal = p.s0 + g*(p.s1 - p.s0); lim = p.N_limit*max(lev, 0.2); vmax = p.v_ref.*ones(1,m); vt = p.v_touch.*ones(1,m); on = N > 0.1; vmax(on) = vt(on);              % slow down after the first contact (force estimated from the motor current)
  at = g & N > 0.95*lim; th = 0.80; if k > 1 && R.mode(k-1) == 2, th = 0.60; end                      % hysteresis, so that the shown mode does not flicker
  if mode == 1 && any(N > th*lim), mode = 2; end
  goal(at) = min(goal(at), s(at)); hi = g & N > 1.05*lim; goal(hi) = s(hi) - 0.2;                      % each finger stops at its own force limit
  first = on & ~was; was = on; ref(first) = min(ref(first), s(first));                                      % contact brake: drop the tracking lag at the first contact
  ref = ref + min(max(goal - ref, -p.v_ref*dt), vmax*dt); ref(hi) = min(ref(hi), s(hi));
  % ---- PID on the rod position
  y = round(s/p.res)*p.res; e = ref - y; df = df + (dt/0.03)*((y-yp)/dt - df)/(1+dt/0.03); yp = y;
  uu = p.kp*e + I - p.kd*df; u = min(max(uu, -p.Vmax), p.Vmax); free = (u == uu) & abs(e) < 1.0; I(free) = min(max(I(free) + p.ki*e(free)*dt, -4), 4); u(abs(e) < p.dead) = 0;
  % ---- actuator: linear force-speed line, self-locking screw
  vs = p.v0*(u/p.Vmax); push = u > 0; vs(push) = max(0, p.v0*(u(push)/p.Vmax) - p.v0./p.F0(push).*Fload(push)); v = v + (dt/p.tau)*(vs - v); s = min(max(s + v*dt, 0), p.stroke);
  R.s(k,:) = s; R.ref(k,:) = ref; R.V(k,:) = u; R.N(k,:) = N; R.Fa(k,:) = Fload; R.on(k) = g; R.mode(k) = mode;
end
end

function q = metrics(R, p)
hold_ = R.on > 0 & max(R.N,[],2) > 0.2; q.peakN = max(R.N(:)); q.peakF = max(R.Fa(:)); e = R.ref - R.s; free = max(R.N,[],2) < 0.05; q.rms = sqrt(mean(mean(e(free,:).^2)));
q.tclose = NaN; a = find(diff([0; R.on]) == 1); if ~isempty(a), b = find(R.t > R.t(a(1)) & all(R.N(:,p.main) > 0.2, 2), 1); if ~isempty(b), q.tclose = R.t(b) - R.t(a(1)); end, end
q.nclose = numel(a); q.thold = sum(hold_)*(R.t(2)-R.t(1)); if any(hold_), q.meanN = mean(mean(R.N(hold_, p.main))); else, q.meanN = 0; end
end

function S = fig_loop(S, R, p, name, titletxt)
c = palette(); L = [c.blue; c.teal; c.orange; c.purple; c.red]; fig = new_fig(10, 9); T = R.t(end); yl = [0 max(p.s1)*1.12];
subplot(4,1,1); shade_grasp(R.t, R.on, yl); hold on; h = []; for k = 1:size(R.s,2), plot(R.t, R.ref(:,k), '--', 'color', .5+.5*L(k,:)); h(k) = plot(R.t, R.s(:,k), 'color', L(k,:), 'linewidth', 1.8); end, grid on; ylim(yl); xlim([0 T]); ylabel([p.sname ' [mm]']); title(titletxt, 'interpreter', 'none'); legend(h, p.names, 'location', 'eastoutside');
subplot(4,1,2); h = []; for k = 1:size(R.s,2), h(k) = plot(R.t, R.N(:,k), 'color', L(k,:), 'linewidth', 1.6); hold on; end, h(end+1) = plot([0 T], [p.N_limit p.N_limit], 'k:', 'linewidth', 1.5); grid on; xlim([0 T]); ylim([0 1.2*p.N_limit]); ylabel('fingertip force [N]'); legend(h, [p.names {'limit'}], 'location', 'eastoutside');
subplot(4,1,3); h = []; for k = 1:size(R.s,2), h(k) = plot(R.t, R.V(:,k), 'color', L(k,:)); hold on; end, grid on; xlim([0 T]); ylim([-1.1 1.1]*p.Vmax); ylabel('voltage [V]'); legend(h, p.names, 'location', 'eastoutside');
subplot(4,1,4); h = stairs(R.t, R.mode, 'color', c.black, 'linewidth', 1.6); grid on; xlim([0 T]); ylim([-.5 5.5]); set(gca, 'ytick', 0:5, 'yticklabel', {'open','grasp','force limit','signal lost','watchdog','E-STOP'}); xlabel('time [s]'); ylabel('supervisor');
align_axes(fig, 4); S = save_fig(S, fig, name);
end

%% ===================================================================== CASE 2 PLANT: PROSTHETIC HAND
function p = plant()
% Linkage-driven hand (Assem1.STEP). Geometry read from the CAD file; actuator values of a PQ12-type unit are assumptions
% (20 mm stroke, 12 V, 15 mm/s without load, 30 N at 8 mm/s, 45 N maximum).
p.names = {'index','middle','ring','little','thumb'}; p.main = 1:4; p.sname = 'rod extension';
p.stroke = 20*ones(1,5); p.Vmax = 12; p.v0 = 15; p.F0 = (30*15/(15-8))*ones(1,5); p.Fmax = 45;
p.s0 = [2.1 2.1 2.1 2.1 2.1];                          % open hand [mm]
p.sobj = [5.67 7.80 5.67 4.32 6.93];                   % first contact with a 40 mm cylinder, thumb turned 50 deg (CAD) [mm]
p.s1 = p.sobj + 4.0;                                   % closing target beyond the contact [mm]
p.G = [1.95 1.70 1.95 2.40 5.39];                      % finger speed at the contact point / rod speed (CAD) [mm/mm]
p.kc = 2.0;                                            % contact stiffness, soft pad and object [N/mm] (assumption)
p.fr = 3.0;                                            % friction of the linkage seen by the rod [N] (assumption)
p.N_limit = 7.0; p.watchdog = 2.5;
p.v_ref = 20./p.G; p.v_touch = 2.6./p.G;     % same fingertip speed for all fingers: 20 mm/s before contact, 2.6 mm/s after it [mm/s] [A]
p.kp = 8; p.ki = 2; p.kd = 0.05; p.tau = 0.04; p.res = 0.02; p.dead = 0.03;
p.load = @hand_load; p.pins = pin_table();
end

function [N, Fa] = hand_load(s, p)
% virtual work: rod force = contact force x G
N = p.kc*p.G.*max(s - p.sobj, 0); Fa = min(N.*p.G, p.Fmax) + p.fr;
end

function T = pin_table()
% Pin centres in the plane of each finger at the CAD pose [mm] (columns: along the hand, height), rows:
% actuator, rod, A, MCP, anchor C, D, PIP, E, G, DIP
T.index  = [17.63 73.79; 63.22 73.79; 80.55 68.95; 66.63 63.79; 66.63 56.79; 106.61 58.21; 110.76 54.48;  99.27 54.25; 135.89 48.99; 136.60 42.88];
T.middle = [24.63 73.79; 69.98 73.79; 87.41 69.32; 73.63 63.79; 73.63 56.79; 113.57 59.05; 117.99 55.65; 106.51 55.12; 143.38 52.05; 144.63 46.02];
T.ring   = [17.63 73.79; 65.29 73.79; 81.36 65.68; 66.63 63.79; 66.63 56.79; 106.08 50.17; 107.53 44.78;  96.28 47.14; 126.55 25.87; 122.85 20.96];
T.little = [10.63 73.79; 57.51 73.79; 74.10 66.80; 59.63 63.79; 59.63 56.79;  90.60 58.33;  91.93 52.74;  84.10 53.60; 112.82 34.48; 108.01 29.46];
end

function [Q, a] = linkage(P0, ext)
% exact pin positions Q (10 x 2) and the absolute rotations a of proximal, middle and tip for a rod extension [mm]
e0 = P0(2,1) - P0(1,1) - 42; n = max(2, ceil(abs(ext-e0)/0.25) + 1); L = @(i,j) norm(P0(i,:) - P0(j,:)); Q = P0;
an = @(v) atan2(v(2), v(1)); rot = @(t, x) x*[cos(t) sin(t); -sin(t) cos(t)];
for e = linspace(e0, ext, n)
  Q(2,:) = P0(2,:) + [e-e0 0]; Q(3,:) = circ(P0(4,:), L(3,4), Q(2,:), L(2,3), Q(3,:)); t1 = an(Q(3,:)-P0(4,:)) - an(P0(3,:)-P0(4,:));
  Q(7,:) = P0(4,:) + rot(t1, P0(7,:)-P0(4,:)); Q(8,:) = P0(4,:) + rot(t1, P0(8,:)-P0(4,:));
  Q(6,:) = circ(Q(7,:), L(6,7), P0(5,:), L(5,6), Q(6,:)); t2 = an(Q(6,:)-Q(7,:)) - an(P0(6,:)-P0(7,:)); Q(10,:) = Q(7,:) + rot(t2, P0(10,:)-P0(7,:));
  Q(9,:) = circ(Q(10,:), L(9,10), Q(8,:), L(8,9), Q(9,:)); t3 = an(Q(9,:)-Q(10,:)) - an(P0(9,:)-P0(10,:));
end
a = [t1 t2 t3]; a = mod(a + pi, 2*pi) - pi; if ext > e0 + 1 && a(3) > 0, a(3) = a(3) - 2*pi; end
end

function p = circ(A, ra, B, rb, near)
% intersection of two circles that is closest to the previous position
d = B - A; L = norm(d); a = (ra^2 - rb^2 + L^2)/(2*L); h = sqrt(max(ra^2 - a^2, 0)); m = A + a*d/L; n = [-d(2) d(1)]/L*h;
if norm(m+n-near) < norm(m-n-near), p = m+n; else, p = m-n; end
end

function S = fig_mech(S, p)
c = palette(); fig = new_fig(10, 7.6); P0 = p.pins.index; ex = [2.1 5 8 12]; subplot(2,2,1);
for k = 1:4
  Q = linkage(P0, ex(k)); w = (k-1)/3; col = (1-w)*[.72 .80 .95] + w*c.blue; plot(-Q([4 7 10 9],1), Q([4 7 10 9],2), '-o', 'color', col, 'linewidth', 3, 'markerfacecolor', 'w'); hold on;
end
Q = linkage(P0, 8); plot(-Q([1 2 3],1), Q([1 2 3],2), 'k-o', 'linewidth', 1.5); plot(-Q([5 6],1), Q([5 6],2), '-', 'color', c.purple, 'linewidth', 1.5); axis equal; grid on; xlabel('[mm]'); ylabel('[mm]'); title('Index linkage at 2, 5, 8 and 12 mm');
s = linspace(2.1, 14, 60); A = zeros(60,3); a0 = zeros(1,3); for i = 1:60, [~, a] = linkage(P0, s(i)); if i == 1, a0 = a; end, r = a0 - a; A(i,:) = [r(1) r(2)-r(1) r(3)-r(2)]*180/pi; end
subplot(2,2,2); plot(s, A(:,1), 'color', c.blue, 'linewidth', 2); hold on; plot(s, A(:,2), 'color', c.teal, 'linewidth', 2); plot(s, A(:,3), 'color', c.orange, 'linewidth', 2); grid on; xlabel('rod extension [mm]'); ylabel('flexion from open [deg]'); xlim([2 15.9]); text(14.15, A(end,1), 'MCP', 'color', c.blue); text(14.15, A(end,2), 'PIP', 'color', c.teal); text(14.15, A(end,3), 'DIP', 'color', c.orange); title('One actuator, three joints');
subplot(2,2,3); F = 0:.5:60; plot(F, 15*(1 - F/p.F0(1)), 'color', c.blue, 'linewidth', 2); hold on; plot([45 45], [0 20], 'r--', 'linewidth', 1.5); plot(30, 8, 'ko', 'markerfacecolor', 'w'); grid on; ylim([0 20]); xlabel('rod force [N]'); ylabel('rod speed at 12 V [mm/s]'); text(6, 15.6, 'force-speed line', 'color', c.blue); text(44, 18, 'maximum force', 'color', 'r', 'horizontalalignment', 'right'); text(29, 5.4, 'catalogue point', 'horizontalalignment', 'right'); title('Linear actuator (PQ12 type)');
subplot(2,2,4); b = bar(p.Fmax./p.G); set(b, 'facecolor', c.teal); hold on; plot([.3 5.7], [p.N_limit p.N_limit], 'r--', 'linewidth', 1.5); set(gca, 'xtick', 1:5, 'xticklabel', p.names); xlim([.3 5.7]); grid on; ylabel('contact force [N]'); title('Highest contact force per finger; red = supervisor limit');
S = save_fig(S, fig, '03_hand_mechanics');
end
