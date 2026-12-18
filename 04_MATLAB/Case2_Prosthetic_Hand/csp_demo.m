function res = csp_demo()
% SYNTHETIC multichannel EEG demo (no real multichannel data exists): 2 classes, mu-rhythm ERD with different spatial patterns, 8 channels.
% CSP: solve C1 w = lambda (C1+C2) w; features = log-normalised variance of the filtered signals; LDA by the 2-class formula.
fs = 250; nT = 120; T = 3; nCh = 8; rand('seed',1); randn('seed',1);
left = [1 4 6]; right = [2 5 7];    % C3 CP3 FC3 | C4 CP4 FC4  (channel order C3 C4 Cz CP3 CP4 FC3 FC4 Pz)
t = (0:round(T*fs)-1)/fs; X = zeros(nT, nCh, numel(t)); y = mod(0:nT-1,2); mix = randn(nCh)*0.35 + eye(nCh);
for k = 1:nT
  src = zeros(nCh, numel(t));
  for ch = 1:nCh
    amp = 1; if (y(k)==0 && any(ch==left)) || (y(k)==1 && any(ch==right)), amp = 0.45; elseif ch==3, amp = 0.78; end
    src(ch,:) = amp*1.6*sin(2*pi*(10+0.3*randn)*t + 2*pi*rand) + randn(1,numel(t));
  end
  X(k,:,:) = mix*src + 1.2*repmat(randn(1,numel(t)), nCh, 1);
end
res.acc_single = cv(X, y, 'single', 3); res.acc_csp8 = cv(X, y, 'csp', 1:8); res.acc_csp4 = cv(X, y, 'csp', 1:4);
fprintf('1 channel (Cz): %.2f   CSP 4 ch: %.2f   CSP 8 ch: %.2f   (SYNTHETIC)\n', res.acc_single, res.acc_csp4, res.acc_csp8);
end
function a = cv(X, y, mode, ch)
n = numel(y); idx = randperm(n); folds = mod(0:n-1, 5); acc = zeros(1,5);
for f = 0:4
  te = idx(folds==f); tr = idx(folds~=f);
  if strcmp(mode,'single'), Ftr = lv(X(tr,ch,:)); Fte = lv(X(te,ch,:));
  else
    C1 = cov_mean(X(tr(y(tr)==0),ch,:)); C2 = cov_mean(X(tr(y(tr)==1),ch,:)); [V,D] = eig(C1, C1+C2); [~,o] = sort(diag(D));
    m = min(2, numel(ch)/2); W = V(:, [o(1:m); o(end-m+1:end)]); Ftr = csp_f(X(tr,ch,:), W); Fte = csp_f(X(te,ch,:), W);
  end
  m0 = mean(Ftr(y(tr)==0,:),1); m1 = mean(Ftr(y(tr)==1,:),1); S = cov(Ftr(y(tr)==0,:)) + cov(Ftr(y(tr)==1,:)) + 1e-9*eye(size(Ftr,2));
  w = S\(m1-m0)'; b = -0.5*(m0+m1)*w; pred = (Fte*w + b) > 0; acc(f+1) = mean(pred(:) == y(te)(:));
end
a = mean(acc);
end
function F = lv(X), F = log(squeeze(var(X,0,3))); F = F(:); end
function C = cov_mean(X)
C = 0; for k = 1:size(X,1), x = squeeze(X(k,:,:)); x = x - mean(x,2); C = C + x*x'/size(x,2); end, C = C/size(X,1);
end
function F = csp_f(X, W)
F = zeros(size(X,1), size(W,2)); for k = 1:size(X,1), x = squeeze(X(k,:,:)); x = x - mean(x,2); v = var(W'*x, 0, 2); F(k,:) = log(v/sum(v))'; end
end
