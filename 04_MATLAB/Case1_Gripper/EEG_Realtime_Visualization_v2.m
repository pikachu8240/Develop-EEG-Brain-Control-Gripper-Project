%% EEG_Realtime_Visualization_v2.m
% Real-time plot + band powers for the v2 firmware ("<micros>,<raw>" lines at 115200 baud).
% STATUS: not run in the authoring environment (no MATLAB / no hardware). Check `fs` printed at start.
clc; clear; close all;

% ---- settings --------------------------------------------------------------
baud   = 115200;
fs     = 250;                 % must match PERIOD_US in the firmware
win_s  = 5;                   % plot window [s]
lsb_V  = 0.125e-3;            % ADS1115 GAIN_ONE: 0.125 mV per count
ports  = serialportlist("available");
assert(~isempty(ports), "No serial port found - plug in the Arduino.");
port   = ports(end);          % or set manually, e.g. "COM5" or "/dev/cu.usbmodem214101"

s = serialport(port, baud);
configureTerminator(s, "LF");
flush(s);

% ---- filters (valid because fs = 250 Hz >> 2*50 Hz) -----------------------
[bB, aB] = butter(2, [0.5 40]/(fs/2), 'bandpass');
[bN, aN] = iirnotch(50/(fs/2), (50/(fs/2))/30);          % 50 Hz mains notch
bands = struct('delta',[0.5 4],'theta',[4 8],'alpha',[8 12],'beta',[13 30]);

N   = fs*win_s;
buf = zeros(1, N);
tt  = linspace(-win_s, 0, N);

fig = figure('Name','EEG v2');
subplot(2,1,1); hL = plot(tt, buf); grid on; xlabel('time [s]'); ylabel('EEG [V] (filtered)'); title('Live EEG');
subplot(2,1,2); hB = bar(zeros(1,4)); set(gca,'XTickLabel',{'delta','theta','alpha','beta'}); ylabel('relative power'); ylim([0 1]);

t0 = []; n = 0; raw_hist = zeros(1, N);
disp('Streaming...  close the figure to stop.');
while ishandle(fig)
    ln = readline(s);
    v  = sscanf(ln, '%f,%f');
    if numel(v) ~= 2, continue; end
    n = n + 1;
    if isempty(t0), t0 = v(1); end
    raw_hist = [raw_hist(2:end), v(2)];
    if mod(n, 25) == 0                                   % refresh ~10x per second
        x = raw_hist * lsb_V;
        x = filtfilt(bN, aN, filtfilt(bB, aB, x - mean(x)));
        set(hL, 'YData', x);
        [pxx, f] = pwelch(x, hamming(2*fs), fs, [], fs);
        p = structfun(@(b) trapz(f(f>=b(1)&f<b(2)), pxx(f>=b(1)&f<b(2))), bands);
        set(hB, 'YData', p'/sum(p));
        drawnow limitrate;
    end
end
fprintf('Measured average rate: %.1f Hz\n', n / ((v(1)-t0)*1e-6));
clear s;
