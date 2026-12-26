"""Record what a research agent opened, then audit its report against that record."""
from .record import Ledger, find_ledger

__version__ = '0.2.0a1'
__all__ = ['Ledger', 'audit', 'find_ledger']


def __getattr__(name):  # the hook runs on every tool call and needs only the record
    if name == 'audit':
        from .auditor import audit
        return audit
    raise AttributeError(name)
