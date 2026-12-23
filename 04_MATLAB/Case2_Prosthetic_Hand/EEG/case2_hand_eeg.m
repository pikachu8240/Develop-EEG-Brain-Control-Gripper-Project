function S = case2_hand_eeg(rec)
%CASE2_HAND_EEG  Case 2 prosthetic hand driven by EEG. One file with the whole chain: run it and read the results folder.
%
%   case2_hand_eeg                                  uses the recording eeg_20261202_182556
%   case2_hand_eeg('eeg_20261202_181629')          another recording from the data folder
%
%   real EEG recording -> window check -> 13 features -> Relaxed / Focused / Sleepy -> supervisor -> PID -> hand
%
%   REAL:       the EEG recording (own AD620 / TL072 / ADS1115 / Arduino front end).
%   SIMULATED:  the actuators, the hand, the contact with the object.
%   Runs in MATLAB (no toolbox) and GNU Octave. Figures and tables are written to ./results.
if nargin < 1, rec = 'eeg_20261202_182556'; end
here = fileparts(mfilename('fullpath')); S.out = fullfile(here, 'results'); S.figs = {}; if ~exist(S.out, 'dir'), mkdir(S.out); end

%% 1. EEG recording -> decisions
[v, fs] = eeg_load(fullfile(here, 'data', [rec '.csv'])); M = eeg_model(); D = eeg_decide(v, fs, M);
S = fig_eeg(S, v, fs, D, M, ['Real recording ' rec sprintf('  (%.1f Hz)', fs)]);

%% 2. Mechanics of the hand
p = plant(); S = fig_mech(S, p);

%% 3. Closed loop driven by the recording
C = eeg_command(D); R = simulate(C, p, D.t(end)+1, []); q1 = metrics(R, p); S = fig_loop(S, R, p, '04_closed_loop_recording', ['Case 2 prosthetic hand, driven by ' rec]);

%% 4. Safety test: scripted decisions, 1 per second
td = (3:58)'; st = zeros(size(td)); st(td >= 6 & td < 20) = 1; st(td >= 24 & td < 46) = 1; st(td >= 46) = 2; keep = ~(td > 30 & td < 38);     % focused, relaxed, focused + data gap, sleepy
X.t = td(keep); X.grasp = double(st(keep) == 1); X.level = X.grasp; X.lost = X.t >= 41 & X.t < 43;
Q = simulate(X, p, 60, [14 17]); q2 = metrics(Q, p); S = fig_loop(S, Q, p, '05_safety_test', 'Safety test: E-STOP 14-17 s, data gap 30-38 s, signal lost 41-43 s, sleepy from 46 s');
gap = Q.t > 30 & Q.mode == 4; twd = Q.t(find(gap, 1)) - 30; es = Q.t >= 14 & Q.t < 17; tes = Q.t(find(es & all(Q.N < 0.05, 2), 1)) - 14;

%% 6. Multichannel extension (synthetic data)
q = csp_demo(11); c = palette(); fig = new_fig(7, 4.2); b = bar([q.one q.four q.eight]); set(b, 'facecolor', c.purple); hold on; plot([.3 3.7], [50 50], 'k--'); set(gca, 'xtick', 1:3, 'xticklabel', {'1 channel (Cz)','4 channels','8 channels'}); ylim([0 105]); xlim([.3 3.7]); grid on; ylabel('left / right accuracy [%]'); title('Motor imagery with more electrodes - SYNTHETIC EEG');
S = save_fig(S, fig, '06_multichannel_synthetic');

%% Results
n = @(k) sum(D.state == k);
write_results(S, 'results.txt', { ...
  'CASE 2 PROSTHETIC HAND - EEG', ...
  sprintf('Recording %s: %d samples at %.2f Hz, %d windows, %d usable', rec, numel(v), fs, numel(D.t), sum(D.ok)), ...
  sprintf('States after debounce: Relaxed %d, Focused %d, Sleepy %d, none %d', n(0), n(1), n(2), sum(isnan(D.state))), ...
  sprintf('Closing commands: %d, time holding the object: %.1f s', q1.nclose, q1.thold), ...
  sprintf('Close command to contact of the four fingers: %.2f s', q1.tclose), ...
  sprintf('Fingertip force: mean while holding %.2f N, peak %.2f N (limit %.1f N)', q1.meanN, q1.peakN, p.N_limit), ...
  sprintf('Peak actuator force: %.1f N, position error RMS in free motion: %.2f mm', q1.peakF, q1.rms), ...
  sprintf('Safety test: watchdog opens %.2f s after the last decision; object released %.2f s after E-STOP; peak force %.2f N', twd, tes, q2.peakN), ...
  sprintf('Multichannel motor imagery (SYNTHETIC): 1 ch %.0f %%, 4 ch %.0f %%, 8 ch %.0f %%', q.one, q.four, q.eight), ...
  'Real: EEG recording. Simulated: actuators, hand and contact. State labels are pseudo-labels.'});
