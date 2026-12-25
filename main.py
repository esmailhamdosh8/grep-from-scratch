import sys
import argparse
import os
from dataclasses import dataclass
from collections import defaultdict

class MatchError(Exception):
    pass

@dataclass
class Digit:
    def __eq__(self, char):
        return char.isdigit()

@dataclass
class WordChar:
    def __eq__(self, char):
        return char.isalnum() or char == '_'

@dataclass
class Dot:
    def __eq__(self, char):
        return char != '\n'

@dataclass
class Braces:
    char_set: set
    include: bool
    def __eq__(self, char):
        if self.include and char in self.char_set: return True
        if not self.include and char not in self.char_set: return True
        return False

@dataclass
class Char:
    char: str
    def __eq__(self, char):
        return self.char == char

@dataclass
class Anchor:
    char: str

@dataclass
class Group:
    alternatives: list
    index: int

@dataclass
class Backref:
    n: int

@dataclass
class Item:
    atom: object
    lo: int
    hi: int | None

def parse_atom(pattern, i):
    n = len(pattern)
    if pattern[i] == '\\' and i + 1 < n:
        if pattern[i + 1] == 'd':
            return Digit(), i + 2
        elif pattern[i + 1] == 'w':
            return WordChar(), i + 2
        elif not pattern[i + 1].isalnum():
            return Char(pattern[i + 1]), i + 2
        else:
            raise MatchError
    if pattern[i] == '[':
        i += 1
        include = True
        if i < n and pattern[i] == '^':
            include = False
            i += 1
        char_set = set()
        while i < n and pattern[i] != ']':
            if i + 2 < n and pattern[i + 1] == '-' and pattern[i + 2] != ']':
                char_set.update(chr(c) for c in range(ord(pattern[i]), ord(pattern[i + 2]) + 1))
                i += 3
            else:
                char_set.add(pattern[i])
                i += 1
        return Braces(char_set, include), i + 1
    if pattern[i] == '.':
        return Dot(), i + 1
    if pattern[i] in '^$':
        return Anchor(pattern[i]), i + 1
    return Char(pattern[i]), i + 1

def parse_quantifier(p, i):
    if i < len(p):
        if p[i] == '+': return 1, None, i + 1
        if p[i] == '*': return 0, None, i + 1
        if p[i] == '?': return 0, 1, i + 1
        if p[i] == '{':
            j = p.index('}', i)
            body = p[i + 1:j]
            if ',' in body:
                a, b = body.split(',')
                return int(a or 0), (int(b) if b else None), j + 1
            return int(body), int(body), j + 1
    return 1, 1, i

def parse(p, i=0, counter=None):
    if counter is None:
        counter = [0]
    alternatives = [[]]
    while i < len(p):
        c = p[i]
        if c == ')':
            return alternatives, i + 1
        if c == '|':
            alternatives.append([])
            i += 1
            continue
        if c == '(':
            counter[0] += 1
            index = counter[0]
            alts, i = parse(p, i + 1, counter)
            atom = Group(alts, index)
        elif c == '\\' and i + 1 < len(p) and p[i + 1].isdigit():
            j = i + 1
            while j < len(p) and p[j].isdigit():
                j += 1
            atom = Backref(int(p[i + 1:j]))
            i = j
        else:
            atom, i = parse_atom(p, i)
        lo, hi, i = parse_quantifier(p, i)
        alternatives[-1].append(Item(atom, lo, hi))
    return alternatives, i

def atom_ends(atom, s, state):
    pos, caps = state

    if isinstance(atom, Anchor):
        return {state} if pos == (0 if atom.char == '^' else len(s)) else set()

    if isinstance(atom, Group):
        out = set()
        for alt in atom.alternatives:
            for end, c in seq_ends(alt, s, {state}):
                c = list(c)
                c[atom.index - 1] = (pos, end)
                out.add((end, tuple(c)))
        return out

    if isinstance(atom, Backref):
        cap = caps[atom.n - 1]
        if cap is None:
            return set()
        text = s[cap[0]:cap[1]]
        if s.startswith(text, pos):
            return {(pos + len(text), caps)}
        return set()

    return {(pos + 1, caps)} if pos < len(s) and atom == s[pos] else set()


