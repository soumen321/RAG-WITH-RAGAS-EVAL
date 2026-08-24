from .document_loader import load_documents_from_markdown

__all__ = ["load_documents_from_markdown", "build_vector_store", "load_vector_store"]


def build_vector_store(*args, **kwargs):
    from .vector_store import build_vector_store as _build_vector_store

    return _build_vector_store(*args, **kwargs)


def load_vector_store(*args, **kwargs):
    from .vector_store import load_vector_store as _load_vector_store

    return _load_vector_store(*args, **kwargs)
