from lx.credenciamentopress import _
from plone.dexterity.content import Container
from plone.supermodel import model
from zope import schema
from zope.interface import implementer


class IEdicao(model.Schema):
    """Schema da edição de evento."""

    data_abertura = schema.Date(
        title=_("Data de abertura"),
        description=_("Início da janela de solicitações."),
        required=True,
    )
    data_fechamento = schema.Date(
        title=_("Data de fechamento"),
        description=_("Fim da janela de solicitações."),
        required=True,
    )


@implementer(IEdicao)
class Edicao(Container):
    """Edição de evento para credenciamento."""
