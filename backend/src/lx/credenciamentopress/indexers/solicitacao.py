"""Indexer do estado agregado da solicitação."""

from lx.credenciamentopress.content.solicitacao import ISolicitacao
from plone.indexer.decorator import indexer


@indexer(ISolicitacao)
def estado_agregado(obj):
    """Expõe o estado agregado no catálogo."""
    return obj.estado_agregado()
