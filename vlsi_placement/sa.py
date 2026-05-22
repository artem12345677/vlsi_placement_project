import math
import random
import time
from typing import Dict, List, Optional
from .instances import Instance
from .bl_fill import pack_bottom_left

def _neighbor(order: List[int], rotations: List[int], rng: random.Random):
    new_order = order[:]
    new_rot = rotations[:]
    n = len(order)
    move = rng.choice(['swap', 'rotate', 'shift'])
    if move == 'swap':
        i, j = rng.sample(range(n), 2)
        new_order[i], new_order[j] = (new_order[j], new_order[i])
    elif move == 'rotate':
        i = rng.randrange(n)
        new_rot[new_order[i]] = 1 - new_rot[new_order[i]]
    else:
        i = rng.randrange(n)
        j = rng.randrange(n)
        if i != j:
            block = new_order.pop(i)
            new_order.insert(j, block)
    return (new_order, new_rot)

def _autotune_T0(blocks, order, rotations, n_samples: int, rng: random.Random, target_accept: float=0.8) -> float:
    deltas = []
    cur_order, cur_rot = (order[:], rotations[:])
    _, cur_cost = pack_bottom_left(cur_order, cur_rot, blocks)
    for _ in range(n_samples):
        new_order, new_rot = _neighbor(cur_order, cur_rot, rng)
        _, new_cost = pack_bottom_left(new_order, new_rot, blocks)
        d = new_cost - cur_cost
        if d > 0:
            deltas.append(d)
        cur_order, cur_rot, cur_cost = (new_order, new_rot, new_cost)
    if not deltas:
        return 1.0
    avg_pos_delta = sum(deltas) / len(deltas)
    return -avg_pos_delta / math.log(target_accept)

def solve_sa(instance: Instance, time_limit: int=120, T0: Optional[float]=None, T_min: float=0.1, alpha: float=0.995, iters_per_T: int=200, seed: int=42, autotune_T0: bool=True, msg: bool=False) -> Dict:
    rng = random.Random(seed)
    blocks = instance.blocks
    n = instance.n
    order = list(range(n))
    rng.shuffle(order)
    rotations = [rng.randint(0, 1) for _ in range(n)]
    _, current_cost = pack_bottom_left(order, rotations, blocks)
    best_order, best_rot = (order[:], rotations[:])
    best_cost = current_cost
    if T0 is None:
        if autotune_T0:
            T0 = _autotune_T0(blocks, order, rotations, n_samples=100, rng=rng)
        else:
            T0 = 1000.0
    T = T0
    t_start = time.time()
    history = [(0.0, best_cost)]
    accepts = 0
    rejects = 0
    iterations = 0
    while T > T_min and time.time() - t_start < time_limit:
        for _ in range(iters_per_T):
            if time.time() - t_start >= time_limit:
                break
            iterations += 1
            new_order, new_rot = _neighbor(order, rotations, rng)
            _, new_cost = pack_bottom_left(new_order, new_rot, blocks)
            delta = new_cost - current_cost
            if delta <= 0 or rng.random() < math.exp(-delta / T):
                order, rotations = (new_order, new_rot)
                current_cost = new_cost
                accepts += 1
                if current_cost < best_cost:
                    best_cost = current_cost
                    best_order, best_rot = (order[:], rotations[:])
                    history.append((time.time() - t_start, best_cost))
                    if msg:
                        print(f'  [t={time.time() - t_start:6.1f}s, T={T:8.2f}] new best W = {best_cost}')
            else:
                rejects += 1
        T *= alpha
    elapsed = time.time() - t_start
    placement, _ = pack_bottom_left(best_order, best_rot, blocks)
    return {'method': 'Simulated Annealing', 'solver': 'SA (BL-Fill, swap/rotate/shift)', 'instance': instance.name, 'n': n, 'status': 'Heuristic', 'objective': float(best_cost), 'lower_bound': None, 'gap': None, 'time': elapsed, 'time_limit': time_limit, 'iterations': iterations, 'accepts': accepts, 'rejects': rejects, 'final_temp': T, 'T0': T0, 'history': history, 'placement': placement, 'rotations': [best_rot[i] for i in range(n)], 'order': best_order}
