import os, re
d = r'd:\libaaz\templates'
r = {
    r'text-purple-100': 'text-[var(--color-text)]',
    r'text-purple-200': 'text-[var(--color-text)]',
    r'text-purple-300': 'text-[var(--color-text)]',
    r'text-purple-400': 'text-muted',
    r'text-purple-500': 'text-muted',
    r'text-purple-600': 'text-primary',
    r'text-purple-700': 'text-primary',
    r'hover:text-purple-\d+': 'hover:text-primary',
    r'border-purple-\d+': 'border-[var(--color-primary)]',
    r'hover:border-purple-\d+': 'hover:border-[var(--color-primary)]',
    r'bg-\[#1a1130\]': 'bg-[var(--color-surface)]',
    r'bg-\[#0f0a1a\]': 'bg-[var(--color-surface)]',
    r'border-\[#2d1f4e\]': 'border-[var(--color-border)]',
    r'text-red-400': 'text-[var(--color-danger)]',
    r'text-green-400': 'text-[var(--color-success)]',
    r'bg-\[#231845\]': 'bg-[var(--color-bg)]',
    r'text-white': 'text-[var(--color-text)]',
    r'gradient-text': 'text-primary',
    r'bg-purple-900/30': 'bg-[var(--color-primary)]/10',
    r'bg-purple-950/30': 'bg-[var(--color-primary)]/10',
    r'border-purple-800/40': 'border-[var(--color-primary)]',
    r'border-purple-800/30': 'border-[var(--color-primary)]',
    r'border-purple-800': 'border-[var(--color-primary)]',
    r'border-surface-border': 'border-[var(--color-border)]',
    r'stroke="#c4b5fd"': 'stroke="currentColor"',
    r'stroke="#6b21a8"': 'stroke="currentColor"',
    r'Libaaz': 'Pahnawa'
}
for root, _, files in os.walk(d):
    for file in files:
        if file.endswith('.html') and file not in ['base.html', 'login.html', 'home.html', 'receipt.html']:
            p = os.path.join(root, file)
            with open(p, 'r', encoding='utf-8') as f:
                c = f.read()
            for k, v in r.items():
                c = re.sub(k, v, c)
            with open(p, 'w', encoding='utf-8') as f:
                f.write(c)
