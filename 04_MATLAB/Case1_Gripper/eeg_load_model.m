function M = eeg_load_model()
%EEG_LOAD_MODEL  nearest-centroid model exported by 07_Software_Python/export_matlab_model.py
here = fileparts(mfilename('fullpath'));
fid = fopen(fullfile(here,'data','centroid_model.csv')); fgetl(fid);
C = textscan(fid,'%s %f %f %f %f %f','Delimiter',','); fclose(fid);
M.mu = C{2}'; M.sd = C{3}'; M.cent = [C{4} C{5} C{6}]';      % rows: relaxed, focused, sleepy
end
