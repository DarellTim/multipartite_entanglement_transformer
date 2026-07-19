import sys
import os
import numpy as np
import matplotlib.pyplot as plt
from itertools import combinations
from tqdm import tqdm
import pickle
import time


from qiskit import QuantumCircuit, QuantumRegister
from qiskit.circuit import ParameterVector
from qiskit.quantum_info import Statevector, partial_trace


sys.path.append(os.path.abspath("Pyfiles"))
try:
    import circuits as original_circuits
    print("Berhasil memuat library sirkuit asli (Pyfiles).")
except ImportError:
    print("Gagal import Pyfiles/circuits.py. Pastikan folder Pyfiles ada.")
    sys.exit()


QUBIT = 4
LAYERS_RANGE = range(1, 11)      # L = 1 sampai 10
SAMPLES_PAIRS = 5000             # 5000 pasang = 10.000 state (untuk Exp)
ENT_PAIRS = SAMPLES_PAIRS        
HIST_BINS = 75


OUTPUT_DIR = "hasil_bab_4_2_3"

PARAM_COUNTS = {
    1: 8, 2: 8, 3: 11, 4: 11, 19: 12, 6: 28
}


def calculate_q1(state, num_qubits):
    """Scott order-1 (Meyer-Wallach)."""
    if num_qubits < 2:
        return 0.0
    purity_sum = 0.0
    for k in range(num_qubits):
        rho_k = partial_trace(state, [i for i in range(num_qubits) if i != k])
        purity_sum += np.real(np.trace(rho_k.data @ rho_k.data))
    q1 = 2.0 * (1.0 - purity_sum / num_qubits)
    return float(max(0.0, min(q1, 1.0)))


def calculate_q2(state, num_qubits):
    """Scott order-2. Q2 = (4/3)(1 - mean_{|S|=2} tr(rho_S^2)). 0 untuk n<3."""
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
    """Expressibility (KL divergence terhadap Haar). Lebih kecil = lebih ekspresif."""
    N = 2 ** num_qubits
    hist_pqc, bin_edges = np.histogram(fidelities, bins=HIST_BINS, range=(0, 1), density=True)
    centers = (bin_edges[:-1] + bin_edges[1:]) / 2
    prob_haar = (N - 1) * (1 - centers) ** (N - 2)

    kl_div = 0.0
    epsilon = 1e-9
    for p, q in zip(hist_pqc, prob_haar):
        if p > epsilon and q > epsilon:
            kl_div += p * np.log(p / q) * (1 / HIST_BINS)
    return kl_div


def haar_scott(m, n):
    """Rata-rata Haar untuk Scott order-m (Eq. 10): (2^m/(2^m-1))(1 - (2^m+2^(n-m))/(2^n+1))."""
    return (2 ** m / (2 ** m - 1)) * (1 - (2 ** m + 2 ** (n - m)) / (2 ** n + 1))



def build_circuit(circuit_id, layers):
    func_name = f"circuit{circuit_id}"
    circuit_func = getattr(original_circuits, func_name)
    qr = QuantumRegister(QUBIT)
    qc = QuantumCircuit(qr)
    p_per_layer = PARAM_COUNTS.get(circuit_id, 15)
    total_params = p_per_layer * layers
    params = ParameterVector('θ', total_params)
    circuit_func(qc, qr, params, layers, 0)
    return qc, total_params


def evaluate_circuit_recycling(circuit_id, circuit_label):
    print(f"\nPROCESSING: {circuit_label} (ID: {circuit_id})")

    res_exp, res_q1, res_q2 = [], [], []
    pbar = tqdm(LAYERS_RANGE, desc="Evolving Layers", unit="L")

    for L in pbar:
        qc, num_params = build_circuit(circuit_id, L)

        fidelities, q1_values, q2_values = [], [], []

        for idx in range(SAMPLES_PAIRS):
            t1 = np.random.uniform(0, 2 * np.pi, num_params)
            t2 = np.random.uniform(0, 2 * np.pi, num_params)

            sv1 = Statevector(qc.assign_parameters(t1))
            sv2 = Statevector(qc.assign_parameters(t2))

            fidelities.append(np.abs(sv1.inner(sv2)) ** 2)

            # Recycle kedua state untuk entanglement (sampai ENT_PAIRS pasang)
            if idx < ENT_PAIRS:
                q1_values.append(calculate_q1(sv1, QUBIT))
                q1_values.append(calculate_q1(sv2, QUBIT))
                q2_values.append(calculate_q2(sv1, QUBIT))
                q2_values.append(calculate_q2(sv2, QUBIT))

        exp_val = calculate_exp(fidelities, QUBIT)
        avg_q1 = float(np.mean(q1_values))
        avg_q2 = float(np.mean(q2_values))

        res_exp.append(exp_val)
        res_q1.append(avg_q1)
        res_q2.append(avg_q2)

        pbar.set_postfix({'Exp': f"{exp_val:.4f}", 'Q1': f"{avg_q1:.3f}", 'Q2': f"{avg_q2:.3f}"})

    return res_exp, res_q1, res_q2



