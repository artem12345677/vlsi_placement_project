import math
import time
from typing import Dict
from ortools.sat.python import cp_model
from .instances import Instance

def solve_cpsat(instance: Instance, time_limit: int=300, num_workers: int=4, msg: bool=False) -> Dict:
    blocks = instance.blocks
    n = instance.n
    W_ub = instance.big_M
    W_lb = max(int(math.ceil(instance.lower_bound_area)), instance.max_dim)
    model = cp_model.CpModel()
    W = model.NewIntVar(W_lb, W_ub, 'W')
    x = [model.NewIntVar(0, W_ub, f'x_{i}') for i in range(n)]
    y = [model.NewIntVar(0, W_ub, f'y_{i}') for i in range(n)]
    z = [model.NewBoolVar(f'z_{i}') for i in range(n)]
    nz = [model.NewBoolVar(f'nz_{i}') for i in range(n)]
    x_intervals = []
    y_intervals = []
    for i in range(n):
        w_i, h_i = blocks[i]
        model.Add(nz[i] + z[i] == 1)
        ix_nr = model.NewOptionalIntervalVar(x[i], w_i, x[i] + w_i, nz[i], f'ix_nr_{i}')
        iy_nr = model.NewOptionalIntervalVar(y[i], h_i, y[i] + h_i, nz[i], f'iy_nr_{i}')
        ix_r = model.NewOptionalIntervalVar(x[i], h_i, x[i] + h_i, z[i], f'ix_r_{i}')
        iy_r = model.NewOptionalIntervalVar(y[i], w_i, y[i] + w_i, z[i], f'iy_r_{i}')
        x_intervals.extend([ix_nr, ix_r])
        y_intervals.extend([iy_nr, iy_r])
        model.Add(x[i] + w_i + (h_i - w_i) * z[i] <= W)
        model.Add(y[i] + h_i + (w_i - h_i) * z[i] <= W)
    model.AddNoOverlap2D(x_intervals, y_intervals)
    model.Minimize(W)
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit
    solver.parameters.num_workers = num_workers
    solver.parameters.log_search_progress = msg
    t0 = time.time()
    status_code = solver.Solve(model)
    elapsed = time.time() - t0
    status_name = {cp_model.OPTIMAL: 'Optimal', cp_model.FEASIBLE: 'Feasible', cp_model.INFEASIBLE: 'Infeasible', cp_model.MODEL_INVALID: 'Invalid', cp_model.UNKNOWN: 'Unknown'}.get(status_code, 'Unknown')
    result = {'method': 'CP-SAT', 'solver': 'OR-Tools CP-SAT', 'instance': instance.name, 'n': n, 'status': status_name, 'objective': None, 'lower_bound': None, 'gap': None, 'time': elapsed, 'time_limit': time_limit, 'n_vars': 4 * n + 1, 'placement': None, 'rotations': None}
    if status_code in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        result['objective'] = float(solver.ObjectiveValue())
        result['lower_bound'] = float(solver.BestObjectiveBound())
        if result['objective'] > 0:
            result['gap'] = (result['objective'] - result['lower_bound']) / max(result['objective'], 1e-09) * 100.0
        placement = []
        rots = []
        for i in range(n):
            zi = solver.Value(z[i])
            xi = solver.Value(x[i])
            yi = solver.Value(y[i])
            w_i, h_i = blocks[i]
            wu, hu = (w_i, h_i) if zi == 0 else (h_i, w_i)
            placement.append((xi, yi, wu, hu))
            rots.append(zi)
        result['placement'] = placement
        result['rotations'] = rots
    return result
