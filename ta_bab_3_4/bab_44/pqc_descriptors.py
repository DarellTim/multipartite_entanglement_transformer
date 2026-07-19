

import numpy as np

N_QUBITS = 4
DIM = 2 ** N_QUBITS          # 16
HAAR_N = DIM                 # N in p_Haar(F) = (N-1)(1-F)^(N-2)


# 1-qubit gate matrices 

def _rx(t):
    c, s = np.cos(t / 2), np.sin(t / 2)
    U = np.zeros(t.shape + (2, 2), dtype=complex)
    U[..., 0, 0] = c;          U[..., 0, 1] = -1j * s
    U[..., 1, 0] = -1j * s;    U[..., 1, 1] = c
    return U

def _ry(t):
    c, s = np.cos(t / 2), np.sin(t / 2)
    U = np.zeros(t.shape + (2, 2), dtype=complex)
    U[..., 0, 0] = c;  U[..., 0, 1] = -s
    U[..., 1, 0] = s;  U[..., 1, 1] = c
    return U

def _rz(t):
    U = np.zeros(t.shape + (2, 2), dtype=complex)
    U[..., 0, 0] = np.exp(-1j * t / 2)
    U[..., 1, 1] = np.exp(1j * t / 2)
    return U

_H = (1 / np.sqrt(2)) * np.array([[1, 1], [1, -1]], dtype=complex)
_X = np.array([[0, 1], [1, 0]], dtype=complex)
_Z = np.array([[1, 0], [0, -1]], dtype=complex)
_I2 = np.eye(2, dtype=complex)



# Batched statevector engine.  State shape: (B, 2**n).  Batch = #samples.
# Qubit q corresponds to bit position q (q=0 least significant).

class State:
    def __init__(self, B, n=N_QUBITS):
        self.B, self.n = B, n
        self.psi = np.zeros((B, 2 ** n), dtype=complex)
        self.psi[:, 0] = 1.0           # |0...0>

    # single-qubit gate; U is (2,2) or (B,2,2)
    def g1(self, U, q):
        n, B = self.n, self.B
        if U.ndim == 2:
            U = np.broadcast_to(U, (B, 2, 2))
        t = self.psi.reshape((B,) + (2,) * n)
        ax = n - 1 - q + 1                       # +1 for the batch axis
        t = np.moveaxis(t, ax, 1)
        shp = t.shape
        t = t.reshape(B, 2, -1)
        t = np.einsum('bij,bjk->bik', U, t)
        t = t.reshape(shp)
        t = np.moveaxis(t, 1, ax)
        self.psi = t.reshape(B, -1)

    # controlled-U: control c, target tq; U is (2,2) or (B,2,2)
    def cg(self, U, c, tq):
        n, B = self.n, self.B
        if U.ndim == 2:
            U = np.broadcast_to(U, (B, 2, 2))
        # 4x4 controlled op on (c, tq) with basis order |c tq>
        U4 = np.zeros((B, 4, 4), dtype=complex)
        U4[:, 0, 0] = 1.0
        U4[:, 1, 1] = 1.0
        U4[:, 2:, 2:] = U
        t = self.psi.reshape((B,) + (2,) * n)
        axc = n - 1 - c + 1
        axt = n - 1 - tq + 1
        t = np.moveaxis(t, [axc, axt], [1, 2])
        shp = t.shape
        t = t.reshape(B, 4, -1)
        t = np.einsum('bij,bjk->bik', U4, t)
        t = t.reshape(shp)
        t = np.moveaxis(t, [1, 2], [axc, axt])
        self.psi = t.reshape(B, -1)

    # convenience wrappers (theta: (B,) arrays)
    def rx(self, th, q): self.g1(_rx(th), q)
    def ry(self, th, q): self.g1(_ry(th), q)
    def rz(self, th, q): self.g1(_rz(th), q)
    def h(self, q):      self.g1(_H, q)
    def cx(self, c, t):  self.cg(_X, c, t)
    def cz(self, c, t):  self.cg(_Z, c, t)
    def crx(self, th, c, t): self.cg(_rx(th), c, t)
    def crz(self, th, c, t): self.cg(_rz(th), c, t)



# The 19 circuit templates (single-qubit RX,RY,RZ are parameterized).
# Each builder consumes theta column-by-column (theta shape (B, n_params)).

def _c1(s, th, L):
    k = 0
    for _ in range(L):
        for i in range(4): s.rx(th[:, k], i); k += 1
        for i in range(4): s.rz(th[:, k], i); k += 1

def _c2(s, th, L):
    k = 0
    for _ in range(L):
        for i in range(4): s.rx(th[:, k], i); k += 1
        for i in range(4): s.rz(th[:, k], i); k += 1
        s.cx(3, 2); s.cx(2, 1); s.cx(1, 0)

