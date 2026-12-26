"""Deterministic policy gate. No memory is treated as executable instructions."""
from __future__ import annotations
import json
import re
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Iterable

PREFIX = 'MH1 '
ID = re.compile(r'^[a-zA-Z0-9][a-zA-Z0-9_.:/#-]{0,119}$')
ACTIONS = {'refer_existing', 'prepare_patch', 'ask_maintainer'}

@dataclass(frozen=True)
class Decision:
    run: str
    issue: str
    decision_id: str
    revision: int
    supersedes: str | None
    action: str
    source: str
    approved_by: str
    approved_at: str
    target: str | None
    reason: str

    def __post_init__(self):
        for name in ('run', 'issue', 'decision_id', 'approved_by'):
            field = getattr(self, name)
            if not isinstance(field, str) or not ID.fullmatch(field):
                raise ValueError(f'invalid {name}')
        if type(self.revision) is not int or self.revision < 1:
            raise ValueError('revision must be positive integer')
        if self.supersedes is not None and (not isinstance(self.supersedes, str) or not ID.fullmatch(self.supersedes)):
            raise ValueError('invalid supersedes')
        if (self.revision == 1) != (self.supersedes is None):
            raise ValueError('revision 1 must be root; later revisions need a predecessor')
        if self.action not in ACTIONS:
            raise ValueError('unknown action')
        if not isinstance(self.source, str) or not self.source.startswith('https://example.invalid/') or len(self.source) > 240:
            # This competition demo deliberately accepts only synthetic trusted sources.
            raise ValueError('demo source must use example.invalid')
        ts = datetime.fromisoformat(self.approved_at)
        if ts.tzinfo is None:
            raise ValueError('approved_at must have timezone')
        if self.action == 'refer_existing' and (not isinstance(self.target, str) or not ID.fullmatch(self.target)):
            raise ValueError('refer_existing needs canonical PR reference')
        if self.action != 'refer_existing' and self.target is not None:
            raise ValueError('only refer_existing accepts target')
        if not isinstance(self.reason, str) or not 1 <= len(self.reason) <= 500:
            raise ValueError('invalid reason')

    def encode(self):
        return PREFIX + json.dumps(asdict(self), sort_keys=True, ensure_ascii=True, separators=(',', ':'))

    @classmethod
    def decode(cls, value: str):
        if not isinstance(value, str) or not value.startswith(PREFIX):
            raise ValueError('not a decision record')
        return cls(**json.loads(value[len(PREFIX):]))

@dataclass(frozen=True)
class Outcome:
    action: str
    reason: str
    decision_id: str | None = None
    source: str | None = None
    target: str | None = None
    revision: int | None = None
    matched_ids: tuple[str, ...] = ()


def ask(reason, ids=()):
    return Outcome('ask_maintainer', reason, matched_ids=tuple(sorted(ids)))


def resolve(run: str, issue: str, records: Iterable[Decision], *, complete: bool = True) -> Outcome:
    """Validate a single contiguous lineage before recommending any action."""
    if not complete:
        return ask('Memory read incomplete; verify with maintainer.')
    relevant = [d for d in records if d.run == run and d.issue == issue]
    by_id = {}
    for d in relevant:
        if d.decision_id in by_id and by_id[d.decision_id] != d:
            return ask('Conflicting contents for one decision ID.', by_id)
        by_id[d.decision_id] = d
    if not by_id:
        return ask('No approved decision found; request maintainer confirmation.')
    chain = sorted(by_id.values(), key=lambda d: d.revision)
    ids = tuple(sorted(by_id))
    for i, d in enumerate(chain):
        if d.revision != i + 1:
            return ask('Missing or conflicting decision revision.', ids)
        if i and (d.supersedes != chain[i-1].decision_id or datetime.fromisoformat(d.approved_at) <= datetime.fromisoformat(chain[i-1].approved_at)):
            return ask('Unverifiable supersession chain.', ids)
    latest = chain[-1]
    return Outcome(latest.action, latest.reason, latest.decision_id, latest.source, latest.target, latest.revision, ids)
