#!/usr/bin/env python3
"""Make decorated in-scope view methods visible to mutmut (review fix F4).

mutmut 3.8.1 never mutates a decorated function (mutmut/mutation/file_mutation.py:
"ignore decorated functions"), and every W1/W2 write method of
``leads/views/lead_views.py`` (``LeadListView.post``, ``LeadDetailView.put /
patch / delete``) carries ``@extend_schema(...)`` and, for the writes,
``@_atomic_when_converting``. Without this step the new unit scope would be
silently missing from the mutation score.

This script rewrites a THROW-AWAY copy (the mutmut workspace, never the real
tree): it removes the decorator lines of the named methods and re-applies the
very same decorators, in the same order, at the end of the module:

    @extend_schema(...)                      def patch(self, ...): ...
    @_atomic_when_converting        ->       ...
    def patch(self, ...): ...                LeadDetailView.patch = extend_schema(...)(
                                                 _atomic_when_converting(LeadDetailView.patch))

``A(B(f))`` is exactly what ``@A @B def f`` evaluates to, so runtime behaviour
is unchanged (the unit suite is run on the lifted copy before mutmut starts,
and mutmut's own clean run checks it again). mutmut then mutates the bare
method body and its trampoline is what the re-applied decorators wrap.

usage: lift_decorators.py <file> Class.method [Class.method ...]
"""

import ast
import sys


def lift(path, targets):
    src = open(path, encoding="utf-8").read()
    tree = ast.parse(src)
    lines = src.splitlines(keepends=True)
    remove = set()
    tail = []
    found = set()
    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef):
            continue
        for fn in cls.body:
            name = f"{cls.name}.{fn.name}" if isinstance(fn, ast.FunctionDef) else None
            if name not in targets or not fn.decorator_list:
                continue
            found.add(name)
            first = fn.decorator_list[0].lineno
            for ln in range(first, fn.lineno):  # decorator lines (1-based)
                remove.add(ln)
            expr = f"{cls.name}.{fn.name}"
            for dec in reversed(fn.decorator_list):
                expr = f"({ast.get_source_segment(src, dec)})({expr})"
            tail.append(f"{cls.name}.{fn.name} = {expr}\n")
    missing = set(targets) - found
    if missing:
        sys.exit(f"lift_decorators: not found or not decorated: {sorted(missing)}")
    out = [line for i, line in enumerate(lines, start=1) if i not in remove]
    out.append("\n\n# --- re-applied by tools/mutation/lift_decorators.py (mutation workspace only)\n")
    out.extend(tail)
    open(path, "w", encoding="utf-8").write("".join(out))
    print(f"lift_decorators: {path}: lifted {len(tail)} methods: {', '.join(sorted(found))}")


if __name__ == "__main__":
    lift(sys.argv[1], set(sys.argv[2:]))
