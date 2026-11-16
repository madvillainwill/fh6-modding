"""Did I only touch comments? Compares working-tree code files against a git rev
(default HEAD) and fails if anything other than comments / docstrings changed.

  .py         ast.dump of both versions, docstrings stripped, must match
  .ps1/.psd1  PowerShell tokens minus comments must match (Windows PowerShell's own
              parser does the tokenising, so here-strings and friends come out right)
  .cmd        'rem' / '::' lines ignored, everything else must match

Files with no version at that rev are reported as NEW and skipped.

Handy before committing a "just tidying the comments" change, which is exactly
when you'd least expect to break something and therefore most likely do.

python -I tools/check_comment_only.py [--rev HEAD] [files...]   (default: every changed code file)
"""
import ast
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Runs under Windows PowerShell: prints every token that isn't a comment or a line break,
# joined with char 31, so the two versions compare as one string.
PS_TOKENS = r'''
param([string]$Path)
$t = $null; $e = $null
[void][System.Management.Automation.Language.Parser]::ParseFile($Path, [ref]$t, [ref]$e)
if ($e.Count) { "PARSE-ERROR: $($e[0].Message)"; exit 2 }
($t | Where-Object { $_.Kind -ne 'Comment' -and $_.Kind -ne 'NewLine' -and $_.Kind -ne 'LineContinuation' } | ForEach-Object { $_.Text }) -join [string][char]31
'''


def git_show(rev, rel):
    r = subprocess.run(['git', '-C', ROOT, 'show', f'{rev}:{rel}'], capture_output=True)
    return r.stdout if r.returncode == 0 else None


def strip_docstrings(tree):
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            body = node.body
            if body and isinstance(body[0], ast.Expr) and isinstance(getattr(body[0], 'value', None), ast.Constant) \
                    and isinstance(body[0].value.value, str):
                # a docstring-only body becomes pass, the same on both sides
                node.body = body[1:] or [ast.Pass()]
    return ast.dump(tree, include_attributes=False)


def ps_tokens(data, helper):
    with tempfile.NamedTemporaryFile('wb', suffix='.ps1', delete=False) as f:
        f.write(data)
        p = f.name
    try:
        r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', helper, '-Path', p],
                           capture_output=True, text=True, encoding='utf-8')
        return r.stdout
    finally:
        os.unlink(p)


def cmd_lines(data):
    out = []
    for l in data.decode('utf-8', 'replace').splitlines():
        s = l.strip().lower()
        if s.startswith('rem ') or s == 'rem' or s.startswith('::') or s.startswith('@rem'):
            continue
        out.append(l.rstrip())
    return out


def main():
    args = sys.argv[1:]
    rev = 'HEAD'
    if '--rev' in args:
        i = args.index('--rev')
        rev = args[i + 1]
        del args[i:i + 2]
    files = args or [f for f in subprocess.run(['git', '-C', ROOT, 'diff', '--name-only', rev], capture_output=True, text=True).stdout.split()
                     if f.endswith(('.py', '.ps1', '.psd1', '.cmd'))]
    helper = os.path.join(tempfile.gettempdir(), 'vcc_ps_tokens.ps1')
    # with a BOM, so Windows PowerShell 5.1 reads it as UTF-8
    with open(helper, 'w', encoding='utf-8-sig') as f:
        f.write(PS_TOKENS)
    bad = 0
    for rel in files:
        rel = rel.replace('\\', '/')
        old = git_show(rev, rel)
        new = open(os.path.join(ROOT, rel), 'rb').read()
        if old is None:
            print(f'NEW   {rel} (no {rev} version to compare)')
            continue
        if rel.endswith('.py'):
            try:
                same = strip_docstrings(ast.parse(old)) == strip_docstrings(ast.parse(new))
            except SyntaxError as e:
                print(f'FAIL  {rel}: syntax error {e}')
                bad += 1
                continue
        elif rel.endswith(('.ps1', '.psd1')):
            a, b = ps_tokens(old, helper), ps_tokens(new, helper)
            if b.startswith('PARSE-ERROR'):
                print(f'FAIL  {rel}: {b.strip()}')
                bad += 1
                continue
            same = a == b
        else:
            same = cmd_lines(old) == cmd_lines(new)
        print(f'{"ok   " if same else "FAIL "} {rel}' + ('' if same else '  <- code changed, not just comments'))
        bad += 0 if same else 1
    print(f'{len(files)} file(s), {bad} with code changes')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
