import numpy as np
import matplotlib.pyplot as plt
from itertools import combinations
from qiskit import QuantumCircuit, QuantumRegister
from qiskit.circuit import ParameterVector
from qiskit.quantum_info import Statevector, partial_trace
from scipy.stats import entropy
import os
import time

# konfigurasi
SAMPLES_PAIRS = 5000      # sampel untuk histogram fidelity (Exp)
ENT_SAMPLES = 200         # sampel untuk rata-rata entanglement (Q1, Q2)
HIST_BINS = 75
OUTPUT_DIR = "hasil_simulasi_rx_rz_scaling"



def calculate_q1(state, num_qubits):
    """Scott order-1 (Meyer-Wallach). 0 untuk n<2 dan untuk product state."""
    if num_qubits < 2:
        return 0.0
    purity_sum = 0.0
    for k in range(num_qubits):
        rho_k = partial_trace(state, [i for i in range(num_qubits) if i != k])
        purity_sum += np.real(np.trace(rho_k.data @ rho_k.data))
    q1 = 2.0 * (1.0 - purity_sum / num_qubits)
    return float(max(0.0, min(q1, 1.0)))


def calculate_q2(state, num_qubits):
    """Scott order-2. Identik 0 untuk n<3 (constraint Scott n>=m+1)
    dan untuk product state (reduced state pasangan tetap murni)."""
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
    N = 2 ** num_qubits
    hist_pqc, bin_edges = np.histogram(fidelities, bins=HIST_BINS, range=(0, 1), density=True)
    centers = (bin_edges[:-1] + bin_edges[1:]) / 2

    if N == 2:
        prob_haar = np.ones_like(centers)
    else:
        prob_haar = (N - 1) * (1 - centers) ** (N - 2)

    epsilon = 1e-9
    return entropy(np.maximum(hist_pqc, epsilon), np.maximum(prob_haar, epsilon))




def get_rx_rz_circuit(num_qubits):
    qr = QuantumRegister(num_qubits, 'q')
    qc = QuantumCircuit(qr)
    num_params = 2 * num_qubits
    theta = ParameterVector('θ', num_params)
    cnt = 0
    for i in range(num_qubits):
        qc.rx(theta[cnt], i); cnt += 1
        qc.rz(theta[cnt], i); cnt += 1
    label = f"{num_qubits}Q: Rx-Rz (Local)"
    return qc, num_params, num_qubits, label




def run_simulation(num_qubits):
    qc, n_params, n_qubits, label = get_rx_rz_circuit(num_qubits)
    fidelities, q1_values, q2_values = [], [], []
    start_time = time.time()

    for i in range(SAMPLES_PAIRS):
        p1 = np.random.uniform(0, 2 * np.pi, n_params)
        p2 = np.random.uniform(0, 2 * np.pi, n_params)
        sv1 = Statevector(qc.assign_parameters(p1))
        sv2 = Statevector(qc.assign_parameters(p2))

        fidelities.append(np.abs(sv1.inner(sv2)) ** 2)

        if i < ENT_SAMPLES:
            q1_values.append(calculate_q1(sv1, n_qubits))
            q2_values.append(calculate_q2(sv1, n_qubits))

        if num_qubits >= 6 and i % 500 == 0:
            print(f"   ... progress {i}/{SAMPLES_PAIRS} samples", end='\r')

    exp_val = calculate_exp(fidelities, n_qubits)
    avg_q1 = float(np.mean(q1_values))
    avg_q2 = float(np.mean(q2_values))

    elapsed = time.time() - start_time
    print(f"{label:<20} | Exp: {exp_val:.4f} | Q1: {avg_q1:.4f} | Q2: {avg_q2:.4f} | Time: {elapsed:.1f}s")
    return qc, fidelities, exp_val, avg_q1, avg_q2, label


# --- PLOTTING ---

def plot_scaling_results():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    print("\n" + "=" * 78)
    print("MULAI SIMULASI SCALING (1 s.d. 10 Qubit)")
    print("Struktur Sirkuit: Rx(th) -> Rz(ph) pada setiap qubit (Tanpa CNOT)")
    print("Catatan: Q1=Q2=0 diharapkan untuk semua N (product state, tanpa entangler).")
    print("=" * 78)

    for n in range(1, 11):
        qc, fids, exp_val, q1, q2, title = run_simulation(n)

        fig = plt.figure(figsize=(14, 6))

        ax_circ = fig.add_subplot(1, 2, 1)
        qc.draw('mpl', ax=ax_circ, style='iqp')
        ax_circ.set_title(f"Circuit Layout: {title}", fontweight='bold')

        ax_hist = fig.add_subplot(1, 2, 2)
        ax_hist.hist(fids, bins=HIST_BINS, range=(0, 1), density=True,
                     color='#5c6bc0', alpha=0.9, label='Circuit P(F)')

        x = np.linspace(0, 1, 200)
        N = 2 ** n
        y_haar = np.ones_like(x) if N == 2 else (N - 1) * (1 - x) ** (N - 2)
        ax_hist.fill_between(x, y_haar, color='#e91e63', alpha=0.3, label='Haar (Random)')
        ax_hist.plot(x, y_haar, color='#e91e63', linestyle='--', linewidth=1.5)

        ax_hist.set_xlim(0, 1)
        if n > 4:
            ax_hist.set_ylim(0, 10)

        ax_hist.set_ylabel("Probability Density", fontsize=12)
        ax_hist.set_xlabel("Fidelity (F)", fontsize=12)
        ax_hist.set_title(f"Fidelity Distribution (n={n})")

        info_text = (f"Stats:\n"
                     f"$\\mathrm{{Exp}}={exp_val:.4f}$\n"
                     f"$Q_1={q1:.4f}$\n"
                     f"$Q_2={q2:.4f}$")
        props = dict(boxstyle='round', facecolor='white', alpha=0.9)
        ax_hist.text(0.95, 0.95, info_text, transform=ax_hist.transAxes,
                     fontsize=11, ha='right', va='top', bbox=props)
        ax_hist.legend()

        plt.tight_layout()
        filename = os.path.join(OUTPUT_DIR, f"Sim_{n}Q_RxRz.png")
        plt.savefig(filename, dpi=150)
        plt.close(fig)
        print(f"   -> Saved: {filename}\n")

    print("=" * 78)
    print(f"Selesai! Cek folder '{OUTPUT_DIR}'.")


if __name__ == "__main__":
    plot_scaling_results()