def save_plot(data, title, filename, kind):
    """kind in {'Exp', 'Q1', 'Q2'}."""
    plt.figure(figsize=(10, 6), dpi=150)
    markers = ['o', 's', '^', 'D', 'v', '*']
    colors = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd', '#8c564b']

    for i, (label, values) in enumerate(data.items()):
        plt.plot(LAYERS_RANGE, values, label=label, marker=markers[i % 6],
                 color=colors[i % 6], linewidth=2, alpha=0.8)

    plt.title(title, fontsize=14)
    plt.xlabel('Layers (L)', fontsize=12)
    plt.xticks(LAYERS_RANGE)
    plt.grid(True, alpha=0.3)

    if kind == "Exp":
        plt.ylabel('Expressibility (Exp) - Lower is Better', fontsize=12)
        plt.yscale('log')
        plt.legend()
    else:
        m = 1 if kind == "Q1" else 2
        plt.ylabel(f'{kind} (Scott order-{m}) - Higher is Better', fontsize=12)
        plt.ylim(0, 1.0)
        haar_val = haar_scott(m, QUBIT)
        plt.axhline(y=haar_val, color='gray', linestyle='--',
                    label=f'Haar Avg ({haar_val:.3f})')
        plt.legend(loc='lower right')

    plt.tight_layout()
    plt.savefig(filename)
    plt.close()
    print(f"Grafik tersimpan: {filename}")


def main():
    start_t = time.time()
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    print("EXPERIMENT: SIM REPLICATION (RECYCLING STATES) — Exp, Q1, Q2")
    print(f"   Pairs: {SAMPLES_PAIRS} | Output: {OUTPUT_DIR}/")

    def out(name):
        return os.path.join(OUTPUT_DIR, name)

    # --- EXPERIMENT 1 ---
    print("\nEXPERIMENT 1: GATE EVOLUTION")
    circuits_1 = {"C1 (Identity)": 1, "C2 (Static)": 2, "C3 (CRZ)": 3, "C4 (CRX)": 4}
    e1_exp, e1_q1, e1_q2 = {}, {}, {}

    for lbl, cid in circuits_1.items():
        exp, q1, q2 = evaluate_circuit_recycling(cid, lbl)
        e1_exp[lbl], e1_q1[lbl], e1_q2[lbl] = exp, q1, q2

    save_plot(e1_exp, "Exp 1: Expressibility", out("Exp1_Exp.png"), "Exp")
    save_plot(e1_q1,  "Exp 1: Q1 (Meyer-Wallach)", out("Exp1_Q1.png"), "Q1")
    save_plot(e1_q2,  "Exp 1: Q2 (Scott Order-2)", out("Exp1_Q2.png"), "Q2")

    # --- EXPERIMENT 2 ---
    print("\nEXPERIMENT 2: TOPOLOGY")
    circuits_2 = {"C4 (Linear)": 4, "C19 (Ring)": 19, "C6 (All-to-All)": 6}
    e2_exp, e2_q1, e2_q2 = {}, {}, {}

    for lbl, cid in circuits_2.items():
        if lbl == "C4 (Linear)":  # reuse C4 dari Exp 1
            e2_exp[lbl] = e1_exp["C4 (CRX)"]
            e2_q1[lbl] = e1_q1["C4 (CRX)"]
            e2_q2[lbl] = e1_q2["C4 (CRX)"]
            continue
        exp, q1, q2 = evaluate_circuit_recycling(cid, lbl)
        e2_exp[lbl], e2_q1[lbl], e2_q2[lbl] = exp, q1, q2

    save_plot(e2_exp, "Exp 2: Expressibility", out("Exp2_Exp.png"), "Exp")
    save_plot(e2_q1,  "Exp 2: Q1 (Meyer-Wallach)", out("Exp2_Q1.png"), "Q1")
    save_plot(e2_q2,  "Exp 2: Q2 (Scott Order-2)", out("Exp2_Q2.png"), "Q2")

    with open(out("sim_replication_data_q1q2.pkl"), "wb") as f:
        pickle.dump({
            "E1_Exp": e1_exp, "E1_Q1": e1_q1, "E1_Q2": e1_q2,
            "E2_Exp": e2_exp, "E2_Q1": e2_q1, "E2_Q2": e2_q2,
        }, f)

    print(f"\nTotal Time: {(time.time()-start_t)/60:.2f} mins")


if __name__ == "__main__":
    main()