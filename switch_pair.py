import os, vim
def _q(s): return '"' + s.replace('\\', '\\\\').replace('"', '\\"') + '"'
def _c(cur, name, ext, root):
    s = os.path.splitext(cur)[0]
    if ext == 'cppm': return [f'{root}/modules/{name}_impl.cpp', f'{root}/modules/{name}.cpp', f'{root}/src/{name}_impl.cpp', f'{root}/src/{name}.cpp', s+'.cpp']
    if ext in ('cpp','cxx','cc'): return [f'{root}/include/{name}.hpp', f'{root}/include/{name}.h', f'{root}/modules/{name}.cppm', s+'.hpp', s+'.h', s+'.cppm']
    if ext in ('h','hpp','hh'): return [f'{root}/src/{name}.cpp', f'{root}/src/{name}.cc', f'{root}/src/{name}.c', f'{root}/modules/{name}.cppm', f'{root}/modules/{name}_impl.cpp', s+'.cpp', s+'.cppm']
    if ext == 'c': return [f'{root}/include/{name}.h', s+'.h']
    return []
def switch():
    cur, name, ext, root = vim.eval('expand("%:p")'), vim.eval('expand("%:t:r")'), vim.eval('expand("%:e")'), vim.eval('getcwd()')
    for f in _c(cur, name, ext, root):
        if os.path.isfile(f):
            vim.command('edit ' + vim.eval('fnameescape(' + _q(f) + ')'))
            return
    vim.command('echo "no pair: ' + cur + '"')