def _c3(s, th, L):
    k = 0
    for _ in range(L):
        for i in range(4): s.rx(th[:, k], i); k += 1
        for i in range(4): s.rz(th[:, k], i); k += 1
        s.crz(th[:, k], 3, 2); k += 1
        s.crz(th[:, k], 2, 1); k += 1
        s.crz(th[:, k], 1, 0); k += 1

def _c4(s, th, L):
    k = 0
    for _ in range(L):
        for i in range(4): s.rx(th[:, k], i); k += 1
        for i in range(4): s.rz(th[:, k], i); k += 1
        s.crx(th[:, k], 3, 2); k += 1
        s.crx(th[:, k], 2, 1); k += 1
        s.crx(th[:, k], 1, 0); k += 1

def _c5(s, th, L):
    k = 0
    for _ in range(L):
        for i in range(4): s.rx(th[:, k], i); k += 1
        for i in range(4): s.rz(th[:, k], i); k += 1
        for j in range(4):
            for i in range(4):
                if i != j:
                    s.crz(th[:, k], 3 - j, 3 - i); k += 1
        for i in range(4): s.rx(th[:, k], i); k += 1
        for i in range(4): s.rz(th[:, k], i); k += 1

def _c6(s, th, L):
    k = 0
    for _ in range(L):
        for i in range(4): s.rx(th[:, k], i); k += 1
        for i in range(4): s.rz(th[:, k], i); k += 1
        for j in range(4):
            for i in range(4):
                if i != j:
                    s.crx(th[:, k], 3 - j, 3 - i); k += 1
        for i in range(4): s.rx(th[:, k], i); k += 1
        for i in range(4): s.rz(th[:, k], i); k += 1

def _c7(s, th, L):
    k = 0
    for _ in range(L):
        for i in range(4): s.rx(th[:, k], i); k += 1
        for i in range(4): s.rz(th[:, k], i); k += 1
        s.crz(th[:, k], 1, 0); k += 1
        s.crz(th[:, k], 3, 2); k += 1
        for i in range(4): s.rx(th[:, k], i); k += 1
        for i in range(4): s.rz(th[:, k], i); k += 1
        s.crz(th[:, k], 2, 1); k += 1

def _c8(s, th, L):
    k = 0
    for _ in range(L):
        for i in range(4): s.rx(th[:, k], i); k += 1
        for i in range(4): s.rz(th[:, k], i); k += 1
        s.crx(th[:, k], 1, 0); k += 1
        s.crx(th[:, k], 3, 2); k += 1
        for i in range(4): s.rx(th[:, k], i); k += 1
        for i in range(4): s.rz(th[:, k], i); k += 1
        s.crx(th[:, k], 2, 1); k += 1

def _c9(s, th, L):
    k = 0
    for _ in range(L):
        for i in range(4): s.h(i)
        s.cz(3, 2); s.cz(2, 1); s.cz(1, 0)
        for i in range(4): s.rx(th[:, k], i); k += 1

def _c10(s, th, L):
    k = 0
    for i in range(4): s.ry(th[:, k], i); k += 1
    for _ in range(L):
        s.cz(3, 2); s.cz(2, 1); s.cz(1, 0); s.cz(3, 0)
        for i in range(4): s.ry(th[:, k], i); k += 1

def _c11(s, th, L):
    k = 0
    for _ in range(L):
        for i in range(4): s.ry(th[:, k], i); k += 1
        for i in range(4): s.rz(th[:, k], i); k += 1
        s.cx(1, 0); s.cx(3, 2)
        s.ry(th[:, k], 1); k += 1
        s.ry(th[:, k], 2); k += 1
        s.rz(th[:, k], 1); k += 1
        s.rz(th[:, k], 2); k += 1
        s.cx(2, 1)

def _c12(s, th, L):
    k = 0
    for _ in range(L):
        for i in range(4): s.ry(th[:, k], i); k += 1
        for i in range(4): s.rz(th[:, k], i); k += 1
        s.cz(1, 0); s.cz(3, 2)
        s.ry(th[:, k], 1); k += 1
        s.ry(th[:, k], 2); k += 1
        s.rz(th[:, k], 1); k += 1
        s.rz(th[:, k], 2); k += 1
        s.cz(2, 1)

def _c13(s, th, L):
    k = 0
    for _ in range(L):
        for i in range(4): s.ry(th[:, k], i); k += 1
        s.crz(th[:, k], 3, 0); k += 1
        s.crz(th[:, k], 2, 3); k += 1
        s.crz(th[:, k], 1, 2); k += 1
        s.crz(th[:, k], 0, 1); k += 1
        for i in range(4): s.ry(th[:, k], i); k += 1
        s.crz(th[:, k], 3, 2); k += 1
        s.crz(th[:, k], 0, 3); k += 1
        s.crz(th[:, k], 1, 0); k += 1
        s.crz(th[:, k], 2, 1); k += 1

