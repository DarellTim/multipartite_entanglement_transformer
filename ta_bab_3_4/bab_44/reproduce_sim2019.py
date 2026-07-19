
import numpy as np
import matplotlib.pyplot as plt
from matplotlib import cm
import ta_bab_3_4.bab_44.pqc_descriptors as P


N_SAMPLES = 5000          
N_BINS    = 75            
L_MAX     = 5
SEED      = 2024
CIRCUITS  = list(range(1, 20))
HAAR_Q    = (P.DIM - 2) / (P.DIM + 1)        


STYLE = {1: ('o', 'red'),     2: ('s', 'blue'),  3: ('*', 'black'),
         4: ('D', 'green'),   5: ('p', 'purple')}



def compute():
    rng = np.random.default_rng(SEED)
    haar_p, edges = P.haar_bin_probs(N_BINS)
    expr = {c: {} for c in CIRCUITS}
    ent  = {c: {} for c in CIRCUITS}
    for c in CIRCUITS:
        for L in range(1, L_MAX + 1):
            a = P.sample_states(c, L, N_SAMPLES, rng)
            b = P.sample_states(c, L, N_SAMPLES, rng)
            expr[c][L] = P.expressibility(a, b, haar_p=haar_p, edges=edges)
            ent[c][L]  = float(P.meyer_wallach(a).mean())
        print(f"  circuit {c:2d}: Expr(L1)={expr[c][1]:.4f}  Ent(L1)={ent[c][1]:.3f}")
    return expr, ent



def figure3(expr):
    order = sorted(CIRCUITS, key=lambda c: -expr[c][1])     
    x = np.arange(len(order))
    fig, ax = plt.subplots(figsize=(11, 5))
    for L in range(1, L_MAX + 1):
        m, col = STYLE[L]
        y = [expr[c][L] for c in order]
        ax.scatter(x, y, marker=m, facecolors='none', edgecolors=col, s=70,
                   linewidths=1.3, label=f'L = {L}')
    ax.set_yscale('log')
    ax.set_xticks(x); ax.set_xticklabels(order)
    ax.set_xlabel('Circuit ID'); ax.set_ylabel(r'Expr, $D_{KL}$')
    ax.text(-0.075, 0.97, 'Low\nExpr', transform=ax.transAxes, ha='center', va='top', fontsize=9)
    ax.text(-0.075, 0.03, 'High\nExpr', transform=ax.transAxes, ha='center', va='bottom', fontsize=9)
    ax.legend(loc='center left', bbox_to_anchor=(1.01, 0.5), frameon=False)
    ax.grid(True, which='both', alpha=0.25)

    
    for cid in (15, 13):
        if cid in order:
            ax.axvspan(order.index(cid) - 0.4, order.index(cid) + 0.4, color='paleturquoise', alpha=0.6, zorder=0)

    def add_inset(cid, rect):
        ia = fig.add_axes(rect)
        Ls = range(1, L_MAX + 1)
        ia.plot(list(Ls), [expr[cid][L] for L in Ls], '-', color='gray', lw=1, zorder=1)
        for L in Ls:
            m, col = STYLE[L]
            ia.scatter(L, expr[cid][L], marker=m, facecolors='none', edgecolors=col, s=45, linewidths=1.2)
        ia.set_title(f'Circuit {cid}', fontsize=9)
        ia.set_xlabel('Number of layers, $L$', fontsize=8)
        ia.set_ylabel(r'Expr, $D_{KL}$', fontsize=8)
        ia.tick_params(labelsize=7); ia.set_xticks(list(Ls))
        ymax = max(expr[cid][L] for L in Ls)
        ia.set_ylim(0, ymax * 1.25)
    add_inset(15, [0.30, 0.74, 0.18, 0.22])
    add_inset(13, [0.74, 0.74, 0.18, 0.22])

    fig.subplots_adjust(top=0.70, right=0.86, left=0.08, bottom=0.12)
    fig.savefig('figure3_expressibility.png', dpi=150)
    plt.close(fig)



