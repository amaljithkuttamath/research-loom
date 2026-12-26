"""Record what a research agent opened, then audit its report against that record."""
from .audit import audit
from .record import Ledger, find_ledger

__version__ = '0.1.0a1'
__all__ = ['Ledger', 'audit', 'find_ledger']