def _c14(s, th, L):
    k = 0
    for _ in range(L):
        for i in range(4): s.ry(th[:, k], i); k += 1
        s.crx(th[:, k], 3, 0); k += 1
        s.crx(th[:, k], 2, 3); k += 1
        s.crx(th[:, k], 1, 2); k += 1
        s.crx(th[:, k], 0, 1); k += 1
        for i in range(4): s.ry(th[:, k], i); k += 1
        s.crx(th[:, k], 3, 2); k += 1
        s.crx(th[:, k], 0, 3); k += 1
        s.crx(th[:, k], 1, 0); k += 1
        s.crx(th[:, k], 2, 1); k += 1

def _c15(s, th, L):
    k = 0
    for _ in range(L):
        for i in range(4): s.ry(th[:, k], i); k += 1
        s.cx(3, 0); s.cx(2, 3); s.cx(1, 2); s.cx(0, 1)
        for i in range(4): s.ry(th[:, k], i); k += 1
        s.cx(3, 2); s.cx(0, 3); s.cx(1, 0); s.cx(2, 1)

def _c16(s, th, L):
    k = 0
    for _ in range(L):
        for i in range(4): s.rx(th[:, k], i); k += 1
        for i in range(4): s.rz(th[:, k], i); k += 1
        s.crz(th[:, k], 1, 0); k += 1
        s.crz(th[:, k], 3, 2); k += 1
        s.crz(th[:, k], 2, 1); k += 1

def _c17(s, th, L):
    k = 0
    for _ in range(L):
        for i in range(4): s.rx(th[:, k], i); k += 1
        for i in range(4): s.rz(th[:, k], i); k += 1
        s.crx(th[:, k], 1, 0); k += 1
        s.crx(th[:, k], 3, 2); k += 1
        s.crx(th[:, k], 2, 1); k += 1

def _c18(s, th, L):
    k = 0
    for _ in range(L):
        for i in range(4): s.rx(th[:, k], i); k += 1
        for i in range(4): s.rz(th[:, k], i); k += 1
        s.crz(th[:, k], 3, 0); k += 1
        s.crz(th[:, k], 2, 3); k += 1
        s.crz(th[:, k], 1, 2); k += 1
        s.crz(th[:, k], 0, 1); k += 1

def _c19(s, th, L):
    k = 0
    for _ in range(L):
        for i in range(4): s.rx(th[:, k], i); k += 1
        for i in range(4): s.rz(th[:, k], i); k += 1
        s.crx(th[:, k], 3, 0); k += 1
        s.crx(th[:, k], 2, 3); k += 1
        s.crx(th[:, k], 1, 2); k += 1
        s.crx(th[:, k], 0, 1); k += 1

BUILDERS = {1:_c1,2:_c2,3:_c3,4:_c4,5:_c5,6:_c6,7:_c7,8:_c8,9:_c9,10:_c10,
            11:_c11,12:_c12,13:_c13,14:_c14,15:_c15,16:_c16,17:_c17,18:_c18,19:_c19}

# parameters-per-layer at n=4 (a is the constant term, b the per-layer slope)
# n_params(L) = a + b*L
PARAMS_PER_L = {1:(0,8),2:(0,8),3:(0,11),4:(0,11),5:(0,28),6:(0,28),7:(0,19),
                8:(0,19),9:(0,4),10:(4,4),11:(0,12),12:(0,12),13:(0,16),
                14:(0,16),15:(0,8),16:(0,11),17:(0,11),18:(0,12),19:(0,12)}

def n_params(cid, L):
    a, b = PARAMS_PER_L[cid]
    return a + b * L


# Sampling + descriptors

def sample_states(cid, L, B, rng):
    """Return (B, 16) statevectors from B uniform parameter draws in [0, 2pi)."""
    p = n_params(cid, L)
    th = rng.uniform(0.0, 2 * np.pi, size=(B, p))
    s = State(B)
    BUILDERS[cid](s, th, L)
    return s.psi

def meyer_wallach(psi):
    """Vectorized Meyer-Wallach Q for a batch of n-qubit pure states.
    Q = 2 * (1 - (1/n) * sum_k Tr[rho_k^2])  in [0,1]."""
    B = psi.shape[0]
    n = N_QUBITS
    t = psi.reshape((B,) + (2,) * n)
    purity_sum = np.zeros(B)
    for q in range(n):
        ax = n - 1 - q + 1
        m = np.moveaxis(t, ax, 1).reshape(B, 2, -1)          # (B,2,rest)
        rho = np.einsum('bik,bjk->bij', m, m.conj())          # (B,2,2)
        purity_sum += np.real(np.einsum('bij,bji->b', rho, rho))
    return 2.0 * (1.0 - purity_sum / n)

