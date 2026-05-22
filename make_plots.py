import json
import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as patches

def main():
    os.makedirs('results/figures', exist_ok=True)
    with open('results/results.json') as f:
        results = json.load(f)
    by_name = {r['instance']: r for r in results}
    full = by_name['full']
    hist = full['sa']['history']
    ts = [t for t, _ in hist]
    ws = [w for _, w in hist]
    lb = full['cpsat']['lower_bound']
    cpsat_obj = full['cpsat']['objective']
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.step(ts, ws, where='post', linewidth=2, label='Лучшее найденное $\\hat W$ (SA)')
    if lb is not None:
        ax.axhline(lb, color='red', linestyle='--', linewidth=1.2, label=f'Нижняя оценка (CP-SAT) = {int(lb)}')
    if cpsat_obj is not None:
        ax.axhline(cpsat_obj, color='green', linestyle=':', linewidth=1.2, label=f'CP-SAT, найденное $\\hat W$ = {int(cpsat_obj)}')
    ax.scatter([ts[0]], [ws[0]], s=60, zorder=5, color='black', label=f'Начальное $\\hat W$ = {ws[0]}')
    ax.scatter([ts[-1]], [ws[-1]], s=60, zorder=5, color='red', marker='*', label=f'Финальное $\\hat W$ = {ws[-1]}')
    ax.set_xlabel('Время, сек')
    ax.set_ylabel('Лучшее найденное $\\hat W$')
    ax.set_title('Сходимость SA на полном инстансе LIU (n = 33)')
    ax.grid(True, alpha=0.3)
    ax.legend(loc='upper right')
    fig.tight_layout()
    fig.savefig('results/figures/fig1_sa_convergence.png', dpi=130)
    plt.close(fig)
    instance_order = ['debug', 'medium', 'full']
    method_keys = ['milp', 'cpsat', 'sa']
    method_labels = ['MILP', 'CP-SAT', 'SA']
    colors = ['#1f77b4', '#ff7f0e', '#2ca02c']
    fig, ax = plt.subplots(figsize=(10, 5.5))
    bar_w = 0.25
    x_positions = list(range(len(instance_order)))
    for i, (mk, ml, col) in enumerate(zip(method_keys, method_labels, colors)):
        ws_bar = []
        for inst in instance_order:
            r = by_name[inst]
            obj = r[mk]['objective']
            ws_bar.append(obj if obj is not None else 0)
        positions = [xp + (i - 1) * bar_w for xp in x_positions]
        bars = ax.bar(positions, ws_bar, width=bar_w, label=ml, color=col)
        for b, w in zip(bars, ws_bar):
            if w > 0:
                ax.annotate(f'{w:.0f}', xy=(b.get_x() + b.get_width() / 2, w), ha='center', va='bottom', fontsize=9)
            else:
                ax.annotate('—', xy=(b.get_x() + b.get_width() / 2, max(ws_bar) * 0.05 if max(ws_bar) > 0 else 1), ha='center', va='bottom', fontsize=12, color='gray')
    for idx, inst in enumerate(instance_order):
        r = by_name[inst]
        lbs = [r[mk]['lower_bound'] for mk in method_keys if r[mk]['lower_bound'] is not None]
        if lbs:
            best_lb = max(lbs)
            ax.hlines(best_lb, idx - 0.5, idx + 0.5, colors='red', linestyles='dashed', linewidth=1.2)
    ax.set_xticks(x_positions)
    ax.set_xticklabels(["{0}\n(n = {1})".format(n, by_name[n]['n']) for n in instance_order])
    ax.set_ylabel('$\\hat W$ — сторона ограничивающего квадрата')
    ax.set_title('Сравнение методов: $\\hat W$ по инстансам и методам\n(красные пунктирные линии — лучшая известная нижняя оценка)')
    ax.grid(True, axis='y', alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig('results/figures/fig2_methods_comparison.png', dpi=130)
    plt.close(fig)
    full = by_name['full']
    best = None
    best_w = None
    for mk, ml in zip(method_keys, method_labels):
        if full[mk]['objective'] is not None and full[mk]['placement'] is not None:
            if best_w is None or full[mk]['objective'] < best_w:
                best_w = full[mk]['objective']
                best = (mk, ml, full[mk])
    if best:
        mk, ml, m = best
        fig, ax = plt.subplots(figsize=(7, 7))
        for i, (x, y, w, h) in enumerate(m['placement']):
            rect = patches.Rectangle((x, y), w, h, linewidth=0.7, edgecolor='black', facecolor='steelblue', alpha=0.55)
            ax.add_patch(rect)
            ax.text(x + w / 2, y + h / 2, str(i + 1), ha='center', va='center', fontsize=7, color='black')
        W = m['objective']
        ax.add_patch(patches.Rectangle((0, 0), W, W, linewidth=1.5, edgecolor='red', facecolor='none', linestyle='--'))
        ax.set_xlim(-50, W + 50)
        ax.set_ylim(-50, W + 50)
        ax.set_aspect('equal')
        ax.set_title(f'Лучшее размещение на полном инстансе ({ml}, $\\hat W = {int(W)}$)')
        ax.grid(True, alpha=0.3)
        fig.tight_layout()
        fig.savefig('results/figures/fig3_best_placement_full.png', dpi=130)
        plt.close(fig)
    print('Графики сохранены в results/figures/')
if __name__ == '__main__':
    main()
