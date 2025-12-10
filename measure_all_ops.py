"""
Mengukur biaya operasi dasar seperti pada Table III Qiao et al.:

- T_bpo  : bilinear pairing          (diambil dari paper, MIRACL)
- T_pbsm : scalar mult (pairing grp) (diambil dari paper, MIRACL)
- T_pbpa : point add  (pairing grp)  (diambil dari paper, MIRACL)
- T_rc   : modular inversion         (diukur dengan Python)
- T_meo  : modular exponentiation    (diukur dengan Python)
- T_smec : scalar mult on ECC        (diukur dengan Python, ecdsa)
- T_paec : point add  on ECC         (diukur dengan Python, ecdsa)
"""

import time
import secrets
import random

# ===========================
# 0. Konstanta dari Qiao (MIRACL)
# ===========================
# Ini adalah hasil benchmark asli Qiao et al. (Table III)
T_bpo_paper  = 2.5521  # Bilinear pairing operation
T_pbsm_paper = 1.1003  # Pairing-based scalar multiplication
T_pbpa_paper = 0.0097  # Pairing-based point addition

# ===========================
# 1. ECC library (ecdsa)
# ===========================
try:
    from ecdsa import SECP256k1
    HAVE_ECDSA = True
except ImportError:
    HAVE_ECDSA = False
    print("[WARN] ecdsa not installed. ECC benchmarks will be skipped.")

# ===========================
# 2. Helper: generic timer
# ===========================

def benchmark(fn, iterations=1000, label=""):
    """Mengukur rata-rata waktu eksekusi fn() dalam ms."""
    for _ in range(50):   # warm-up
        fn()

    start = time.perf_counter()
    for _ in range(iterations):
        fn()
    end = time.perf_counter()

    total_ms = (end - start) * 1000.0
    avg_ms = total_ms / iterations
    if label:
        print(f"{label:35s}: {avg_ms:.6f} ms (avg over {iterations})")
    return avg_ms

# ===========================
# 3. Modular operations: T_rc, T_meo
# ===========================

def modular_benchmarks(iterations=1000, bits=256):
    """
    Mengukur:
      - T_rc  : modular inversion
      - T_meo : modular exponentiation
    """
    # Modulus "prima besar" (untuk demo, asumsi cukup besar & ganjil)
    p = (1 << bits) - 189

    nums = [random.randrange(2, p-1) for _ in range(iterations)]
    exps = [random.randrange(2, p-1) for _ in range(iterations)]

    def inv_factory(a):
        # Python 3.8+: pow(a, -1, p) = modular inverse
        return lambda: pow(a, -1, p)

    def exp_factory(a, e):
        return lambda: pow(a, e, p)

    print("\n=== Modular operations ===")
    T_rc = benchmark(inv_factory(nums[0]), iterations, "T_rc   (modular inversion)")
    T_meo = benchmark(exp_factory(nums[0], exps[0]),
                      iterations, "T_meo  (modular exponentiation)")

    return T_rc, T_meo

# ===========================
# 4. ECC operations: T_smec, T_paec
# ===========================

def ecc_benchmarks(iterations=1000):
    if not HAVE_ECDSA:
        print("\n[INFO] Skipping ECC benchmarks (ecdsa not available)")
        return None, None

    curve = SECP256k1
    G = curve.generator
    n = curve.order

    scalars = [secrets.randbelow(n) for _ in range(iterations)]
    points_a = [G * secrets.randbelow(n) for _ in range(iterations)]
    points_b = [G * secrets.randbelow(n) for _ in range(iterations)]

    def smec_factory(k):
        return lambda: G * k

    def paec_factory(P, Q):
        return lambda: P + Q

    print("\n=== ECC operations (SECP256k1) ===")
    T_smec = benchmark(smec_factory(scalars[0]),
                       iterations, "T_smec (scalar mult on ECC)")
    T_paec = benchmark(paec_factory(points_a[0], points_b[0]),
                       iterations, "T_paec (point add  on ECC)")

    return T_smec, T_paec

# ===========================
# 5. Main
# ===========================

if __name__ == "__main__":
    ITER = 10000  # bisa dinaikkan untuk akurasi

    # 1) Nilai dari paper (pairing group)
    print("=== Pairing-based operations (from Qiao et al., MIRACL) ===")
    print(f"T_bpo  (pairing)                 : {T_bpo_paper:.4f} ms")
    print(f"T_pbsm (scalar mult, pairing)    : {T_pbsm_paper:.4f} ms")
    print(f"T_pbpa (point add, pairing)      : {T_pbpa_paper:.4f} ms")

    # 2) Modular & ECC kita ukur sendiri
    T_rc, T_meo = modular_benchmarks(iterations=ITER)
    T_smec, T_paec = ecc_benchmarks(iterations=ITER)

    print("\n=== Summary (ms) ===")
    print(f"T_bpo_paper  : {T_bpo_paper:.4f} ms")
    print(f"T_pbsm_paper : {T_pbsm_paper:.4f} ms")
    print(f"T_pbpa_paper : {T_pbpa_paper:.4f} ms")
    print(f"T_rc         : {T_rc:.6f} ms")
    print(f"T_meo        : {T_meo:.6f} ms")
    if T_smec is not None:
        print(f"T_smec       : {T_smec:.6f} ms")
        print(f"T_paec       : {T_paec:.6f} ms")
