"""Operações de domínio para solicitações e emissão de credenciais."""

from BTrees.Length import Length
from Acquisition import aq_base
from Acquisition import aq_parent
from plone import api
from zope.annotation.interfaces import IAnnotations
from zope.component import getUtility
from zope.intid.interfaces import IIntIds
from z3c.relationfield import RelationValue

from lx.credenciamentopress.convites import _como_sistema
from lx.credenciamentopress.rules import edicao_da_solicitacao
from lx.credenciamentopress.rules import validar_janela


SEQUENCIA_KEY = "lx.credenciamentopress.credential-sequence"


class SolicitacaoDuplicada(ValueError):
    """A empresa já possui solicitação para esta edição."""


def _relation(obj):
    intids = getUtility(IIntIds)
    try:
        int_id = intids.getId(obj)
    except KeyError:
        int_id = intids.register(obj)
    return RelationValue(int_id)


def _solicitacao_edicao(solicitacao, edicao):
    relation = getattr(solicitacao, "edicao", None)
    return relation is not None and aq_base(relation.to_object) is aq_base(edicao)


def criar_solicitacao(empresa, edicao):
    """Cria uma solicitação única para empresa e edição, dentro da janela."""
    validar_janela(edicao)
    catalog = api.portal.get_tool("portal_catalog")
    for brain in catalog(portal_type="Solicitacao"):
        existente = brain.getObject()
        if (
            aq_base(aq_parent(existente)) is aq_base(empresa)
            and _solicitacao_edicao(existente, edicao)
        ):
            raise SolicitacaoDuplicada(
                "Esta empresa já possui solicitação para a edição."
            )
    return api.content.create(
        container=empresa,
        type="Solicitacao",
        title=f"Solicitação — {edicao.title}",
        edicao=_relation(edicao),
    )


def adicionar_pessoa(solicitacao, pessoa):
    """Inclui profissional elegível com registro pendente de decisão."""
    validar_janela(edicao_da_solicitacao(solicitacao))
    if aq_base(aq_parent(pessoa)) is not aq_base(aq_parent(solicitacao)):
        raise ValueError("A pessoa precisa pertencer à empresa da solicitação.")
    for credencial in solicitacao.objectValues():
        relation = getattr(credencial, "pessoa", None)
        if relation is not None and aq_base(relation.to_object) is aq_base(pessoa):
            raise ValueError("A pessoa já consta nesta solicitação.")
    return api.content.create(
        container=solicitacao,
        type="Credencial",
        title=pessoa.title,
        pessoa=_relation(pessoa),
    )


def _codigo_novo(edicao):
    annotations = IAnnotations(edicao)
    sequence = annotations.get(SEQUENCIA_KEY)
    if sequence is None:
        sequence = Length()
        annotations[SEQUENCIA_KEY] = sequence
    sequence.change(1)
    ano = edicao.data_abertura.year
    return f"{ano}-{sequence.value:04d}"


def emitir_credencial(credencial):
    """Cria código e snapshot ao aprovar, sem uma etapa de emissão separada."""
    relation = getattr(credencial, "pessoa", None)
    pessoa = relation.to_object if relation is not None else None
    if pessoa is None:
        raise ValueError("A credencial precisa estar vinculada a uma pessoa.")
    edicao = edicao_da_solicitacao(aq_parent(credencial))
    if not edicao:
        raise ValueError("A credencial precisa pertencer a uma edição.")

    marca_relation = getattr(pessoa, "marca", None)
    marca = marca_relation.to_object if marca_relation is not None else None
    credencial.codigo = _codigo_novo(edicao)
    credencial.nome_snapshot = pessoa.title
    credencial.funcao_snapshot = pessoa.funcao
    credencial.marca_snapshot = marca.title if marca is not None else ""
    credencial.reindexObject()

    userid = pessoa.userid
    if userid:
        with _como_sistema():
            from lx.credenciamentopress.security import grant_pessoa

            grant_pessoa(pessoa, credencial, userid)


def decidir_credencial(credencial, decisao):
    """Aplica aprovação/rejeição; aprovação emite código e snapshot na hora."""
    if decisao not in {"aprovar", "rejeitar"}:
        raise ValueError("A decisão deve ser aprovar ou rejeitar.")
    api.content.transition(credencial, decisao)
    return credencial


def reenviar_credencial(credencial):
    """Reabre uma credencial rejeitada para nova análise durante a janela."""
    validar_janela(edicao_da_solicitacao(aq_parent(credencial)))
    if api.content.get_state(credencial) != "rejeitada":
        raise ValueError("Somente uma pessoa rejeitada pode ser reenviada.")
    api.content.transition(credencial, "reenviar")
    return credencial


def revogar_credencial(credencial):
    """Revoga credencial aprovada sem excluir o registro."""
    if api.content.get_state(credencial) != "aprovada":
        raise ValueError("Somente credenciais aprovadas podem ser revogadas.")
    api.content.transition(credencial, "revogar")
    return credencial
