
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
import ta_bab_3_4.bab_44.pqc_descriptors as P


N_SAMPLES = 5000          
N_BINS    = 75            
L_MAX     = 5
SEED      = 2024
CIRCUITS  = list(range(1, 20))

HAAR_Q1 = P.scott_haar_mean(1)            
HAAR_Q2 = P.scott_haar_mean(2)            


STYLE = {1: ('o', 'red'),   2: ('s', 'blue'),   3: ('*', 'black'),
         4: ('D', 'green'), 5: ('p', 'purple')}


def _layer_series(ax, order, table):
    """Scatter every L series for circuits in `order`; returns nothing."""
    x = np.arange(len(order))
    for L in range(1, L_MAX + 1):
        m, col = STYLE[L]
        y = [table[c][L] for c in order]
        ax.scatter(x, y, marker=m, facecolors='none', edgecolors=col,
                   s=70, linewidths=1.3, label=f'L = {L}')
    ax.set_xticks(x)
    ax.set_xticklabels(order)



def compute_all():
    """Return expr, q1, q2 as nested dicts {circuit: {L: value}}."""
    rng = np.random.default_rng(SEED)
    haar_p, edges = P.haar_bin_probs(N_BINS)
    expr = {c: {} for c in CIRCUITS}
    q1   = {c: {} for c in CIRCUITS}
    q2   = {c: {} for c in CIRCUITS}
    for c in CIRCUITS:
        for L in range(1, L_MAX + 1):
            a = P.sample_states(c, L, N_SAMPLES, rng)
            b = P.sample_states(c, L, N_SAMPLES, rng)
            expr[c][L] = P.expressibility(a, b, haar_p=haar_p, edges=edges)
            states = np.concatenate([a, b], axis=0)        # recycle for Ent
            q1[c][L] = float(P.scott_measure(states, 1).mean())
            q2[c][L] = float(P.scott_measure(states, 2).mean())
        print(f"  circuit {c:2d}:  Expr(L1)={expr[c][1]:.4f}   "
              f"Q1(L1)={q1[c][1]:.3f}   Q2(L1)={q2[c][1]:.3f}")
    return expr, q1, q2



def figure3(expr):
    order = sorted(CIRCUITS, key=lambda c: -expr[c][1])   # ascending Expr
    fig = plt.figure(figsize=(13, 7))
    # top row: two clearly separated inset axes ; bottom row: main plot.
    gs = GridSpec(2, 2, figure=fig, height_ratios=[1.0, 2.7],
                  left=0.07, right=0.86, top=0.95, bottom=0.10,
                  hspace=0.55, wspace=0.22)
    ax_in = [fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1])]
    ax = fig.add_subplot(gs[1, :])

    _layer_series(ax, order, expr)
    ax.set_yscale('log')
    ax.set_xlabel('Circuit ID')
    ax.set_ylabel('Exp')
    ax.text(-0.055, 0.97, 'Low\nExp',  transform=ax.transAxes, ha='center', va='top',    fontsize=9)
    ax.text(-0.055, 0.03, 'High\nExp', transform=ax.transAxes, ha='center', va='bottom', fontsize=9)
    ax.legend(loc='center left', bbox_to_anchor=(1.01, 0.5), frameon=False)
    ax.grid(True, which='both', alpha=0.25)

 
    for cid in (15, 13):
        i = order.index(cid)
        ax.axvspan(i - 0.45, i + 0.45, color='paleturquoise', alpha=0.6, zorder=0)


    for axi, cid in zip(ax_in, (15, 13)):
        Ls = list(range(1, L_MAX + 1))
        axi.plot(Ls, [expr[cid][L] for L in Ls], '-', color='gray', lw=1, zorder=1)
        for L in Ls:
            m, col = STYLE[L]
            axi.scatter(L, expr[cid][L], marker=m, facecolors='none',
                        edgecolors=col, s=55, linewidths=1.2, zorder=2)
        axi.set_title(f'Circuit {cid}', fontsize=10)
        axi.set_xlabel('Number of layers, $L$', fontsize=9)
        axi.set_ylabel('Exp', fontsize=9)
        axi.set_xticks(Ls)
        axi.tick_params(labelsize=8)
        axi.set_ylim(0, max(expr[cid][L] for L in Ls) * 1.25)
        axi.grid(True, alpha=0.25)

    fig.savefig('figure3_expressibility.png', dpi=150)
    plt.close(fig)


