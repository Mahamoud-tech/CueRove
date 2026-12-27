"""Serialize local visual inference and share limited GPU memory between models."""
from contextlib import contextmanager
import threading
import weakref

_models = weakref.WeakSet()
_lock = threading.RLock()


def register_model(owner):
    with _lock:
        _models.add(owner)


@contextmanager
def active_model(owner):
    """Park other visual weights on CPU before moving this model to CUDA."""
    with _lock:
        if owner.device == 'cuda':
            import torch
            moved=False
            for other in list(_models):
                if other is not owner and getattr(other, '_on_cuda', False):
                    other.model.to('cpu')
                    other._on_cuda = False
                    moved=True
            if moved or not getattr(owner,'_on_cuda',False):
                torch.cuda.empty_cache()
            if not getattr(owner, '_on_cuda', False):
                owner.model.to('cuda')
                owner._on_cuda = True
        yield
