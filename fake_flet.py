import types


class FakeControl:
    def __init__(self, *args, **kwargs):
        self.args = args
        self.__dict__.update(kwargs)

    def update(self):
        pass

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return None


class FakeNamespace:
    def __init__(self, name):
        self._name = name

    def __call__(self, *args, **kwargs):
        return FakeControl(*args, **kwargs)

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return FakeNamespace(f"{self._name}.{name}")


def build_module():
    module = types.ModuleType("flet")
    module.__getattr__ = lambda name: FakeNamespace(name)
    return module
