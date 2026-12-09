from lx.credenciamentopress import _
from plone.app.vocabularies.catalog import CatalogSource
from plone.dexterity.content import Container
from plone.supermodel import model
from z3c.relationfield.schema import RelationChoice
from zope import schema
from zope.interface import implementer


class ISolicitacao(model.Schema):
    """Schema da solicitação de credenciamento da empresa em uma edição."""

    edicao = RelationChoice(
        title=_("Edição"),
        source=CatalogSource(portal_type="Edicao"),
        required=True,
    )
    observacao = schema.Text(
        title=_("Observação"),
        required=False,
    )


@implementer(ISolicitacao)
class Solicitacao(Container):
    """Solicitação de credenciamento por empresa e edição."""
