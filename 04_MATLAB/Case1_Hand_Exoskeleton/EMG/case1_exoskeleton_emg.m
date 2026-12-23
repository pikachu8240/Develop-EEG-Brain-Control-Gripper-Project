function S = case1_exoskeleton_emg()
%CASE1_EXOSKELETON_EMG  Case 1 hand exoskeleton driven by EMG. One file with the whole chain: run it and read the results folder.
%
%   muscle activation -> surface EMG -> MyoWare 2.0 type sensor -> calibration -> close/open command -> supervisor -> PID -> hand
%
%   User: weak hand after a stroke; small but voluntary EMG of the finger flexors
%   EVERYTHING HERE IS SIMULATED. No EMG was recorded in this project; the EMG is synthetic and reproducible (fixed seed).
%   Runs in MATLAB (no toolbox) and GNU Octave. Figures and tables are written to ./results.
here = fileparts(mfilename('fullpath')); S.out = fullfile(here, 'results'); S.figs = {}; if ~exist(S.out, 'dir'), mkdir(S.out); end

%% 1. Sensor and calibration
E = emg_params(); K = emg_calibrate(E, 101);

%% 2. A session of 40 s: three contractions, one short twitch, one cable-movement artefact
T = 40; t = (0:T*E.fs-1)'/E.fs; seg = [4 11 .60; 15 15.12 .5; 19 27 .45; 31 36 .85]; act = activation(t, seg);
[raw, env, tc] = emg_sensor(act, E, 777, 29); C = emg_command(env, tc, K, E);
MC = emg_monte_carlo(E, K, [.10 .15 .20 .25 .30 .40 .60 .80], 25); S = fig_emg(S, t, act, raw, env, C, E, K, MC);

%% 3. Mechanics of the hand
p = plant(); S = fig_mech(S, p);

%% 4. Closed loop driven by the EMG command
R = simulate(C, p, T, []); q1 = metrics(R, p); S = fig_loop(S, R, p, '04_closed_loop_emg', 'Case 1 hand exoskeleton, driven by simulated EMG');

%% 5. Safety test: E-STOP, electrode off (envelope at the rail), sensor cable cut (no data)
X = C; X.t = (0:1/E.fc:60)'; X.grasp = double((X.t >= 5 & X.t < 18) | (X.t >= 21 & X.t < 55)); X.level = X.grasp; X.lost = X.t >= 28 & X.t < 31; keep = ~(X.t > 38 & X.t < 46); X.t = X.t(keep); X.grasp = X.grasp(keep); X.level = X.level(keep); X.lost = X.lost(keep);
Q = simulate(X, p, 60, [12 15]); q2 = metrics(Q, p); S = fig_loop(S, Q, p, '05_safety_test', 'Safety test: E-STOP 12-15 s, electrode off 28-31 s, cable cut 38-46 s');
twd = Q.t(find(Q.mode == 4, 1)) - 38; tes = Q.t(find(Q.t >= 12 & Q.t < 15 & all(Q.N < 0.05, 2), 1)) - 12;

