from lx.credenciamentopress import _
from plone.dexterity.content import Container
from plone.supermodel import model
from zope import schema
from zope.interface import implementer


class IEmpresa(model.Schema):
    """Schema do espaço da empresa."""

    cnpj = schema.TextLine(
        title=_("CNPJ"),
        required=True,
    )
    contato_nome = schema.TextLine(
        title=_("Nome do contato"),
        required=True,
    )
    contato_email = schema.TextLine(
        title=_("E-mail do contato"),
        required=True,
    )
    contato_telefone = schema.TextLine(
        title=_("Telefone do contato"),
        required=False,
    )


@implementer(IEmpresa)
class Empresa(Container):
    """Espaço da empresa de comunicação."""
