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
        for log_path, locations in collisions.items():
            print(f"\n{log_path}")
            for script, where in locations:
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
                self.assignments[target.id] = node.value

    def visit_Call(self, node):
        self.generic_visit(node)
        if not IsBuilderCall(node):
            return
        where  = f"{self.sconscript}:{node.lineno}"
        script = self.ResolveScript(SourceArgument(node))
        if script is None:
            self.unresolved.append((where, f"env.{node.func.attr} has no literal script path as its first source"))
        else:
            self.scripts.append((script, where))

    def ResolveScript(self, node, seen=()):
        if isinstance(node, ast.Name) and node.id in self.assignments and node.id not in seen:
            return self.ResolveScript(self.assignments[node.id], seen + (node.id,))
        if isinstance(node, (ast.List, ast.Tuple)) and node.elts:
            return self.ResolveScript(node.elts[0], seen)
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            return self.ResolveScript(node.left, seen)
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return node.value
        return None


def IsBuilderCall(node):
    return isinstance(node.func, ast.Attribute) and node.func.attr in BUILDERS


def SourceArgument(node):
    for keyword in node.keywords:
        if keyword.arg == "source":
            return keyword.value
    return node.args[1] if len(node.args) > 1 else None


def FindCollisions(scripts):
    by_log = defaultdict(dict)
    for script, where in scripts:
        script = NormalizeScript(script)
        by_log[LogFilePath(script).lower()].setdefault(script, where)
    return {LogFilePath(next(iter(located))): sorted(located.items())
            for _, located in sorted(by_log.items()) if len(located) > 1}


def NormalizeScript(script):
    return posixpath.normpath(script.lstrip("#").replace("\\", "/"))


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
