function f = eeg_features(x, fs)
%EEG_FEATURES  13 scale-free features of one EEG window. Pure MATLAB (no toolboxes): own Welch PSD.
%  Order = FEATURE_NAMES of the Python package.
x = x(:);  n = numel(x);
t = (0:n-1)'; c = polyfit(t, x, 1); x = x - polyval(c, t);          % linear detrend
nper = min(n, max(16, round(2*fs))); step = floor(nper/2);
w = 0.5 - 0.5*cos(2*pi*(0:nper-1)'/nper);                            % periodic Hann (scipy default)
nseg = floor((n-nper)/step)+1; P = zeros(floor(nper/2)+1,1);
for k = 1:nseg
  s = x((k-1)*step + (1:nper)) .* w;  S = abs(fft(s)).^2;
  P = P + S(1:floor(nper/2)+1);
end
P = P/nseg/(fs*sum(w.^2));  P(2:end-1) = 2*P(2:end-1);              % one-sided density
fr = (0:floor(nper/2))' * fs/nper;  df = fr(2)-fr(1);
nyq = fs/2; bands = struct('delta',[0.5 4],'theta',[4 8],'alpha',[8 12],'beta',[13 min(30,0.9*nyq)]);
keep = fr >= 0.5 & fr <= bands.beta(2);
fa = mod(50,fs); fa = min(fa, fs-fa);                                % mains alias, excluded
if fa > 0.3 && fa < nyq-0.2, keep = keep & ~(fr >= fa-0.7 & fr <= fa+0.7); end
bp = @(b) sum(P(keep & fr >= b(1) & fr < b(2)))*df;
d = bp(bands.delta); th = bp(bands.theta); a = bp(bands.alpha); b = bp(bands.beta);
tot = sum(P(keep))*df + 1e-18;
pn = P(keep)/(sum(P(keep))+1e-18); fk = fr(keep); cs = cumsum(pn);
idx = find(cs >= 0.9, 1, 'first'); if isempty(idx), idx = numel(pn); end
dx = diff(x); ddx = diff(x,2);
vx = var(x)+1e-18; vdx = var(dx)+1e-18; vddx = var(ddx)+1e-18;
mob = sqrt(vdx/vx); cpx = sqrt(vddx/vdx)/mob;
zcr = mean(diff(double(x<0)) ~= 0);
m2 = mean((x-mean(x)).^2); m4 = mean((x-mean(x)).^4); kur = m4/m2^2 - 3;
e = 1e-12;
f = [d/tot, th/tot, a/tot, b/tot, ...
     log10((th+e)/(a+e)), log10((b+e)/(a+e)), log10((b+e)/(a+th+e)), ...
     -sum(pn.*log(pn+1e-18))/log(max(numel(pn),2)), fk(idx), mob, cpx, zcr, kur];
end
