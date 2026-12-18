function P = prosthesis_params()
% CASE 2 (concept) parameters of the tendon-driven prosthetic hand. Values marked ASSUMED are design assumptions (nothing built).
P.names = {'idx','mid','rng','lit'};
P.L     = [45 25 20; 50 30 22; 45 28 21; 36 20 18]*1e-3;          % phalanx lengths [m]  (CAD: build_prosthesis.py)
P.grasp = [38 35 40; 39 50 53; 38 39 46; 38 15 20];               % grasp posture [deg] (OpenSim power grasp)
P.r     = [8 6 5]*1e-3;                                           % ASSUMED tendon moment arms MCP/PIP/DIP [m]
P.k     = [0.020 0.015 0.010];                                    % ASSUMED return spring [N.m/rad]
P.rs    = 6e-3;                                                   % ASSUMED spool radius [m]
P.eta_t = 0.80;                                                   % ASSUMED tendon efficiency
P.Kc    = 80000;                                                  % ASSUMED total contact stiffness after touch [N/m]
P.Ftip  = 5;                                                      % requirement: fingertip force [N]
P.N = 100; P.eta_g = 0.70;                                        % ASSUMED gearbox
P.R = 2.2; P.L_m = 1.0e-3; P.Kt = 0.03; P.Jm = 2e-6; P.bm = 2e-7; % ASSUMED motor (larger class than Case 1)
P.Imax = 1.0; P.Vmax = 6;
P.s_contact = 0.80;                                               % ASSUMED: tips touch a 40 mm object at 80 % of the posture
end