%% 6. EEG + EMG together: u = w*uEMG + (1-w)*uEEG, muscle gets tired after 8 s
Tf = 30; tf = (0:Tf*E.fs-1)'/E.fs; a = activation(tf, [4 24 .45]); fade = min(1, max(0.12, 1 - 0.16*(tf-12))); fade(tf < 12) = 1; a = a.*fade;   % activation fades from 12 s
[~, e2, t2] = emg_sensor(a, E, 991, []); C1 = emg_command(e2, t2, K, E); eeg = double(t2 >= 6 & t2 < 27);                   % EEG "Focused" arrives 2 s later and leaves 3 s later (window + debounce)
w = 0.6; C2 = C1; uf = w*C1.u + (1-w)*eeg; s = 0; for k = 1:numel(uf), if s == 0, s = C1.u(k) > E.on; else, s = uf(k) > E.off; end, C2.grasp(k) = s; end   % the muscle starts the grasp, both signals keep it
C2.level = max(C1.level, double(C2.grasp > 0).*1); C1r = simulate(C1, p, Tf, []); C2r = simulate(C2, p, Tf, []); m1 = metrics(C1r, p); m2 = metrics(C2r, p); h1 = m1.thold; h2 = m2.thold;
c = palette(); fig = new_fig(10, 6.4); subplot(2,1,1); plot(t2, C1.u, 'color', c.orange, 'linewidth', 1.6); hold on; plot(t2, eeg, 'color', c.teal, 'linewidth', 1.6); plot(t2, uf, 'color', c.black, 'linewidth', 1.8); plot([0 Tf], [E.off E.off], 'r:', 'linewidth', 1.5); grid on; ylim([0 1.15]); xlim([0 Tf]); ylabel('command (0..1)'); legend({'EMG, tired','EEG: Focused','fused','open threshold'}, 'location', 'eastoutside'); title('EEG + EMG: the grasp is kept when the muscle gets tired (simulation)');
subplot(2,1,2); plot(C1r.t, mean(C1r.N(:,p.main),2), 'color', c.orange, 'linewidth', 1.8); hold on; plot(C2r.t, mean(C2r.N(:,p.main),2), 'color', c.black, 'linewidth', 1.8); grid on; xlim([0 Tf]); xlabel('time [s]'); ylabel('mean fingertip force [N]'); legend({'EMG alone  ','EMG + EEG   '}, 'location', 'eastoutside'); align_axes(fig, 2); S = save_fig(S, fig, '06_eeg_emg_fusion');

