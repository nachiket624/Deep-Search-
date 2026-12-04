"""Compatibility wrapper delegating Word search to unified document_search."""

from search.document_search import search_documents


def search_files(query_str):
    return search_documents(query_str, filetypes=[".doc", ".docx"])