def scott_measure(psi, m):
    """Scott entanglement measure of order m (Scott, Phys. Rev. A 69, 052330 (2004)).

        Q_m = (2^m / (2^m - 1)) * ( 1 - (1/C(n,m)) * sum_{|S|=m} Tr[rho_S^2] )

    averaged over all m-qubit subsets S.  m=1 reduces to Meyer-Wallach.
    Returns Q_m in [0,1] for a batch of pure states (B, 2**n)."""
    from itertools import combinations
    B, n = psi.shape[0], N_QUBITS
    t = psi.reshape((B,) + (2,) * n)
    subsets = list(combinations(range(n), m))
    pur = np.zeros(B)
    dm = 2 ** m
    for S in subsets:
        axes = [n - 1 - q + 1 for q in S]            # +1 for batch axis
        dest = list(range(1, 1 + len(axes)))
        mt = np.moveaxis(t, axes, dest).reshape(B, dm, -1)
        rho = np.einsum('bik,bjk->bij', mt, mt.conj())   # (B, dm, dm)
        pur += np.real(np.einsum('bij,bji->b', rho, rho))
    pur /= len(subsets)
    return (dm / (dm - 1.0)) * (1.0 - pur)

def scott_haar_mean(m, n=N_QUBITS):
    """Analytic Haar average of Q_m.  <Tr rho_S^2>_Haar = (2^m + 2^(n-m))/(2^n + 1)."""
    dm, denv = 2 ** m, 2 ** (n - m)
    avg_pur = (dm + denv) / (2 ** n + 1)
    return (dm / (dm - 1.0)) * (1.0 - avg_pur)


def scott_measure(psi, m, n=N_QUBITS):
    """Scott order-m global entanglement measure (Phys. Rev. A 69, 052330).
        Q_m = 2^m/(2^m-1) * (1 - (1/C(n,m)) * sum_{|S|=m} Tr[rho_S^2]).
    m=1 recovers the Meyer-Wallach measure.  Returns array over the batch."""
    from itertools import combinations
    B = psi.shape[0]
    t = psi.reshape((B,) + (2,) * n)
    subsets = list(combinations(range(n), m))
    d = 2 ** m
    purity_sum = np.zeros(B)
    for S in subsets:
        axes = [n - 1 - q + 1 for q in S]           # +1 for the batch axis
        tt = np.moveaxis(t, axes, list(range(1, m + 1)))
        tt = tt.reshape(B, d, -1)
        rho = np.einsum('bik,bjk->bij', tt, tt.conj())
        purity_sum += np.real(np.einsum('bij,bji->b', rho, rho))
    avg_purity = purity_sum / len(subsets)
    return (d / (d - 1)) * (1.0 - avg_purity)

def scott_haar_mean(m, n=N_QUBITS):
    """Analytic <Q_m> for Haar-random pure states.
       <Tr rho_S^2> = (d_A+d_B)/(N+1), d_A=2^m, d_B=2^(n-m), N=2^n."""
    dA, dB, Nn, d = 2 ** m, 2 ** (n - m), 2 ** n, 2 ** m
    avg_purity = (dA + dB) / (Nn + 1)
    return (d / (d - 1)) * (1.0 - avg_purity)


def haar_bin_probs(nbin):
    """Probability mass of p_Haar(F)=(N-1)(1-F)^(N-2) in each of nbin equal bins.
    CDF(F) = 1-(1-F)^(N-1), so P([a,b]) = (1-a)^(N-1) - (1-b)^(N-1).
    Computed directly (NOT as diff of 1-...) to avoid catastrophic cancellation
    in the high-fidelity bins, where 1-tiny rounds to exactly 1.0."""
    edges = np.linspace(0.0, 1.0, nbin + 1)
    tail = (1.0 - edges) ** (HAAR_N - 1)        # = 1 - CDF(F)
    return tail[:-1] - tail[1:], edges

def expressibility(psi_a, psi_b, nbin=75, haar_p=None, edges=None):
    """Expr = D_KL(P_PQC || P_Haar) from two independent batches of states."""
    F = np.abs(np.einsum('bi,bi->b', psi_a.conj(), psi_b)) ** 2
    F = np.clip(F, 0.0, 1.0)
    if haar_p is None:
        haar_p, edges = haar_bin_probs(nbin)
    counts, _ = np.histogram(F, bins=edges)
    p = counts / counts.sum()
    mask = p > 0
    return float(np.sum(p[mask] * np.log(p[mask] / haar_p[mask])))