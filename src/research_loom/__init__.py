"""Research Loom: check what a report says against the text of the sources it cites."""
__version__ = '0.2.0a2'
__all__ = ['check', 'start', 'status', 'guide', 'report', 'consent']


def __getattr__(name):  # the capture hook imports this package on every tool call, so load nothing early
    if name in __all__:
        from . import ops
        return getattr(ops, name)
    raise AttributeError(name)
