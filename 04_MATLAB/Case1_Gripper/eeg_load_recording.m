function [v, fs] = eeg_load_recording(file)
%EEG_LOAD_RECORDING  CSV (timestamp_iso, raw, voltage) -> voltage vector and mean sampling rate.
fid = fopen(file,'r'); fgetl(fid);
C = textscan(fid, '%s %f %f', 'Delimiter', ',');  fclose(fid);
ts = C{1}; v = C{3}; ok = ~isnan(v); ts = ts(ok); v = v(ok);
sec = @(s) str2double(s(12:13))*3600 + str2double(s(15:16))*60 + str2double(s(18:end));
dur = sec(ts{end}) - sec(ts{1});  if dur <= 0, dur = dur + 86400; end
fs = (numel(v)-1)/dur;
end
