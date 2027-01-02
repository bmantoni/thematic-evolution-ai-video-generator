"""Adapters for local ComfyUI and Modal."""


def animation(name, port):
    """Load just the chosen provider for an explicit submission or reconnect."""
    if name == 'modal':
        from .modal import Cloud
        return Cloud()
    if name == 'local':
        from .local import Local
        return Local(port)
    raise ValueError(f'Unknown animation provider: {name}')
