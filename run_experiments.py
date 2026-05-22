import argparse
import json
import os
import sys
import time
from vlsi_placement import instances, solve_milp, solve_cpsat, solve_sa

DEFAULT_LIMITS = {'debug': {'milp': 30, 'cpsat': 30, 'sa': 10}, 'medium': {'milp': 90, 'cpsat': 90, 'sa': 30}, 'full': {'milp': 180, 'cpsat': 180, 'sa': 60}}
QUICK_LIMITS = {'debug': {'milp': 10, 'cpsat': 10, 'sa': 5}, 'medium': {'milp': 30, 'cpsat': 30, 'sa': 15}, 'full': {'milp': 60, 'cpsat': 60, 'sa': 30}}
SA_PARAMS = dict(T0=None, T_min=0.1, alpha=0.995, iters_per_T=200, seed=42, autotune_T0=True)


def run_one(instance, limits):
    sep = "=" * 72
    print("\n" + sep)
    print("Инстанс: " + instance.summary())
    print(sep)
    out = {'instance': instance.name, 'n': instance.n, 'total_area': instance.total_area, 'lower_bound_area': instance.lower_bound_area, 'max_dim': instance.max_dim}

    print("\n[MILP] лимит={0}s ...".format(limits['milp']))
    sys.stdout.flush()
    out['milp'] = solve_milp(instance, time_limit=limits['milp'], msg=False)
    m = out['milp']
    print("  -> status={0}  W={1}  LB={2}  time={3:.1f}s  vars={4}  cons={5}".format(
        m['status'], m['objective'], m['lower_bound'], m['time'], m['n_vars'], m['n_cons']))

    print("\n[CP-SAT] лимит={0}s ...".format(limits['cpsat']))
    sys.stdout.flush()
    out['cpsat'] = solve_cpsat(instance, time_limit=limits['cpsat'], msg=False)
    m = out['cpsat']
    print("  -> status={0}  W={1}  LB={2}  time={3:.1f}s".format(
        m['status'], m['objective'], m['lower_bound'], m['time']))

    print("\n[SA] лимит={0}s ...".format(limits['sa']))
    sys.stdout.flush()
    out['sa'] = solve_sa(instance, time_limit=limits['sa'], **SA_PARAMS)
    m = out['sa']
    print("  -> W={0}  time={1:.1f}s  iters={2}  T0={3:.2f}".format(
        m['objective'], m['time'], m['iterations'], m['T0']))

    lbs = [v for v in (out['milp']['lower_bound'], out['cpsat']['lower_bound']) if v is not None]
    best_lb = max(lbs) if lbs else None
    out['best_known_lb'] = best_lb
    objs = [v for v in (out['milp']['objective'], out['cpsat']['objective'], out['sa']['objective']) if v is not None]
    best_ub = min(objs) if objs else None
    out['best_known_ub'] = best_ub
    if best_lb is not None and out['sa']['objective'] is not None:
        out['sa']['gap'] = (out['sa']['objective'] - best_lb) / best_lb * 100.0
    return out


def make_summary(results):
    lines = []
    lines.append("\n" + "=" * 88)
    lines.append("СВОДНАЯ ТАБЛИЦА")
    lines.append("=" * 88)
    header = "{0:<8} {1:>3} {2:<22} {3:>10} {4:>10} {5:>7} {6:>7} {7:<10}".format(
        "Инстанс", "n", "Метод", "W", "LB", "gap %", "t,s", "статус")
    lines.append(header)
    lines.append("-" * 88)
    for r in results:
        for key, label in [('milp', 'MILP (B&C)'), ('cpsat', 'CP-SAT'), ('sa', 'SA (BL-Fill)')]:
            m = r[key]
            obj = m['objective']
            lb = m['lower_bound']
            gap = m['gap']
            obj_s = "{0:.2f}".format(obj) if obj is not None else "  --"
            lb_s = "{0:.2f}".format(lb) if lb is not None else "  --"
            gap_s = "{0:.2f}".format(gap) if gap is not None else "  --"
            lines.append("{0:<8} {1:>3} {2:<22} {3:>10} {4:>10} {5:>7} {6:>7.1f} {7:<10}".format(
                r['instance'], r['n'], label, obj_s, lb_s, gap_s, m['time'], m['status']))
        lines.append('')
    return '\n'.join(lines)


def write_csv(results, filepath):
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write("instance,n,method,solver,status,W,lower_bound,gap_percent,time_sec,time_limit\n")
        for r in results:
            for key in ('milp', 'cpsat', 'sa'):
                m = r[key]
                obj = m['objective']
                lb = m['lower_bound']
                gap = m['gap']
                obj_s = "" if obj is None else str(obj)
                lb_s = "" if lb is None else str(lb)
                gap_s = "" if gap is None else str(gap)
                f.write("{0},{1},{2},{3},{4},{5},{6},{7},{8:.2f},{9}\n".format(
                    r['instance'], r['n'], m['method'], m['solver'], m['status'],
                    obj_s, lb_s, gap_s, m['time'], m['time_limit']))


def write_sa_history_csv(results, filepath):
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write("instance,t_sec,best_W\n")
        for r in results:
            for (t, w) in r['sa']['history']:
                f.write("{0},{1:.4f},{2}\n".format(r['instance'], t, w))


def to_jsonable(obj):
    if isinstance(obj, dict):
        return {k: to_jsonable(v) for k, v in obj.items() if k != 'placement_solver_obj'}
    if isinstance(obj, (list, tuple)):
        return [to_jsonable(v) for v in obj]
    if hasattr(obj, 'item'):
        try:
            return obj.item()
        except Exception:
            return str(obj)
    return obj


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--quick', action='store_true', help='Короткие лимиты времени')
    parser.add_argument('--instances', default='all', help='Список инстансов через запятую (debug,medium,full) или all')
    parser.add_argument('--out', default='results', help='Каталог для результатов')
    args = parser.parse_args()
    limits = QUICK_LIMITS if args.quick else DEFAULT_LIMITS
    if args.instances == 'all':
        chosen = [instances.DEBUG, instances.MEDIUM, instances.FULL]
    else:
        name_to_inst = {'debug': instances.DEBUG, 'medium': instances.MEDIUM, 'full': instances.FULL}
        chosen = [name_to_inst[name] for name in args.instances.split(',')]
    os.makedirs(args.out, exist_ok=True)
    t_total = time.time()
    results = []
    for inst in chosen:
        results.append(run_one(inst, limits[inst.name]))
    print("\nОбщее время: {0:.1f}s".format(time.time() - t_total))
    summary = make_summary(results)
    print(summary)
    with open(os.path.join(args.out, 'summary.txt'), 'w', encoding='utf-8') as f:
        f.write(summary + '\n')
    write_csv(results, os.path.join(args.out, 'summary.csv'))
    write_sa_history_csv(results, os.path.join(args.out, 'sa_history.csv'))
    with open(os.path.join(args.out, 'results.json'), 'w', encoding='utf-8') as f:
        json.dump(to_jsonable(results), f, ensure_ascii=False, indent=2)
    print("\nРезультаты сохранены в " + args.out + "/")


if __name__ == '__main__':
    main()
