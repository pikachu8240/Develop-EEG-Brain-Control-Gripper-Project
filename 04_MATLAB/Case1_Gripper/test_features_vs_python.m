%TEST_FEATURES_VS_PYTHON  MATLAB features of the first 5 windows of a recording vs Python's features.csv
here = fileparts(mfilename('fullpath')); addpath(here);
rec = 'eeg_20261202_171824';
[v, fs] = eeg_load_recording(fullfile(here,'..','..','09_Data','raw_recordings',[rec '.csv']));
fid = fopen(fullfile(here,'..','..','09_Data','processed','features.csv')); hdr = strsplit(fgetl(fid),','); 
lines = {}; while true, l = fgetl(fid); if ~ischar(l), break; end; lines{end+1} = l; end; fclose(fid);
names = {'rel_delta','rel_theta','rel_alpha','rel_beta','log_theta_alpha','log_beta_alpha','log_engagement','spec_entropy','sef90','hjorth_mobility','hjorth_complexity','zcr','kurtosis'};
col = cellfun(@(n) find(strcmp(hdr,n)), names); mx = 0;
W = round(3*fs); H = round(1*fs);
for k = 0:4
  c = strsplit(lines{k+1}, ','); py = cellfun(@str2double, c(col));
  x = v(k*H+1 : k*H+W); f = eeg_features(x, fs);
  mx = max(mx, max(abs(f - py)));
  if k==0, disp([f; py]); end
end
fprintf('max abs difference MATLAB vs Python (5 windows, 13 features) = %.3g\n', mx);
