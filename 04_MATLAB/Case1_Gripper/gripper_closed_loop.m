function R = gripper_closed_loop(dt_dec, st_dec, lost_dec, t_end, gains, p, varargin)
%GRIPPER_CLOSED_LOOP  EEG decisions -> supervisor -> set-point shaper -> PID -> current-limited driver -> plant.
%  Direct port of eegbio/{controller,actuator,simulation}.py (1 kHz control, 0.1 ms plant step).
%  dt_dec,st_dec,lost_dec : time [s], state (0/1/2/NaN), signal-lost flag of every decision
%  gains = [kp ki kd];  options: 'object',true|false  'estop',[t_on t_off]
o = struct('object',true,'estop',[inf inf]); for k=1:2:numel(varargin), o.(varargin{k}) = varargin{k+1}; end
DT = 1e-3; nsub = 10; h = DT/nsub; n = round(t_end/DT);
kp=gains(1); ki=gains(2); kd=gains(3);
q_open=0; q_grasp=0.60; f_limit=7.0; wd=2.5;
% states
i=0; w=0; th=0; force=0;                       % plant
I=0; dstate=0; yprev=NaN; izone=0.10; nfilt=50;% PID
rr=0; rf=0; vmax=1.5; tau_s=0.08;              % shaper
base=q_open; backoff=0; mode='init'; eegmode='init'; last_t=0; lost=false;
prev_tgt = base; di = 1; nd = numel(dt_dec);
m = floor(n/10); R.t=zeros(m,1); R.q=R.t; R.ref=R.t; R.force=R.t; R.i=R.t; R.V=R.t; R.target=R.t; R.mode=cell(m,1);
for k = 0:n-1
  t = k*DT; new = false; stn = NaN; ln = false;
  while di <= nd && dt_dec(di) <= t, new = true; stn = st_dec(di); ln = lost_dec(di); di = di+1; end
  % ---- supervisor
  if new
    last_t = t; lost = ln;
    if ~isnan(stn)
      if stn==2, base=q_open; eegmode='DROWSY-RELEASE';
      elseif stn==1, base=q_grasp; eegmode='GRASP';
      else, base=q_open; eegmode='OPEN'; end
    end
  end
  if t >= o.estop(1) && t < o.estop(2), mode='E-STOP'; base=q_open;
  elseif (t-last_t) > wd && t > wd,     mode='WATCHDOG'; base=q_open;
  elseif lost,                          mode='SIGNAL-LOST'; base=q_open;
  else, mode = eegmode; end
  if force > f_limit, backoff = backoff + 0.5*DT;
  elseif force < 0.8*f_limit, backoff = max(0, backoff - 0.25*DT); end
  if backoff > 0 && strcmp(mode,'GRASP'), mode='GRASP-FORCE-LIMIT'; end
  tgt = max(q_open, base - backoff);
  if abs(tgt-prev_tgt) > 0.05, I = 0; end
  prev_tgt = tgt;
  % ---- shaper
  rr = rr + min(max(tgt-rr, -vmax*DT), vmax*DT);  rf = rf + (rr-rf)*DT/tau_s;
  % ---- PID (derivative on measurement, clamping + integral separation)
  q = th/p.N; y = round(q*p.enc)/p.enc; e = rf - y;
  if isnan(yprev), yprev = y; end
  a = nfilt*DT/(1+nfilt*DT); dstate = dstate + a*((y-yprev)/DT - dstate); yprev = y;
  uun = kp*e + I - kd*dstate; u = min(max(uun,-p.V_max),p.V_max);
  sat_hint = abs(i) >= 0.95*p.I_max;
  sat = ((u ~= uun) && sign(e)==sign(uun)) || (sat_hint && sign(e)*sign(I+1e-12) >= 0 && abs(e) > 0.02);
  if ~sat && abs(e) < izone, I = min(max(I + DT*ki*e,-2),2); end
  % ---- plant
  for s = 1:nsub
    lo = p.Ke*w - p.R*p.I_max; hi = p.Ke*w + p.R*p.I_max;
    V = min(max(u,lo),hi); V = min(max(V,-p.V_max),p.V_max);
    q = th/p.N; qd = w/p.N;
    tau = p.k_spring*q + p.tau_coulomb*tanh(qd/0.02); force = 0;
    if o.object && q > p.q_obj
      tc = p.k_obj*(q-p.q_obj) + p.c_obj*max(qd,0); tau = tau + tc; force = tc/p.arm;
    end
    if q > p.q_max, tau = tau + 300*(q-p.q_max) + 2*qd; elseif q < 0, tau = tau + 300*q + 2*qd; end
    i = i + h*(V - p.R*i - p.Ke*w)/p.L;
    w = w + h*((p.Kt*i - p.b_eq*w - tau/(p.N*p.eta))/p.J_eq);
    th = th + h*w;
  end
  if mod(k,10)==0
    j = k/10+1; if j<=m
      R.t(j)=t; R.q(j)=th/p.N; R.ref(j)=rf; R.force(j)=force; R.i(j)=i; R.V(j)=u; R.target(j)=tgt; R.mode{j}=mode;
    end
  end
end
end
