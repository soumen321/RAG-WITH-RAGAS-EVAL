from __future__ import annotations

from pathlib import Path

from langchain_core.documents import Document


def load_documents_from_markdown(file_path: str | Path) -> list[Document]:
    path = Path(file_path)
    text = path.read_text(encoding="utf-8")
    sections = [section.strip() for section in text.split("\n## ") if section.strip()]
    documents = []

    for section in sections:
        heading, _, content = section.partition("\n")
        documents.append(Document(page_content=f"{heading}\n\n{content.strip()}", metadata={"source": str(path)}))

    return documents
