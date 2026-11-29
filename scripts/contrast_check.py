"""Contrast checks per PRD section 6. Run: python scripts/contrast_check.py"""
import sys


def srgb_to_lin(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

def luminance(hex):
    h = hex.lstrip('#')
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return 0.2126 * srgb_to_lin(r) + 0.7152 * srgb_to_lin(g) + 0.0722 * srgb_to_lin(b)

def contrast(a, b):
    la, lb = luminance(a), luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)

pairs = [
    ("accent text on background", "#A85A25", "#F5F2EC"),
    ("on-accent text on accent", "#F5F2EC", "#A85A25"),
    ("main grey on background", "#2F3237", "#F5F2EC"),
    ("secondary text on background", "#5C6068", "#F5F2EC"),
]

ok = True
for name, fg, bg in pairs:
    c = contrast(fg, bg)
    status = "PASS" if c >= 4.5 else "FAIL"
    if c < 4.5:
        ok = False
    print(f"{status} {name}: {fg} on {bg} = {c:.2f}:1")

print("ALL PASS" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)