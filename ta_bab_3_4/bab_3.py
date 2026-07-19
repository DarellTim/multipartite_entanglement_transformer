import numpy as np
import matplotlib.pyplot as plt
from itertools import combinations
from qiskit import QuantumCircuit, QuantumRegister
from qiskit.circuit import ParameterVector
from qiskit.quantum_info import Statevector, partial_trace
from scipy.stats import entropy
import os


SAMPLES_PAIRS = 5000      # sampel untuk histogram fidelity (Exp)
ENT_SAMPLES = 1000        # sampel untuk rata-rata entanglement (Q1, Q2)
HIST_BINS = 75



def calculate_q1(state, num_qubits):
    """Scott order-1 (Meyer-Wallach). Q1 = 2 * (1 - mean_k purity_k). 0 untuk n<2."""
    if num_qubits < 2:
        return 0.0
    purity_sum = 0.0
    for k in range(num_qubits):
        rho_k = partial_trace(state, [i for i in range(num_qubits) if i != k])
        purity_sum += np.real(np.trace(rho_k.data @ rho_k.data))
    q1 = 2.0 * (1.0 - purity_sum / num_qubits)
    return float(max(0.0, min(q1, 1.0)))


def calculate_q2(state, num_qubits):
    """Scott order-2. Q2 = (4/3)*(1 - mean_{|S|=2} tr(rho_S^2)).
    Identik 0 untuk n<3 (Scott butuh n>=m+1; di n=2 subsistem = seluruh state murni)."""
    if num_qubits < 3:
        return 0.0
    purities = []
    for S in combinations(range(num_qubits), 2):
        trace_out = [i for i in range(num_qubits) if i not in S]
        rho_S = partial_trace(state, trace_out)
        purities.append(np.real(np.trace(rho_S.data @ rho_S.data)))
    q2 = (4.0 / 3.0) * (1.0 - np.mean(purities))
    return float(max(0.0, min(q2, 1.0)))




def calculate_exp(fidelities, num_qubits):
    """Expressibility berbasis KL divergence terhadap distribusi Haar.
    Nilai lebih kecil = lebih ekspresif."""
    N = 2 ** num_qubits
    hist_pqc, bin_edges = np.histogram(fidelities, bins=HIST_BINS, range=(0, 1), density=True)
    centers = (bin_edges[:-1] + bin_edges[1:]) / 2

    if N == 2:
        prob_haar = np.ones_like(centers)
    else:
        prob_haar = (N - 1) * (1 - centers) ** (N - 2)

    epsilon = 1e-9
    return entropy(np.maximum(hist_pqc, epsilon), np.maximum(prob_haar, epsilon))




def get_revised_circuit(cid):
  
    if cid == 1:
        qr = QuantumRegister(1, 'q'); qc = QuantumCircuit(qr)
        qc.id(0)
        return qc, 0, 1, "1Q: Idle (No Exp)"

    elif cid == 2:
        qr = QuantumRegister(1, 'q'); qc = QuantumCircuit(qr)
        theta = ParameterVector('θ', 1)
        qc.rx(theta[0], 0)
        return qc, 1, 1, "1Q: Rx Only (Med Exp)"

    elif cid == 3:
        qr = QuantumRegister(1, 'q'); qc = QuantumCircuit(qr)
        theta = ParameterVector('θ', 2)
        qc.ry(theta[0], 0); qc.rz(theta[1], 0)
        return qc, 2, 1, "1Q: Euler (High Exp)"

    # === KATEGORI 2: ENTANGLEMENT (2 Qubit) — Q2 identik 0 (n<3) ===
    elif cid == 4:
        qr = QuantumRegister(2, 'q'); qc = QuantumCircuit(qr)
        theta = ParameterVector('θ', 2)
        qc.ry(theta[0], 0); qc.ry(theta[1], 1)
        return qc, 2, 2, "2Q: Product (No Ent)"

    elif cid == 5:
        qr = QuantumRegister(2, 'q'); qc = QuantumCircuit(qr)
        qc.h(0); qc.cx(0, 1)
        return qc, 0, 2, "2Q: Bell (Max Ent)"

    elif cid == 6:
        qr = QuantumRegister(2, 'q'); qc = QuantumCircuit(qr)
        L = 2
        theta = ParameterVector('θ', 4 * L)
        cnt = 0
        for _ in range(L):
            qc.ry(theta[cnt], 0); cnt += 1; qc.rz(theta[cnt], 0); cnt += 1
            qc.ry(theta[cnt], 1); cnt += 1; qc.rz(theta[cnt], 1); cnt += 1
            qc.cx(0, 1)
        return qc, 8, 2, "2Q: HEA (VQE Std)"


    elif cid == 7:
        # Product 4Q -> Q1=0, Q2=0
        qr = QuantumRegister(4, 'q'); qc = QuantumCircuit(qr)
        theta = ParameterVector('θ', 4)
        for i in range(4):
            qc.ry(theta[i], i)
        return qc, 4, 4, "4Q: Product (No Ent)"

    elif cid == 8:
        # GHZ 4Q -> Q1=1, Q2=2/3 (fixed)
        qr = QuantumRegister(4, 'q'); qc = QuantumCircuit(qr)
        qc.h(0)
        for i in range(3):
            qc.cx(i, i + 1)
        return qc, 0, 4, "4Q: GHZ (Max Q1)"

    elif cid == 9:
        # HEA 4Q (linear CZ entangler) -> Q1 & Q2 tinggi
        qr = QuantumRegister(4, 'q'); qc = QuantumCircuit(qr)
        L = 2
        theta = ParameterVector('θ', 8 * L)
        cnt = 0
        for _ in range(L):
            for i in range(4):
                qc.ry(theta[cnt], i); cnt += 1
                qc.rz(theta[cnt], i); cnt += 1
            for i in range(3):
                qc.cx(i, i + 1)
        return qc, 16, 4, "4Q: HEA (VQE Std)"

    return None



