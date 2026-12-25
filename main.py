import sys
import argparse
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
class Char:
    char: str
    def __eq__(self, char):
        return self.char == char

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
    return Char(pattern[i]), i + 1

def parse(p):
    items = []
    i = 0
    while i < len(p):
        atom, i = parse_atom(p, i)
        items.append(atom)
    return items

def atom_ends(atom, s, pos):
    return {pos + 1} if pos < len(s) and atom == s[pos] else set()


def seq_ends(items, s, states):
    for item in items:
        states = {r for st in states for r in atom_ends(item, s, st)}
        if not states:
            break
    return states



def match_pattern(s, pattern):
    items = parse(pattern)
    m = len(s)

    intervals = []
    for st in range(m + 1):
        ends = seq_ends(items, s, {st})
        for e in sorted(ends):
            intervals.append((st, e - 1))
    return intervals

def main():

    parser = argparse.ArgumentParser()
    parser.add_argument('-E', dest='pattern')

    args = parser.parse_args()
    data = sys.stdin.read()
    exit_code = 1
    for line in data.removesuffix('\n').split('\n') if data else []:
        if match_pattern(line, args.pattern):
            exit_code = 0
            print(line)

    exit(exit_code)


if __name__ == "__main__":
    main()
