function D = eeg_decisions(v, fs, M)
%EEG_DECISIONS  Sliding 3 s window / 1 s hop -> debounced state (0 Relaxed, 1 Focused, 2 Sleepy).
%  D: struct array with t, state (NaN = none yet), raw, conf, quality, signal_lost.
W = round(3*fs); H = max(1, round(1*fs)); confirm = 3; minconf = 0.5; lost_after = 5;
state = NaN; cand = NaN; candn = 0; bad = 0; D = struct('t',{},'state',{},'raw',{},'conf',{},'quality',{},'signal_lost',{});
for s = 1:H:(numel(v)-W+1)
  w = v(s:s+W-1); q = eeg_quality(w); k = numel(D)+1;
  D(k).t = (s+W-1)/fs; D(k).quality = q; D(k).raw = NaN; D(k).conf = 0;
  if ~strcmp(q,'ok')
    bad = bad+1; cand = NaN; candn = 0;
  else
    bad = 0; f = eeg_features(w, fs);
    [r, conf] = eeg_classify(f, M); D(k).raw = r; D(k).conf = conf;
    if conf >= minconf
      if r == state, cand = NaN; candn = 0;
      elseif r == cand, candn = candn+1; if candn >= confirm, state = r; cand = NaN; candn = 0; end
      else, cand = r; candn = 1; end
    end
  end
  if bad >= lost_after, state = NaN; end   % V9: forget the old state after a dropout
  D(k).state = state; D(k).signal_lost = bad >= lost_after;
end
end
