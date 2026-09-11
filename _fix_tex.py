import re, pathlib

bold = re.compile(r'\*\*(.+?)\*\*')
root = pathlib.Path(r'd:/math_model2/paper')

for f in sorted(root.rglob('*.tex')):
    s = f.read_text(encoding='utf-8')
    n = len(bold.findall(s))
    s2 = bold.sub(lambda m: r'\textbf{' + m.group(1) + '}', s)
    # 仅修「下标 \mathrm{rad}」这一处（数学模式内的 $\delta_{\mathrm{rad}}$ 不动）
    s3 = s2.replace(r'下标 \mathrm{rad}', r'下标 $\mathrm{rad}$')
    if s3 != s:
        f.write_text(s3, encoding='utf-8')
        print(f'{f.name}: bold={n}, rad={"yes" if s3 != s2 else "no"}')
print('done')