def run_simulation(circuit_id):
    qc, n_params, n_qubits, label = get_revised_circuit(circuit_id)
    fidelities, q1_values, q2_values = [], [], []

    if n_params == 0:
        fixed_state = Statevector(qc)

    for s in range(SAMPLES_PAIRS):
        if n_params > 0:
            p1 = np.random.uniform(0, 2 * np.pi, n_params)
            p2 = np.random.uniform(0, 2 * np.pi, n_params)
            sv1 = Statevector(qc.assign_parameters(p1))
            sv2 = Statevector(qc.assign_parameters(p2))
        else:
            sv1 = sv2 = fixed_state

        fidelities.append(np.abs(sv1.inner(sv2)) ** 2)

        if s < ENT_SAMPLES:
            q1_values.append(calculate_q1(sv1, n_qubits))
            q2_values.append(calculate_q2(sv1, n_qubits))

    exp_val = calculate_exp(fidelities, n_qubits)
    avg_q1 = float(np.mean(q1_values))
    avg_q2 = float(np.mean(q2_values))
    return qc, fidelities, exp_val, avg_q1, avg_q2, n_qubits, label




def plot_revised_results():
    circuit_ids = [1, 2, 3, 4, 5, 6, 7, 8, 9]  
    plt.style.use('bmh')

    output_dir = "hasil_simulasi_baru"
    os.makedirs(output_dir, exist_ok=True)

    print("\n" + "=" * 78)
    print(f"{'REVISED CIRCUIT':<28} | {'Exp':<10} | {'Q_1':<8} | {'Q_2':<8}")
    print("=" * 78)

    for i, cid in enumerate(circuit_ids):
        qc, fids, exp_val, q1, q2, nq, title = run_simulation(cid)
        print(f"{title:<28} | {exp_val:<10.4f} | {q1:<8.4f} | {q2:<8.4f}")

        fig = plt.figure(figsize=(14, 6))

        ax_circ = fig.add_subplot(1, 2, 1)
        qc.draw('mpl', ax=ax_circ, style='iqp')
        ax_circ.set_title(f"Circuit: {title}", fontweight='bold')

        ax_hist = fig.add_subplot(1, 2, 2)
        ax_hist.hist(fids, bins=HIST_BINS, range=(0, 1), density=True,
                     color='#7777aa', alpha=0.9, label='Circuit P(F)')

        x = np.linspace(0, 1, 100)
        N = 2 ** nq
        y_haar = np.ones_like(x) if N == 2 else (N - 1) * (1 - x) ** (N - 2)
        ax_hist.fill_between(x, y_haar, color='#d696bb', alpha=0.6, label='Haar (Random)')

        ax_hist.set_xlim(0, 1)
        ax_hist.set_ylabel("Probability Density", fontsize=12)
        ax_hist.set_xlabel("Fidelity (F)", fontsize=12)
        ax_hist.set_title("Histogram Fidelity")

        info_text = (f"Metrics:\n"
                     f"$\\mathrm{{Exp}}={exp_val:.4f}$\n"
                     f"$Q_1={q1:.4f}$\n"
                     f"$Q_2={q2:.4f}$")
        props = dict(boxstyle='round', facecolor='white', alpha=0.9)
        ax_hist.text(0.95, 0.95, info_text, transform=ax_hist.transAxes,
                     fontsize=11, ha='right', va='top', bbox=props)
        ax_hist.legend()

        plt.tight_layout()
        filename = os.path.join(output_dir, f"Rev_{i+1}_{title.split(':')[0].strip()}.png")
        plt.savefig(filename, dpi=150)
        plt.close(fig)
        print(f"Selesai {filename}")

    print("=" * 78)


if __name__ == "__main__":
    print("Memulai Simulasi (Exp, Q1, Q2)...")
    plot_revised_results()