def seq_ends(items, s, states):
    for item in items:
        states = {r for st in states for r in repeat_ends(item, s, st)}
        if not states:
            break
    return states


def repeat_ends(item, s, state):
    frontier = {state}
    for _ in range(item.lo):
        frontier = {r for q in frontier for r in atom_ends(item.atom, s, q)}
        if not frontier:
            return set()
    result = set(frontier)
    extra = None if item.hi is None else item.hi - item.lo
    count = 0
    while frontier and (extra is None or count < extra):
        frontier = {r for q in frontier for r in atom_ends(item.atom, s, q)} - result
        result |= frontier
        count += 1
    return result

def match_pattern(s, pattern):
    counter = [0]
    alternatives = parse(pattern, 0, counter)[0]
    ngroups = counter[0]
    m = len(s)

    intervals = []
    for st in range(m + 1):
        start_state = (st, (None,) * ngroups)
        ends = set()
        for alt in alternatives:
            ends |= {e for e, _ in seq_ends(alt, s, {start_state})}
        for e in sorted(ends):
            intervals.append((st, e - 1))
    return intervals

def get_files(paths, r):
    if not paths:
        return [("default", sys.stdin.read())]
    arr = []
    for path in paths:
        if os.path.isfile(path):
            with open(path, errors='replace') as f:
                arr.append((path, f.read()))
        elif os.path.isdir(path) and r:
            for root, _, files in os.walk(path):
                for file in files:
                    filepath = os.path.join(root, file)
                    with open(filepath, errors='replace') as f:
                        arr.append((filepath, f.read()))
    return arr

def main():

    parser = argparse.ArgumentParser()
    parser.add_argument('-E', dest='pattern')
    parser.add_argument('-o', action='store_true')
    parser.add_argument('-P', action='store_true')
    parser.add_argument('-r', action='store_true')
    parser.add_argument('--color', choices=['auto', 'always', 'never'], default='auto')
    parser.add_argument('paths', nargs="*")

    args = parser.parse_args()
    input_files = get_files(args.paths, args.r)
    prefix = len(args.paths) > 1 or (args.r and any(os.path.isdir(path) for path in args.paths))
    p = args.pattern
    exit_code = 1
    j = 0
    dct = {}
    for filepath, data in input_files:
        for line in data.removesuffix('\n').split('\n') if data else []:
            if j not in dct:
                dct[j] = [[], filepath, line]
            matched_intervals = match_pattern(line, p)
            for start, end in matched_intervals:
                dct[j][0].append((start, end))
            if matched_intervals:
                exit_code = 0
            j += 1
    for i in range(j):
        arr, filepath, line = dct[i]
        prefix_line = filepath + ":" if prefix else ""
        if args.o:
            best = {}
            for start, end in arr:
                if start not in best or end > best[start]:
                    best[start] = end

            next_free = 0
            for start in sorted(best):
                end = best[start]
                if start < next_free or end < start:
                    continue
                print(prefix_line + line[start:end + 1])
                next_free = end + 1
        elif args.color == 'always' or (args.color == 'auto' and os.isatty(sys.stdout.fileno())):
            best = {}
            for start, end in arr:
                if start not in best or end > best[start]:
                    best[start] = end

            str_to_print = ""
            next_free = 0
            for start in sorted(best):
                end = best[start]
                if start < next_free or end < start:
                    continue
                str_to_print += line[next_free:start] + "\033[01;31m" + line[start:end + 1] + "\033[m"
                next_free = end + 1
            str_to_print += line[next_free:]
            if arr:
                print(prefix_line + str_to_print)
        else:
            if arr:
                print(prefix_line + line)
    
    exit(exit_code)


if __name__ == "__main__":
    main()
