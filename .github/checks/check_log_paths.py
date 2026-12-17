#!/usr/bin/env python3
import ast
import posixpath
import sys
from collections import defaultdict
from pathlib import Path

ROOT     = Path("source")
BUILDERS = {"Python", "R", "Stata", "Matlab", "Lyx", "Latex", "Tablefill"}


def Main():
    scripts, unresolved = CollectBuilderScripts(ROOT)
    collisions = FindCollisions(scripts)
    if not collisions and not unresolved:
        print("Log paths: all checks passed.")
        return 0
    if collisions:
        print("Builder scripts that write to the same log file:")
        for group in collisions:
            print(f"\n{LogFilePath(group[0][0])}")
            for script, where in group:
                print(f"  {script}  ({where})")
        print("\nTo fix: rename one script in each group so their names differ by more than the extension.")
    if unresolved:
        print("\nBuilder calls whose script could not be read from the SConscript:")
        for where, reason in unresolved:
            print(f"  {where}: {reason}")
        print("\nTo fix: make the script the first element of a literal `source = ['#source/...', ...]` list.")
    return 1


def CollectBuilderScripts(root):
    scripts    = []
    unresolved = []
    for sconscript in sorted(root.rglob("SConscript")):
        try:
            tree = ast.parse(sconscript.read_text(encoding="utf-8"), filename=str(sconscript))
        except SyntaxError as e:
            unresolved.append((f"{sconscript.as_posix()}:{e.lineno}", "could not parse SConscript"))
            continue
        visitor = BuilderCallVisitor(sconscript.as_posix())
        visitor.visit(tree)
        scripts    += visitor.scripts
        unresolved += visitor.unresolved
    return scripts, unresolved


class BuilderCallVisitor(ast.NodeVisitor):
    '''Walk an SConscript in source order, pairing each builder call with the script it runs.'''

    def __init__(self, sconscript):
        self.sconscript  = sconscript
        self.assignments = {}
        self.scripts     = []
        self.unresolved  = []

    def visit_Assign(self, node):
        self.generic_visit(node)
        for target in node.targets:
            if isinstance(target, ast.Name):
                self.assignments[target.id] = self.ResolveScript(node.value)

    def visit_Call(self, node):
        self.generic_visit(node)
        source = SourceArgument(node)
        if not IsBuilderCall(node) or source is None:
            return
        where     = f"{self.sconscript}:{node.lineno}"
        _, script = self.ResolveScript(source)
        if script is None:
            call = f"{node.func.value.id}.{node.func.attr}"
            self.unresolved.append((where, f"{call} has no literal script path as its first source"))
        else:
            self.scripts.append((NormalizeScript(script, self.sconscript), where))

    def ResolveScript(self, node):
        '''
        Return (kind, script): kind is "list" or "str", script is the path a builder would run.
        `+` is followed only for lists, so a path joined from strings stays unresolved.
        '''
        if isinstance(node, ast.Name):
            return self.assignments.get(node.id, (None, None))
        if isinstance(node, (ast.List, ast.Tuple)) and node.elts:
            kind, script = self.ResolveScript(node.elts[0])
            return ("list", script if kind == "str" else None)
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            kind, script = self.ResolveScript(node.left)
            return ("list", script) if kind == "list" else (None, None)
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return ("str", node.value)
        return (None, None)


def SourceArgument(node):
    for keyword in node.keywords:
        if keyword.arg == "source":
            return keyword.value
    return node.args[1] if len(node.args) > 1 else None


def IsBuilderCall(node):
    return (isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name)
            and node.func.attr in BUILDERS)


def NormalizeScript(script, sconscript):
    '''SCons reads '#' paths from the project root and other paths from the SConscript's folder.'''
    script = script.replace("\\", "/")
    if script.startswith("#"):
        return posixpath.normpath(script.lstrip("#/"))
    return posixpath.normpath(posixpath.join(posixpath.dirname(sconscript), script))


def FindCollisions(scripts):
    '''Group distinct scripts by log path, ignoring case as macOS and Windows filesystems do.'''
    first_seen = {}
    for script, where in scripts:
        first_seen.setdefault(script, where)
    groups = defaultdict(list)
    for script, where in first_seen.items():
        groups[LogFilePath(script).lower()].append((script, where))
    return [sorted(group) for _, group in sorted(groups.items()) if len(group) > 1]


def LogFilePath(script):
    '''
    Mirror JMSLabBuilder.get_log_file_path in source/lib/JMSLab/builders/jmslab_builder.py.
    Duplicated so this check runs without the library's dependencies; keep the two in sync.
    '''
    if script.startswith("source/"):
        script = script[len("source/"):]
    return posixpath.join("log", posixpath.splitext(script)[0] + ".log")


if __name__ == "__main__":
    sys.exit(Main())