def _entangling_figure(table, haar, ylabel, title, fname):
    order = sorted(CIRCUITS, key=lambda c: table[c][1])   # ascending Ent
    fig, ax = plt.subplots(figsize=(12, 4.8))
    fig.subplots_adjust(left=0.10, right=0.85, bottom=0.13, top=0.92)
    _layer_series(ax, order, table)
    ax.axhline(haar, ls='--', color='black', lw=1)
    # Haar label parked at the (empty) top-left, just above the dashed line
    ax.text(0.015, haar, title, transform=ax.get_yaxis_transform(),
            ha='left', va='bottom', fontsize=8)
    ax.set_xlabel('Circuit ID')
    ax.set_ylabel(ylabel)
    ax.set_ylim(-0.03, 1.05)
    ax.text(-0.075, 0.97, 'High', transform=ax.transAxes, ha='center', va='top',    fontsize=9)
    ax.text(-0.075, 0.03, 'Low',  transform=ax.transAxes, ha='center', va='bottom', fontsize=9)
    ax.legend(loc='center left', bbox_to_anchor=(1.01, 0.5), frameon=False)
    ax.grid(True, alpha=0.25)
    fig.savefig(fname, dpi=150)
    plt.close(fig)


def figure4(q1):
    _entangling_figure(q1, HAAR_Q1, r'$Q_1$  (Meyer-Wallach)',
                       r'$Q_{1,\mathrm{Haar}}=14/17$', 'figure4_entangling_Q1.png')


def figure4b(q2):
    _entangling_figure(q2, HAAR_Q2, r'$Q_2$  (Scott order 2)',
                       r'$Q_{2,\mathrm{Haar}}=12/17$', 'figure4b_entangling_Q2.png')



def figure6(expr, q1):
    npar = {c: P.n_params(c, 1) for c in CIRCUITS}
    xs = [q1[c][1] for c in CIRCUITS]
    ys = [expr[c][1] for c in CIRCUITS]
    cs = [npar[c] for c in CIRCUITS]
    fig, ax = plt.subplots(figsize=(8.5, 6.5))
    fig.subplots_adjust(left=0.12, bottom=0.13, right=0.99, top=0.96)
    sc = ax.scatter(xs, ys, c=cs, cmap='plasma', s=170, edgecolors='k',
                    linewidths=0.8, zorder=3)

  
    nudge = {3: (6, -10), 16: (6, 6), 18: (8, 5), 5: (6, -11), 8: (6, 6),
             13: (8, -10), 19: (7, 6)}
    for c, xv, yv in zip(CIRCUITS, xs, ys):
        dx, dy = nudge.get(c, (7, 5))
        ax.annotate(str(c), (xv, yv), textcoords='offset points',
                    xytext=(dx, dy), fontsize=9, zorder=4)

    ax.set_xlabel(r'$Q_1$')
    ax.set_ylabel('Exp')
    ax.set_xlim(-0.05, 1.10)
    ax.text(-0.095, 0.97, 'Low\nExp',  transform=ax.transAxes, ha='center', va='top',    fontsize=9)
    ax.text(-0.095, 0.03, 'High\nExp', transform=ax.transAxes, ha='center', va='bottom', fontsize=9)
    ax.text(0.16, -0.105, 'Low',  transform=ax.transAxes, ha='center', fontsize=9)
    ax.text(0.84, -0.105, 'High', transform=ax.transAxes, ha='center', fontsize=9)
    cb = fig.colorbar(sc, ax=ax, pad=0.02)
    cb.set_label('Number of parameters')
    ax.grid(True, alpha=0.25)
    fig.savefig('figure6_landscape.png', dpi=150)
    plt.close(fig)



def verify(expr, q1):
    paper = {3:(0.24,0.34),4:(0.13,0.47),5:(0.06,0.41),6:(0.004,0.78),
             7:(0.10,0.33),8:(0.09,0.39),13:(0.05,0.61),14:(0.01,0.66),
             16:(0.26,0.35),17:(0.14,0.45),18:(0.24,0.44),19:(0.08,0.59)}
    print("\nVerification vs paper Table 2 (n=4, L=1):")
    print(f"{'ID':>3} | {'Expr mine':>9} {'Expr paper':>10} | {'Q1 mine':>7} {'Q1 paper':>8}")
    for c in sorted(paper):
        pe, pq = paper[c]
        print(f"{c:>3} | {expr[c][1]:>9.3f} {pe:>10.3f} | {q1[c][1]:>7.3f} {pq:>8.3f}")



if __name__ == '__main__':
    print(f"Sampling once per (circuit, L) and computing Expr, Q1, Q2 "
          f"(n=4, samples={N_SAMPLES}, bins={N_BINS}, L=1..{L_MAX})...")
    expr, q1, q2 = compute_all()

    figure3(expr)
    figure4(q1)
    figure4b(q2)
    figure6(expr, q1)
    verify(expr, q1)

    np.savez('all_descriptor_data.npz',
             expr={c: dict(expr[c]) for c in CIRCUITS},
             q1={c: dict(q1[c]) for c in CIRCUITS},
             q2={c: dict(q2[c]) for c in CIRCUITS})
    print("\nSaved: figure3_expressibility.png, figure4_entangling_Q1.png, "
          "figure4b_entangling_Q2.png, figure6_landscape.png, all_descriptor_data.npz")