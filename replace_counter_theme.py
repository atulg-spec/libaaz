import os, re
p = r'd:\libaaz\templates\billing\counter.html'
with open(p, 'r', encoding='utf-8') as f:
    c = f.read()

reps = {
    r'rgba\(15, 10, 26, 0\.98\)': 'rgba(255, 251, 247, 0.98)',
    r'#2d1f4e': 'var(--color-border)',
    r'#1a1130': 'var(--color-surface)',
    r'#1e1040': 'var(--color-border)',
    r'#231845': 'var(--color-bg)',
    r'#0f0a1a': 'var(--color-surface)',
    r'#a855f7': 'var(--color-primary)',
    r'#f87171': 'var(--color-danger)',
    r'rgba\(248, 113, 113, 0\.2\)': 'rgba(194, 65, 12, 0.2)',
    r'#c4b5fd': 'var(--color-text)',
    r'#7c3aed': 'var(--color-primary)',
    r'linear-gradient\(135deg, #059669, #047857\)': 'var(--color-primary)',
    r'rgba\(5, 150, 105, 0\.4\)': 'rgba(155, 28, 28, 0.4)',
    r'#6b21a8': 'var(--color-primary)',
    r'#e9d5ff': 'var(--color-text)',
    r'#4a044e': 'var(--color-text-muted)',
    r'#3b0764': 'var(--color-border)',
    r'text-purple-800': 'text-muted',
    r'text-amber-400': 'text-[var(--color-warning)]',
    r'text-red-500': 'text-[var(--color-danger)]',
    r'text-primary': 'text-primary'
}

for k, v in reps.items():
    c = re.sub(k, v, c)

with open(p, 'w', encoding='utf-8') as f:
    f.write(c)
