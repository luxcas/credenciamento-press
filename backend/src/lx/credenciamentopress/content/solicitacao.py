from lx.credenciamentopress import _
from lx.credenciamentopress.content.credencial import ICredencial
from plone import api
from plone.app.vocabularies.catalog import CatalogSource
from plone.dexterity.content import Container
from plone.supermodel import model
from z3c.relationfield.schema import RelationChoice
from zope import schema
from zope.interface import implementer


EM_ANALISE = "em_analise"
CONCLUIDA = "concluida"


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

    def estado_agregado(self):
        """Deriva 'em análise' ou 'concluída' a partir das credenciais."""
        estados = []
        for credencial in self.objectValues():
            if not ICredencial.providedBy(credencial):
                continue
            estado = api.content.get_state(credencial)
            if estado is not None:
                estados.append(estado)
        if not estados or "pendente" in estados:
            return EM_ANALISE
        return CONCLUIDA
