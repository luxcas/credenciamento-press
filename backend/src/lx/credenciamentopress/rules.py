"""Regras de negócio compartilhadas pelo credenciamento."""

from datetime import date

from plone import api


ESTADO_ABERTA = "aberta"


class JanelaFechada(Exception):
    """Levantada quando a janela de solicitações da edição está fechada."""


def estado_da_edicao(edicao):
    """Retorna o estado de workflow da edição."""
    return api.content.get_state(edicao)


def edicao_esta_aberta(edicao, hoje=None):
    """Diz se a edição aceita novos envios na data informada."""
    if edicao is None:
        return False
    if estado_da_edicao(edicao) != ESTADO_ABERTA:
        return False

    hoje = hoje or date.today()
    abertura = getattr(edicao, "data_abertura", None)
    fechamento = getattr(edicao, "data_fechamento", None)
    if abertura is None or fechamento is None:
        return False
    return abertura <= hoje <= fechamento


def validar_janela(edicao, hoje=None):
    """Garante que a edição está aberta e a data dentro da janela."""
    if not edicao_esta_aberta(edicao, hoje=hoje):
        raise JanelaFechada(
            "A janela de solicitações desta edição está fechada."
        )


def validar_convite(edicao, hoje=None):
    """Valida se convites podem ser enviados para a edição."""
    validar_janela(edicao, hoje=hoje)


def edicao_da_solicitacao(solicitacao):
    """Resolve a edição referenciada por uma solicitação."""
    relacao = getattr(solicitacao, "edicao", None)
    if relacao is None:
        return None
    return getattr(relacao, "to_object", None)


def edicao_da_credencial(credencial):
    """Resolve a edição de uma credencial pelo seu pai Solicitação."""
    from Acquisition import aq_parent

    solicitacao = aq_parent(credencial)
    return edicao_da_solicitacao(solicitacao)
