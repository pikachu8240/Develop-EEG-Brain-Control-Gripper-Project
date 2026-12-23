function S = case1_exoskeleton_eeg(rec)
%CASE1_EXOSKELETON_EEG  Case 1 hand exoskeleton driven by EEG. One file with the whole chain: run it and read the results folder.
%
%   case1_exoskeleton_eeg                                  uses the recording eeg_20261202_182556
%   case1_exoskeleton_eeg('eeg_20261202_181629')          another recording from the data folder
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
C = eeg_command(D); R = simulate(C, p, D.t(end)+1, []); q1 = metrics(R, p); S = fig_loop(S, R, p, '04_closed_loop_recording', ['Case 1 hand exoskeleton, driven by ' rec]);

%% 4. Safety test: scripted decisions, 1 per second
td = (3:58)'; st = zeros(size(td)); st(td >= 6 & td < 20) = 1; st(td >= 24 & td < 46) = 1; st(td >= 46) = 2; keep = ~(td > 30 & td < 38);     % focused, relaxed, focused + data gap, sleepy
X.t = td(keep); X.grasp = double(st(keep) == 1); X.level = X.grasp; X.lost = X.t >= 41 & X.t < 43;
Q = simulate(X, p, 60, [14 17]); q2 = metrics(Q, p); S = fig_loop(S, Q, p, '05_safety_test', 'Safety test: E-STOP 14-17 s, data gap 30-38 s, signal lost 41-43 s, sleepy from 46 s');
gap = Q.t > 30 & Q.mode == 4; twd = Q.t(find(gap, 1)) - 30; es = Q.t >= 14 & Q.t < 17; tes = Q.t(find(es & all(Q.N < 0.05, 2), 1)) - 14;

%% Results
n = @(k) sum(D.state == k);
write_results(S, 'results.txt', { ...
  'CASE 1 HAND EXOSKELETON - EEG', ...
  sprintf('Recording %s: %d samples at %.2f Hz, %d windows, %d usable', rec, numel(v), fs, numel(D.t), sum(D.ok)), ...
  sprintf('States after debounce: Relaxed %d, Focused %d, Sleepy %d, none %d', n(0), n(1), n(2), sum(isnan(D.state))), ...
  sprintf('Closing commands: %d, time holding the object: %.1f s', q1.nclose, q1.thold), ...
  sprintf('Close command to contact of the four fingers: %.2f s', q1.tclose), ...
  sprintf('Fingertip force: mean while holding %.2f N, peak %.2f N (limit %.1f N)', q1.meanN, q1.peakN, p.N_limit), ...
  sprintf('Peak actuator force: %.1f N, position error RMS in free motion: %.2f mm', q1.peakF, q1.rms), ...
  sprintf('Safety test: watchdog opens %.2f s after the last decision; object released %.2f s after E-STOP; peak force %.2f N', twd, tes, q2.peakN), ...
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
