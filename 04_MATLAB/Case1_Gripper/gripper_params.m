function p = gripper_params()
%GRIPPER_PARAMS  Parameters of the EEG-controlled gripper (mechanics from the SolidWorks/CadQuery model).
%  Mechanical values are READ from ../03_CAD_SolidWorks/cad_parameters.json so that CAD, MATLAB,
%  Simulink and Python all use the same numbers. Motor/electronics values are design assumptions.
here = fileparts(mfilename('fullpath'));
cad  = jsondecode(fileread(fullfile(here,'..','..','03_CAD_SolidWorks','cad_parameters.json')));
dyn  = cad.dynamics_for_models;
p.R=3.0; p.L=0.8e-3; p.Kt=0.015; p.Ke=p.Kt; p.Jm=1.2e-6; p.bm=2.0e-7;
p.N=100; p.eta=0.70;
p.J_load = dyn.J_load_q_kg_m2;      % kg m^2  (CAD, reflected to q)
p.arm    = dyn.arm_m;         % m       (CAD)
p.q_obj  = dyn.q_obj;         % rad     (CAD)
p.q_max  = dyn.q_max;         % rad     (CAD)
p.b_load=4.0e-3; p.k_spring=0.02; p.tau_coulomb=0.010;
p.k_obj=8.0; p.c_obj=0.05;
p.V_max=6.0; p.I_max=0.60; p.enc = 4800/(2*pi);
p.J_eq = p.Jm + p.J_load/p.N^2;  p.b_eq = p.bm + p.b_load/p.N^2;
p.F_max = p.Kt*p.I_max*p.N*p.eta/p.arm;
end
