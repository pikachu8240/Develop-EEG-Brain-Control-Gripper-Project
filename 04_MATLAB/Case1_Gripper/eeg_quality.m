function reason = eeg_quality(x)
%EEG_QUALITY  'ok' | 'rail' | 'flat' | 'motion'  (same rules as the Python pipeline)
if isempty(x) || any(~isfinite(x)) || min(x) < 0.05 || max(x) > 3.25
  reason = 'rail';
elseif std(x) < 0.002
  reason = 'flat';
elseif (max(x)-min(x)) > 1.0
  reason = 'motion';
else
  reason = 'ok';
end
end
