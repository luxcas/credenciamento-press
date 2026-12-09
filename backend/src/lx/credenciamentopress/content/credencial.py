from lx.credenciamentopress import _
from plone.app.vocabularies.catalog import CatalogSource
from plone.dexterity.content import Item
from plone.supermodel import model
from z3c.relationfield.schema import RelationChoice
from zope import schema
from zope.interface import implementer


class ICredencial(model.Schema):
    """Schema da credencial nominal de uma pessoa em uma edição."""

    pessoa = RelationChoice(
        title=_("Pessoa"),
        source=CatalogSource(portal_type="Pessoa"),
        required=True,
    )
    codigo = schema.TextLine(
        title=_("Código"),
        required=False,
    )
    nome_snapshot = schema.TextLine(
        title=_("Nome"),
        required=False,
    )
    funcao_snapshot = schema.TextLine(
        title=_("Função"),
        required=False,
    )
    marca_snapshot = schema.TextLine(
        title=_("Marca"),
        required=False,
    )


@implementer(ICredencial)
class Credencial(Item):
    """Credencial individual de uma pessoa em uma edição."""