write_csv(S, 'closed_loop.csv', ['time_s,' strjoin(strcat('pos_', strrep(p.names,' ','')), ',') ',' strjoin(strcat('force_', strrep(p.names,' ','')), ',') ',mode'], [R.t(1:20:end) R.s(1:20:end,:) R.N(1:20:end,:) R.mode(1:20:end)]);
write_csv(S, 'decisions.csv', 'time_s,window_result,state,confidence,signal_lost', [D.t D.raw D.state D.conf D.lost]);
S.recording = q1; S.safety = q2;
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

%% ===================================================================== EEG: RECORDING -> STATE
function [v, fs] = eeg_load(file)
% CSV of the real front end (timestamp_iso, raw, voltage) -> voltage and mean sampling rate
fid = fopen(file, 'r'); if fid < 0, error('Recording not found: %s', file); end
fgetl(fid); C = textscan(fid, '%s %f %f', 'Delimiter', ','); fclose(fid);
ts = C{1}; v = C{3}; ok = ~isnan(v); ts = ts(ok); v = v(ok);
sec = @(s) str2double(s(12:13))*3600 + str2double(s(15:16))*60 + str2double(s(18:end));
dur = sec(ts{end}) - sec(ts{1}); if dur <= 0, dur = dur + 86400; end
fs = (numel(v)-1)/dur;
end

function r = eeg_quality(x)
% window check before classification
if any(~isfinite(x)) || min(x) < 0.05 || max(x) > 3.25, r = 'rail';
elseif std(x) < 0.002, r = 'flat';
elseif max(x)-min(x) > 1.0, r = 'motion';
else, r = 'ok'; end
end

