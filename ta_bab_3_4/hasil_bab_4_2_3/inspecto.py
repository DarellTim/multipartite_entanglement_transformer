"""
Inspeksi penuh isi file pickle sim_replication_data_q1q2.pkl
Menampilkan struktur, tipe, shape, dan isi data secara rekursif.
"""

import pickle
import pprint

# ---- Ganti path sesuai lokasi file kamu ----
PKL_PATH = "sim_replication_data_q1q2.pkl"

# Coba import numpy/pandas (opsional, untuk deteksi tipe)
try:
    import numpy as np
except ImportError:
    np = None
try:
    import pandas as pd
except ImportError:
    pd = None


def describe(obj, name="root", indent=0, max_depth=6, max_items=10):
    """Deskripsikan objek secara rekursif: tipe, ukuran, dan sebagian isi."""
    pad = "  " * indent
    t = type(obj).__name__

    # Batasi kedalaman rekursi
    if indent > max_depth:
        print(f"{pad}{name}: <{t}> (kedalaman maksimum tercapai)")
        return

    # numpy array
    if np is not None and isinstance(obj, np.ndarray):
        print(f"{pad}{name}: ndarray | shape={obj.shape} | dtype={obj.dtype}")
        flat = obj.flatten()
        preview = flat[:max_items]
        print(f"{pad}   preview: {preview}")
        if obj.size > 0 and np.issubdtype(obj.dtype, np.number):
            print(f"{pad}   min={np.nanmin(obj):.4g}  max={np.nanmax(obj):.4g}  mean={np.nanmean(obj):.4g}")
        return

    # pandas DataFrame
    if pd is not None and isinstance(obj, pd.DataFrame):
        print(f"{pad}{name}: DataFrame | shape={obj.shape}")
        print(f"{pad}   columns: {list(obj.columns)}")
        print(f"{pad}   dtypes:\n{obj.dtypes.to_string()}")
        print(f"{pad}   head:\n{obj.head().to_string()}")
        return

    # pandas Series
    if pd is not None and isinstance(obj, pd.Series):
        print(f"{pad}{name}: Series | len={len(obj)} | dtype={obj.dtype}")
        print(f"{pad}   head: {obj.head().to_dict()}")
        return

    # dict
    if isinstance(obj, dict):
        print(f"{pad}{name}: dict | {len(obj)} keys")
        for i, (k, v) in enumerate(obj.items()):
            if i >= max_items:
                print(f"{pad}  ... ({len(obj) - max_items} key lainnya)")
                break
            describe(v, name=f"['{k}']", indent=indent + 1,
                     max_depth=max_depth, max_items=max_items)
        return

    # list / tuple
    if isinstance(obj, (list, tuple)):
        print(f"{pad}{name}: {t} | len={len(obj)}")
        for i, v in enumerate(obj):
            if i >= max_items:
                print(f"{pad}  ... ({len(obj) - max_items} elemen lainnya)")
                break
            describe(v, name=f"[{i}]", indent=indent + 1,
                     max_depth=max_depth, max_items=max_items)
        return

    # skalar / lainnya
    val_str = repr(obj)
    if len(val_str) > 200:
        val_str = val_str[:200] + " ..."
    print(f"{pad}{name}: <{t}> = {val_str}")


def main():
    print("=" * 70)
    print(f"MEMBUKA: {PKL_PATH}")
    print("=" * 70)

    with open(PKL_PATH, "rb") as f:
        data = pickle.load(f)

    print(f"\nTipe objek tingkat atas: {type(data).__name__}\n")
    print("-" * 70)
    print("STRUKTUR LENGKAP:")
    print("-" * 70)
    describe(data)

    # Jika dict, tampilkan juga daftar key lengkap
    if isinstance(data, dict):
        print("\n" + "-" * 70)
        print("DAFTAR SEMUA KEY (tingkat atas):")
        print("-" * 70)
        for k in data.keys():
            print(f"  - {k!r}")

    print("\n" + "=" * 70)
    print("SELESAI")
    print("=" * 70)


if __name__ == "__main__":
    main()