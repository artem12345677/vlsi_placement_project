import math
import time
from typing import Dict, Optional
import pulp
from .instances import Instance

def _make_solver(name: str, time_limit: int, msg: bool):
    name = name.upper()
    if name == 'HIGHS':
        return pulp.HiGHS(msg=msg, timeLimit=time_limit)
    if name == 'CBC':
        return pulp.PULP_CBC_CMD(msg=msg, timeLimit=time_limit)
    raise ValueError(f'Неизвестный MILP-солвер: {name}')

def solve_milp(instance: Instance, time_limit: int=300, solver_name: str='HIGHS', msg: bool=False) -> Dict:
    blocks = instance.blocks
    n = instance.n
    big_M = instance.big_M
    prob = pulp.LpProblem(f'placement_{instance.name}', pulp.LpMinimize)
    W = pulp.LpVariable('W', lowBound=0)
    x = [pulp.LpVariable(f'x_{i}', lowBound=0) for i in range(n)]
    y = [pulp.LpVariable(f'y_{i}', lowBound=0) for i in range(n)]
    z = [pulp.LpVariable(f'z_{i}', cat='Binary') for i in range(n)]
    pairs = [(i, j) for i in range(n) for j in range(i + 1, n)]
    l = {(i, j): pulp.LpVariable(f'l_{i}_{j}', cat='Binary') for i, j in pairs}
    r = {(i, j): pulp.LpVariable(f'r_{i}_{j}', cat='Binary') for i, j in pairs}
    u = {(i, j): pulp.LpVariable(f'u_{i}_{j}', cat='Binary') for i, j in pairs}
    v = {(i, j): pulp.LpVariable(f'v_{i}_{j}', cat='Binary') for i, j in pairs}

    def tw(i):
        w_i, h_i = blocks[i]
        return w_i + (h_i - w_i) * z[i]

    def th(i):
        w_i, h_i = blocks[i]
        return h_i + (w_i - h_i) * z[i]
    prob += W
    for i in range(n):
        prob += (x[i] + tw(i) <= W, f'fit_x_{i}')
        prob += (y[i] + th(i) <= W, f'fit_y_{i}')
    for i, j in pairs:
        prob += (l[i, j] + r[i, j] + u[i, j] + v[i, j] >= 1, f'sep_{i}_{j}')
        prob += (x[i] + tw(i) - x[j] <= big_M * (1 - l[i, j]), f'left_{i}_{j}')
        prob += (x[j] + tw(j) - x[i] <= big_M * (1 - r[i, j]), f'right_{i}_{j}')
        prob += (y[i] + th(i) - y[j] <= big_M * (1 - u[i, j]), f'below_{i}_{j}')
        prob += (y[j] + th(j) - y[i] <= big_M * (1 - v[i, j]), f'above_{i}_{j}')
    prob += (W >= instance.lower_bound_area, 'area_bound')
    n_vars = len(prob.variables())
    n_cons = len(prob.constraints)
    solver = _make_solver(solver_name, time_limit=time_limit, msg=msg)
    t0 = time.time()
    prob.solve(solver)
    elapsed = time.time() - t0
    status = pulp.LpStatus[prob.status]
    result = {'method': 'MILP (Branch-and-Cut)', 'solver': f'PuLP / {solver_name.upper()}', 'instance': instance.name, 'n': n, 'status': status, 'objective': None, 'lower_bound': None, 'gap': None, 'time': elapsed, 'time_limit': time_limit, 'n_vars': n_vars, 'n_cons': n_cons, 'placement': None, 'rotations': None}
    obj_val = pulp.value(prob.objective)
    has_solution = status in ('Optimal',) or (obj_val is not None and obj_val > instance.lower_bound_area * 0.99)
    if has_solution and obj_val is not None:
        result['objective'] = float(obj_val)
        placement = []
        rots = []
        for i in range(n):
            zi = int(round(z[i].varValue or 0))
            rots.append(zi)
            w_i, h_i = blocks[i]
            wu, hu = (w_i, h_i) if zi == 0 else (h_i, w_i)
            placement.append((float(x[i].varValue or 0), float(y[i].varValue or 0), wu, hu))
        result['placement'] = placement
        result['rotations'] = rots
    if status == 'Optimal' and result['objective'] is not None:
        result['lower_bound'] = result['objective']
        result['gap'] = 0.0
    else:
        result['lower_bound'] = float(instance.lower_bound_area)
        if result['objective'] is not None:
            result['gap'] = (result['objective'] - result['lower_bound']) / max(result['objective'], 1e-09) * 100.0
    return result