function [f, fr, P] = eeg_features(x, fs)
% 13 scale-free features of one 3 s window (Welch PSD written out, no toolbox)
x = x(:); n = numel(x); t = (0:n-1)'; c = polyfit(t, x, 1); x = x - polyval(c, t);
nper = min(n, max(16, round(2*fs))); step = floor(nper/2); w = 0.5 - 0.5*cos(2*pi*(0:nper-1)'/nper);
nseg = floor((n-nper)/step) + 1; P = zeros(floor(nper/2)+1, 1);
for k = 1:nseg
  s = x((k-1)*step + (1:nper)).*w; q = abs(fft(s)).^2; P = P + q(1:floor(nper/2)+1);
end
P = P/nseg/(fs*sum(w.^2)); P(2:end-1) = 2*P(2:end-1); fr = (0:floor(nper/2))'*fs/nper; df = fr(2) - fr(1);
nyq = fs/2; hb = min(30, 0.9*nyq); keep = fr >= 0.5 & fr <= hb;
fa = mod(50, fs); fa = min(fa, fs-fa);                       % 50 Hz mains folds to about 13 Hz at this sampling rate
if fa > 0.3 && fa < nyq-0.2, keep = keep & ~(fr >= fa-0.7 & fr <= fa+0.7); end
bp = @(a, b) sum(P(keep & fr >= a & fr < b))*df; e = 1e-12;
d = bp(0.5,4); th = bp(4,8); a = bp(8,12); b = bp(13,hb); tot = sum(P(keep))*df + 1e-18;
pn = P(keep)/(sum(P(keep)) + 1e-18); fk = fr(keep); i90 = find(cumsum(pn) >= 0.9, 1); if isempty(i90), i90 = numel(pn); end
dx = diff(x); vx = var(x) + 1e-18; vd = var(dx) + 1e-18; vdd = var(diff(x,2)) + 1e-18; mob = sqrt(vd/vx);
z = x - mean(x); ku = mean(z.^4)/mean(z.^2)^2 - 3;
f = [d/tot, th/tot, a/tot, b/tot, log10((th+e)/(a+e)), log10((b+e)/(a+e)), log10((b+e)/(a+th+e)), ...
     -sum(pn.*log(pn+1e-18))/log(max(numel(pn),2)), fk(i90), mob, sqrt(vdd/vd)/mob, mean(diff(double(x<0)) ~= 0), ku];
end

function M = eeg_model()
% Nearest-centroid model learnt from the project's own recordings (columns: mean, std, Relaxed, Focused, Sleepy).
% The training labels are k-means pseudo-labels, not a clinical ground truth.
A = [ ...
  0.1941165923 0.1623712904 2.70051426 -0.9383664499 -0.06516573374;   % rel_delta
  0.142980583 0.1083083398 0.05953883951 -1.089380728 0.1733143738;   % rel_theta
  0.3656800446 0.2093646886 -1.317759196 -1.387677186 0.3335834144;   % rel_alpha
  0.2703604907 0.2394323133 -0.6638793296 2.362273013 -0.3325347132;   % rel_beta
  -0.4578584717 0.4913964135 1.474793526 -0.2931011218 -0.07145676684;   % log_theta_alpha
  -0.1403091653 0.6203428183 0.2156808524 2.091081197 -0.3593900326;   % log_beta_alpha
  -0.3204653974 0.6060517013 -0.2770574669 2.214265387 -0.3396458674;   % log_engagement
  0.7442121418 0.2195771443 0.0827451214 -2.009564672 0.3219030369;   % spec_entropy
  14.26471894 1.747472611 -2.045075686 -0.3302001733 0.2195423667;   % sef90
  1.727703787 0.1535367925 -3.402404956 0.2211195954 0.2392668678;   % hjorth_mobility
  1.040394619 0.1297407119 3.078879848 -0.194238829 -0.2174730772;   % hjorth_complexity
  0.6746051787 0.1096332591 -3.271309388 0.1475851853 0.2406789514;   % zcr
  -0.3697363972 3.682004509 2.242302801 -0.02744778854 -0.1770257638;   % kurtosis
];
M.mu = A(:,1)'; M.sd = A(:,2)'; M.cent = A(:,3:5)'; M.names = {'rel_delta','rel_theta','rel_alpha','rel_beta','log_theta_alpha','log_beta_alpha','log_engagement','spec_entropy','sef90','hjorth_mobility','hjorth_complexity','zcr','kurtosis'};
end

function D = eeg_decide(v, fs, M)
% 3 s window, 1 s hop, 3 equal decisions to change state, 5 bad windows = signal lost.  0 Relaxed, 1 Focused, 2 Sleepy
W = round(3*fs); H = max(1, round(fs)); s0 = 1:H:(numel(v)-W+1); n = numel(s0);
D.t = zeros(n,1); D.state = nan(n,1); D.raw = nan(n,1); D.conf = zeros(n,1); D.lost = false(n,1); D.ok = false(n,1); D.F = nan(n,13);
state = NaN; cand = NaN; cn = 0; bad = 0;
for k = 1:n
  w = v(s0(k):s0(k)+W-1); D.t(k) = (s0(k)+W-1)/fs;
  if ~strcmp(eeg_quality(w), 'ok'), bad = bad + 1; cand = NaN; cn = 0;
  else
    bad = 0; D.ok(k) = true; f = eeg_features(w, fs); D.F(k,:) = f;
    z = (f - M.mu)./M.sd; d2 = sum((M.cent - repmat(z,3,1)).^2, 2); p = exp(-0.5*(d2-min(d2))); p = p/sum(p); [D.conf(k), i] = max(p); r = i-1; D.raw(k) = r;
    if D.conf(k) >= 0.5
      if r == state, cand = NaN; cn = 0;
      elseif r == cand, cn = cn + 1; if cn >= 3, state = r; cand = NaN; cn = 0; end
      else, cand = r; cn = 1; end
    end
  end
  if bad >= 5, state = NaN; end
  D.state(k) = state; D.lost(k) = bad >= 5;
end
end

function C = eeg_command(D)
% Focused = close, Relaxed or Sleepy = open; the command is refreshed once per second
C.t = D.t; C.grasp = double(D.state == 1); C.level = C.grasp; C.lost = D.lost;
end

function S = fig_eeg(S, v, fs, D, M, titletxt)
c = palette(); fig = new_fig(10, 8.4); t = (0:numel(v)-1)'/fs;
subplot(3,1,1); plot(t, v, 'color', c.blue); grid on; xlim([0 t(end)]); ylabel('front end [V]'); title(titletxt, 'interpreter', 'none');
subplot(3,1,2); stairs(D.t, D.raw, 'color', [.95 .55 .15]); hold on; stairs(D.t, D.state, 'color', c.black, 'linewidth', 2); grid on;
set(gca, 'ytick', 0:2, 'yticklabel', {'Relaxed','Focused','Sleepy'}); ylim([-.3 2.3]); xlim([0 t(end)]); legend({'window result','after debounce'}, 'location', 'eastoutside');
k1 = find(D.state == 1 & D.ok, 1); k0 = find(D.raw == 0 & D.ok, 1); W = round(3*fs); subplot(3,1,3); leg = {};
for q = [k1 k0]
  i = round(D.t(q)*fs); [~, fr, P] = eeg_features(v(i-W+1:i), fs); if q == k1, col = c.green; leg{end+1} = 'Focused window'; else, col = c.orange; leg{end+1} = 'Relaxed window'; end
  semilogy(fr, P, 'color', col, 'linewidth', 1.8); hold on;
end
grid on; xlabel('frequency [Hz]'); ylabel('PSD [V^2/Hz]'); legend(leg, 'location', 'eastoutside'); xlim([0 fs/2]); align_axes(fig, 3);
S = save_fig(S, fig, '01_eeg_signal_and_states');
fig = new_fig(10, 5); Z = (D.F - repmat(M.mu, size(D.F,1), 1))./repmat(M.sd, size(D.F,1), 1); imagesc(D.t, 1:13, max(min(Z',3),-3)); colorbar; k = (0:63)'/63; colormap([min(1,2*k) 1-abs(2*k-1)*.75 min(1,2-2*k)]);
set(gca, 'ytick', 1:13, 'yticklabel', strrep(M.names, '_', ' ')); xlabel('time [s]'); title('The 13 standardised features of every window'); S = save_fig(S, fig, '02_eeg_features');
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

%% ===================================================================== MULTICHANNEL EXTENSION (SYNTHETIC)
function r = csp_demo(seed)
% Why more electrodes would help: left/right hand motor imagery with 8 SYNTHETIC channels, common spatial patterns + LDA, 5 folds.
fs = 250; nT = 120; T = 3; nCh = 8; n = T*fs; left = [1 4 6]; right = [2 5 7]; t = (0:n-1)/fs; y = mod(0:nT-1, 2); X = zeros(nCh, n, nT); [q, seed] = noise(nCh^2, seed); mix = 0.35*reshape(q, nCh, nCh) + eye(nCh);
for k = 1:nT
  [z, seed] = noise((2*nCh+1)*n, seed); z = reshape(z, 2*nCh+1, n); src = zeros(nCh, n);
  for ch = 1:nCh
    amp = 1; if (y(k) == 0 && any(ch == left)) || (y(k) == 1 && any(ch == right)), amp = 0.45; elseif ch == 3, amp = 0.78; end
    src(ch,:) = amp*1.6*sin(2*pi*(10 + 0.3*z(nCh+ch,1))*t + 2*pi*z(nCh+ch,2)) + z(ch,:);
  end
  X(:,:,k) = mix*src + 1.2*repmat(z(2*nCh+1,:), nCh, 1);
end
r.one = csp_cv(X, y, 3); r.four = csp_cv(X, y, 1:4); r.eight = csp_cv(X, y, 1:8);
end

function acc = csp_cv(X, y, ch)
n = numel(y); fold = mod(floor((0:n-1)/2), 5); hit = 0; C = zeros(numel(ch), numel(ch), n); for k = 1:n, x = X(ch,:,k); x = x - repmat(mean(x,2), 1, size(x,2)); C(:,:,k) = x*x'/size(x,2); end
for f = 0:4
  te = find(fold == f); tr = find(fold ~= f);
  if numel(ch) == 1, W = 1; else
    C0 = mean(C(:,:,tr(y(tr)==0)), 3); C1 = mean(C(:,:,tr(y(tr)==1)), 3); [V, D] = eig(C0, C0+C1); [~, o] = sort(real(diag(D))); m = min(2, numel(ch)/2); W = real(V(:, [o(1:m); o(end-m+1:end)]));
  end
  F = zeros(n, size(W,2)); for k = 1:n, d = diag(W'*C(:,:,k)*W)'; if numel(ch) > 1, d = d/sum(d); end, F(k,:) = log(d); end
  a = F(tr(y(tr)==0),:); b = F(tr(y(tr)==1),:); m0 = mean(a,1); m1 = mean(b,1); w = (cov(a) + cov(b) + 1e-9*eye(size(F,2)))\(m1-m0)'; pr = (F(te,:)*w - 0.5*(m0+m1)*w)' > 0; hit = hit + sum(pr == (y(te) == 1));
end
acc = 100*hit/n;
end
