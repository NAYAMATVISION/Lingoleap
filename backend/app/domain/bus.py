from collections import defaultdict

_handlers: dict[type, list] = defaultdict(list)


def on(evt_type):
    def deco(fn):
        _handlers[evt_type].append(fn)
        return fn
    return deco


def emit(db, evt) -> None:
    for h in _handlers[type(evt)]:
        h(db, evt)  # same transaction as the lesson