%% Results
i = find(MC.det >= 95, 1); tw = any(C.grasp(tc > 14.5 & tc < 17) > 0); ar = any(C.grasp(tc > 28.9 & tc < 30.5) > 0); yn = {'ignored','caused a closing'};
write_results(S, 'results.txt', { ...
  'CASE 1 HAND EXOSKELETON - EMG (SIMULATED SIGNAL)', ...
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
E.Rgain = 60;       % ENV gain potentiometer [kOhm]; ENV gain = 200*R/1k
E.Vs = 3.3; E.adc = 4095;                 % supply of the sensor and 12-bit ADC of the ESP32
E.mvc_mV = 0.25;     % surface EMG at maximum contraction [mV RMS] (assumption for this user)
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
C.t = tc; C.u = u; C.grasp = g; C.lost = env > 0.98*E.Vs; C.level = g;                % assistive: the exoskeleton finishes the closing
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

%% ===================================================================== CASE 1 PLANT: HERO EXOSKELETON
function p = plant()
% HERO hand exoskeleton: Araujo et al. 2021, Front. Neurosci. 15:661569 (values marked [H]); the rest are assumptions [A].
p.names = {'index + little','middle + ring','thumb'}; p.main = 1:2; p.sname = 'cable travel';
p.stroke = [50 60 40];                       % actuator strokes [mm] [H]
p.Vmax = 12;                                 % battery [V] [H]
p.F0 = [81.9 81.9 81.9];                     % actuator force at 12 V [N] [H], linear with the voltage [H]
p.v0 = 320/60*1.0*(12/6);                    % M6x1 screw, 320 rpm at 6 V [H]; twice that speed at 12 V [A]  -> 10.7 mm/s
p.eta = exp(-0.150*pi);                      % Bowden cable: mu = 0.150, 180 deg of bend [H]
p.nf = [2 2 1];                              % fingers moved by each actuator [H]
p.rom = [260 260 150]*pi/180;                % total flexion of one finger / thumb at full stroke [rad] [A]
p.r = p.stroke./p.rom;                       % effective lever [mm]; for index and little 11 mm (the paper uses 10 mm at the MCP)
p.share = [90 100 70]/260;                   % MCP : PIP : DIP share of the total flexion [A]
p.k = 0.25/(pi/2);                           % finger stiffness [N m/rad]: 0.25 N m at 90 deg MCP, the design load of [H]
p.tone = 0.5;                                % 1 = full design load; 0.5 = weak hand with low muscle tone [A]
p.s0 = [0 0 0]; p.s1 = 0.92*p.stroke;        % open and closed positions [mm]
p.sobj = 0.55*p.stroke;                      % travel at which the fingers touch the cup [mm] [A]
p.kc = 0.10;                                 % contact stiffness at the fingertip [N m per rad beyond contact / 10 mm] [A]
p.Ltip = 60;                                 % MCP to contact point [mm] [A]
p.N_limit = 3.0; p.v_touch = 4.0; p.watchdog = 2.5; p.v_ref = 9.0;
p.kp = 6; p.ki = 1.5; p.kd = 0.05; p.tau = 0.05; p.res = 0.05; p.dead = 0.06;   % needs a position sensor on the nut: HERO has end switches only
p.load = @hero_load;
end

function [N, Fa] = hero_load(s, p)
% passive finger torque + contact torque -> cable force -> actuator force through the Bowden cable
q = s./p.r; tm = p.tone*p.k*q*p.share(1); d = max(q - p.sobj./p.r, 0); tc = p.kc*d*2; N = tc/(p.Ltip*1e-3);
Fc = (tm + tc)./(p.r*1e-3); Fa = p.nf.*Fc/p.eta;
end

function S = fig_mech(S, p)
c = palette(); L = [c.blue; c.teal; c.orange]; fig = new_fig(10, 7.6);
subplot(2,2,1); V = 0:.1:12; plot(V, p.F0(1)*V/12, 'color', c.blue, 'linewidth', 2); hold on; plot(V, p.eta*p.F0(1)*V/12, 'color', c.orange, 'linewidth', 2); plot([3 12], [81.9/4 81.9], 'ko', 'markerfacecolor', 'w'); grid on; xlabel('motor voltage [V]'); ylabel('force [N]'); ylim([0 100]); text(6.9, 58, 'actuator', 'color', c.blue, 'horizontalalignment', 'right'); text(6.6, 19, 'after the Bowden cable', 'color', c.orange); text(11.6, 91, 'o = measured range of HERO', 'horizontalalignment', 'right'); title('Pull force');
subplot(2,2,2); s = linspace(0, 1, 50)'; tones = [.25 .5 .75 1]; for k = 1:4, pk = p; pk.tone = tones(k); pk.sobj = 10*p.stroke; F = zeros(50,1); for i = 1:50, [~, f] = p.load(s(i)*p.stroke, pk); F(i) = f(1); end, plot(100*s, F, 'color', c.blue*(tones(k)) + (1-tones(k))*[.75 .82 .95], 'linewidth', 2); hold on; end, plot([0 100], [81.9 81.9], 'r--', 'linewidth', 1.5); grid on; xlabel('cable travel [% of stroke]'); ylabel('needed actuator force [N]'); ylim([0 100]); text(3, 88, 'actuator limit at 12 V', 'color', 'r'); text(3, 72, 'labels: stiffness of the hand', 'color', c.grey); xlim([0 122]); lb = {'25 %','50 %','75 %','100 %'}; for k = 1:4, pk = p; pk.tone = tones(k); pk.sobj = 10*p.stroke; [~, f] = p.load(p.stroke, pk); text(102, f(1), lb{k}, 'color', c.blue); end, title('Free closing, two fingers per actuator');
subplot(2,2,3); q = s*260; plot(100*s, q*90/260, 'color', c.blue, 'linewidth', 2); hold on; plot(100*s, q*100/260, 'color', c.teal, 'linewidth', 2); plot(100*s, q*70/260, 'color', c.orange, 'linewidth', 2); grid on; xlabel('cable travel [% of stroke]'); ylabel('joint flexion [deg]'); xlim([0 116]); ylim([0 108]); text(101.5, 90, 'MCP', 'color', c.blue); text(101.5, 99, 'PIP', 'color', c.teal); text(101.5, 70, 'DIP', 'color', c.orange); title('Finger joints');
subplot(2,2,4); Lk = [45 26 20]; f = [0 .3 .55 .8]; for k = 1:4, a = -[90 100 70]*f(k)*pi/180; th = cumsum(a); x = [0 cumsum(Lk.*cos(th))]; y = [0 cumsum(Lk.*sin(th))]; plot(x, y, '-o', 'color', (1-f(k))*[.75 .82 .95] + f(k)*c.blue, 'linewidth', 3, 'markerfacecolor', 'w'); hold on; end, axis equal; grid on; xlabel('[mm]'); ylabel('[mm]'); title('Finger pose at 0, 30, 55 (cup) and 80 % travel');
S = save_fig(S, fig, '03_hero_mechanics');
end
