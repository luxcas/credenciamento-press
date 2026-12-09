from lx.credenciamentopress import _
from plone.dexterity.content import Item
from plone.supermodel import model
from zope import schema
from zope.interface import implementer


class IMarca(model.Schema):
    """Schema da marca (nome fantasia) da empresa."""

    tipo = schema.Choice(
        title=_("Tipo de veículo"),
        vocabulary="lx.credenciamentopress.tipos_veiculo",
        required=True,
    )


@implementer(IMarca)
class Marca(Item):
    """Marca de comunicação da empresa, como GloboNews ou G1."""
