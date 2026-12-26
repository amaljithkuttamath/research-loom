"""Research Loom: check what a report says against the text of the sources it cites."""
__version__ = '0.2.0a1'
__all__ = ['check']


def __getattr__(name):  # the capture hook imports this package on every tool call, so load nothing early
    if name == 'check':
        from .ops import check
        return check
    raise AttributeError(name)
