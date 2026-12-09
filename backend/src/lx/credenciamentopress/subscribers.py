"""Assinantes de eventos do credenciamento."""

from Acquisition import aq_parent
from lx.credenciamentopress.content.credencial import ICredencial
from lx.credenciamentopress.content.solicitacao import ISolicitacao
from lx.credenciamentopress.credenciamento import emitir_credencial
from lx.credenciamentopress.rules import edicao_da_credencial
from lx.credenciamentopress.rules import edicao_da_solicitacao
from lx.credenciamentopress.rules import validar_janela
from lx.credenciamentopress.security import grant_representante


def validar_janela_da_solicitacao(solicitacao, event):
    """Impede criar solicitação fora da janela da edição."""
    validar_janela(edicao_da_solicitacao(solicitacao))


def validar_janela_da_credencial(credencial, event):
    """Impede incluir credencial/pessoa fora da janela da edição."""
    validar_janela(edicao_da_credencial(credencial))


def grant_representante_ao_criador(empresa, event):
    """Dá ao criador da empresa o papel local de representante."""
    criador = empresa.Creator()
    if not criador:
        return
    grant_representante(empresa, criador)


def _reindexar_solicitacao(solicitacao):
    if solicitacao is not None and ISolicitacao.providedBy(solicitacao):
        solicitacao.reindexObject(idxs=["estado_agregado"])


def reindexar_solicitacao_ao_adicionar_credencial(credencial, event):
    _reindexar_solicitacao(getattr(event, "newParent", None))


def reindexar_solicitacao_ao_remover_credencial(credencial, event):
    _reindexar_solicitacao(getattr(event, "oldParent", None))


def reindexar_solicitacao_apos_transicao(credencial, event):
    if not ICredencial.providedBy(credencial):
        return
    _reindexar_solicitacao(aq_parent(credencial))


def emitir_credencial_ao_aprovar(credencial, event):
    """Emite código e snapshot no mesmo commit da aprovação."""
    if not ICredencial.providedBy(credencial):
        return
    if getattr(event.new_state, "id", None) == "aprovada":
        emitir_credencial(credencial)
