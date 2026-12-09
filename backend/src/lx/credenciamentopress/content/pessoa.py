from lx.credenciamentopress import _
from plone.app.vocabularies.catalog import CatalogSource
from plone.dexterity.content import Item
from plone.supermodel import model
from z3c.relationfield.schema import RelationChoice
from zope import schema
from zope.interface import implementer


class IPessoa(model.Schema):
    """Schema do perfil durável da pessoa na empresa."""

    email = schema.TextLine(
        title=_("E-mail"),
        required=True,
    )
    funcao = schema.TextLine(
        title=_("Função"),
        required=True,
    )
    marca = RelationChoice(
        title=_("Marca"),
        source=CatalogSource(portal_type="Marca"),
        required=True,
    )
    userid = schema.TextLine(
        title=_("Usuário"),
        required=False,
    )
    convite_estado = schema.Choice(
        title=_("Estado do convite"),
        values=["pendente", "aceito", "recusado", "saiu"],
        default="pendente",
        required=False,
    )


@implementer(IPessoa)
class Pessoa(Item):
    """Pessoa vinculada a uma marca da empresa."""
