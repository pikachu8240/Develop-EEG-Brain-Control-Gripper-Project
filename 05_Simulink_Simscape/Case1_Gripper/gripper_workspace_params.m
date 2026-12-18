function gripper_workspace_params()
%GRIPPER_WORKSPACE_PARAMS  Puts the plant parameters in the BASE workspace (Simulink blocks refer to them by name).
here = fileparts(mfilename('fullpath')); addpath(fullfile(here,'..','..','04_MATLAB','Case1_Gripper'));
p = gripper_params(); g = jsondecode(fileread(fullfile(here,'..','..','04_MATLAB','Case1_Gripper','data','gains.json')));
names = fieldnames(p);
for k = 1:numel(names), assignin('base', names{k}, p.(names{k})); end
assignin('base','Kp',g.kp); assignin('base','Ki',g.ki); assignin('base','Kd',g.kd);
assignin('base','q_grasp',0.60); assignin('base','Imax',p.I_max); assignin('base','Vmax',p.V_max);
end