def figure4(ent):
    order = sorted(CIRCUITS, key=lambda c: ent[c][1])       # ascending Ent at L=1
    x = np.arange(len(order))
    fig, ax = plt.subplots(figsize=(11, 4.6))
    for L in range(1, L_MAX + 1):
        m, col = STYLE[L]
        y = [ent[c][L] for c in order]
        ax.scatter(x, y, marker=m, facecolors='none', edgecolors=col, s=70,
                   linewidths=1.3, label=f'L = {L}')
    ax.axhline(HAAR_Q, ls='--', color='black', lw=1)
    ax.set_xticks(x); ax.set_xticklabels(order)
    ax.set_xlabel('Circuit ID'); ax.set_ylabel(r'Ent, $\langle Q \rangle$')
    ax.set_ylim(-0.03, 1.05)
    ax.text(-0.065, 0.97, 'High\nEnt', transform=ax.transAxes, ha='center', va='top', fontsize=9)
    ax.text(-0.065, 0.03, 'Low\nEnt', transform=ax.transAxes, ha='center', va='bottom', fontsize=9)
    ax.legend(loc='center left', bbox_to_anchor=(1.01, 0.5), frameon=False)
    ax.grid(True, alpha=0.25)
    fig.subplots_adjust(right=0.86, left=0.08, bottom=0.13, top=0.95)
    fig.savefig('figure4_entangling.png', dpi=150)
    plt.close(fig)



def figure6(expr, ent):
    npar = {c: P.n_params(c, 1) for c in CIRCUITS}
    xs = [ent[c][1] for c in CIRCUITS]
    ys = [expr[c][1] for c in CIRCUITS]
    cs = [npar[c] for c in CIRCUITS]
    fig, ax = plt.subplots(figsize=(8, 6))
    sc = ax.scatter(xs, ys, c=cs, cmap='plasma', s=180, edgecolors='k',
                    linewidths=0.8, vmin=min(cs), vmax=max(cs), zorder=3)
    for c, xv, yv in zip(CIRCUITS, xs, ys):
        ax.annotate(str(c), (xv, yv), textcoords='offset points',
                    xytext=(7, 5), fontsize=9, zorder=4)
    ax.set_xlabel(r'Ent, $\langle Q \rangle$'); ax.set_ylabel(r'Expr, $D_{KL}$')
    ax.set_xlim(-0.05, 1.08)
    ax.text(-0.10, 0.97, 'Low\nExpr', transform=ax.transAxes, ha='center', va='top', fontsize=9)
    ax.text(-0.10, 0.03, 'High\nExpr', transform=ax.transAxes, ha='center', va='bottom', fontsize=9)
    ax.text(0.18, -0.10, 'Low Ent', transform=ax.transAxes, ha='center', fontsize=9)
    ax.text(0.82, -0.10, 'High Ent', transform=ax.transAxes, ha='center', fontsize=9)
    cb = fig.colorbar(sc, ax=ax); cb.set_label('Number of parameters')
    ax.grid(True, alpha=0.25)
    fig.subplots_adjust(left=0.13, bottom=0.13, right=1.0, top=0.96)
    fig.savefig('figure6_landscape.png', dpi=150)
    plt.close(fig)



def verify(expr, ent):
    paper = {3:(0.24,0.34),4:(0.13,0.47),5:(0.06,0.41),6:(0.004,0.78),
             7:(0.10,0.33),8:(0.09,0.39),13:(0.05,0.61),14:(0.01,0.66),
             16:(0.26,0.35),17:(0.14,0.45),18:(0.24,0.44),19:(0.08,0.59)}
    print("\nVerification vs paper Table 2 (n=4, L=1):")
    print(f"{'ID':>3} | {'Expr mine':>9} {'Expr paper':>10} | {'Ent mine':>8} {'Ent paper':>9}")
    for c in sorted(paper):
        pe, pq = paper[c]
        print(f"{c:>3} | {expr[c][1]:>9.3f} {pe:>10.3f} | {ent[c][1]:>8.3f} {pq:>9.3f}")


if __name__ == '__main__':
    print(f"Computing descriptors (n=4, samples={N_SAMPLES}, bins={N_BINS}, L=1..{L_MAX})...")
    expr, ent = compute()
    figure3(expr); figure4(ent); figure6(expr, ent)
    verify(expr, ent)
    np.savez('descriptor_data.npz',
             expr={c: dict(expr[c]) for c in CIRCUITS},
             ent={c: dict(ent[c]) for c in CIRCUITS})
    print("\n figure3_expressibility.png, figure4_entangling.png, "
          "figure6_landscape.png, descriptor_data.npz")