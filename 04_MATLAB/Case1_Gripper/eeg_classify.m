function [state, conf] = eeg_classify(f, M)
%EEG_CLASSIFY  nearest centroid in standardised feature space; conf = softmax(-d^2/2) of the winner.
z = (f - M.mu)./M.sd;  d2 = sum((M.cent - z).^2, 2);
p = exp(-0.5*(d2 - min(d2))); p = p/sum(p);
[conf, i] = max(p); state = i-1;
end
