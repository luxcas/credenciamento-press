"""Endpoints REST para convite, aceite e saída de profissionais."""

from plone import api
from plone.restapi.deserializer import json_body
from plone.restapi.services import Service
from zExceptions import BadRequest
from zExceptions import Forbidden

from lx.credenciamentopress.convites import aceitar_convite
from lx.credenciamentopress.convites import enviar_convite
from lx.credenciamentopress.convites import recusar_convite
from lx.credenciamentopress.convites import remover_pessoa
from lx.credenciamentopress.convites import sair_da_empresa
from lx.credenciamentopress.credenciamento import adicionar_pessoa
from lx.credenciamentopress.credenciamento import criar_solicitacao
from lx.credenciamentopress.credenciamento import reenviar_credencial
from lx.credenciamentopress.credenciamento import revogar_credencial
from lx.credenciamentopress.notificacoes import reenviar_notificacao
from lx.credenciamentopress.rules import JanelaFechada


MANAGE_EMPRESA = "lx.credenciamentopress: Manage Empresa"
REVIEW_CREDENCIAL = "lx.credenciamentopress: Review Credencial"


def _erro(request, status, message):
    request.response.setStatus(status)
    return {"error": {"type": "Error", "message": message}}


class InvitePersonPost(Service):
    """Envia convite vinculado a uma edição para a pessoa do contexto."""

    def reply(self):
        data = json_body(self.request)
        empresa = self.context.aq_parent
        if not api.user.has_permission(MANAGE_EMPRESA, obj=empresa):
            raise Forbidden("Sem permissão para convidar pessoas nesta empresa.")
        edicao = api.content.get(path=data.get("edicao"))
        if edicao is None:
            raise BadRequest("Informe o caminho da edição.")
        try:
            userid = enviar_convite(
                self.context,
                edicao,
                email=data.get("email"),
                base_url=data.get("base_url"),
            )
        except JanelaFechada as exc:
            return _erro(self.request, 400, str(exc))
        except ValueError as exc:
            return _erro(self.request, 400, str(exc))
        return {"userid": userid, "estado": "pendente"}


class AcceptInvitationPost(Service):
    """Aceita convite, define senha e confirma os dados de perfil."""

    def reply(self):
        data = json_body(self.request)
        marca = api.content.get(UID=data.get("marca"))
        if marca is None:
            raise BadRequest("Informe a UID de uma marca válida.")
        try:
            pessoa = aceitar_convite(
                data.get("token"),
                data.get("password"),
                data.get("name", ""),
                data.get("function", ""),
                marca,
            )
        except (ValueError, PermissionError) as exc:
            return _erro(self.request, 400, str(exc))
        return {
            "userid": pessoa.userid,
            "@id": pessoa.absolute_url(),
            "estado": pessoa.convite_estado,
        }


class DeclineInvitationPost(Service):
    """Recusa o convite e consome o token."""

    def reply(self):
        data = json_body(self.request)
        try:
            pessoa = recusar_convite(data.get("token"))
        except ValueError as exc:
            return _erro(self.request, 400, str(exc))
        return {"estado": pessoa.convite_estado}


class LeaveCompanyPost(Service):
    """Encerra o vínculo da pessoa autenticada."""

    def reply(self):
        pessoa = self.context
        current = api.user.get_current()
        userid = current.getId()
        try:
            sair_da_empresa(pessoa, userid=userid)
        except PermissionError as exc:
            return _erro(self.request, 403, str(exc))
        except ValueError as exc:
            return _erro(self.request, 400, str(exc))
        return {"estado": pessoa.convite_estado}


class RemovePersonPost(Service):
    """Ação de representante para remover uma pessoa da empresa."""

    def reply(self):
        empresa = self.context.aq_parent
        if not api.user.has_permission(MANAGE_EMPRESA, obj=empresa):
            raise Forbidden("Sem permissão para remover pessoas desta empresa.")
        try:
            remover_pessoa(self.context, empresa)
        except ValueError as exc:
            return _erro(self.request, 400, str(exc))
        return {"estado": self.context.convite_estado}


class CreateSolicitationPost(Service):
    """Cria a solicitação da empresa para uma edição."""

    def reply(self):
        if not api.user.has_permission(MANAGE_EMPRESA, obj=self.context):
            raise Forbidden("Sem permissão para criar solicitações nesta empresa.")
        data = json_body(self.request)
        edicao = api.content.get(UID=data.get("edicao"))
        if edicao is None:
            raise BadRequest("Informe a UID de uma edição válida.")
        try:
            solicitacao = criar_solicitacao(self.context, edicao)
        except (ValueError, JanelaFechada) as exc:
            return _erro(self.request, 400, str(exc))
        return {"@id": solicitacao.absolute_url(), "UID": solicitacao.UID()}


class AddPersonToSolicitationPost(Service):
    """Inclui uma pessoa aceita na solicitação, inicialmente pendente."""

    def reply(self):
        empresa = self.context.aq_parent
        if not api.user.has_permission(MANAGE_EMPRESA, obj=empresa):
            raise Forbidden("Sem permissão para alterar esta solicitação.")
        data = json_body(self.request)
        pessoa = api.content.get(UID=data.get("pessoa"))
        if pessoa is None:
            raise BadRequest("Informe a UID de uma pessoa válida.")
        if pessoa.convite_estado != "aceito":
            return _erro(self.request, 400, "A pessoa precisa aceitar o convite.")
        try:
            credencial = adicionar_pessoa(self.context, pessoa)
        except (ValueError, JanelaFechada) as exc:
            return _erro(self.request, 400, str(exc))
        return {"@id": credencial.absolute_url(), "UID": credencial.UID()}


class ResubmitCredentialPost(Service):
    """Reenvia para análise uma credencial rejeitada."""

    def reply(self):
        empresa = self.context.aq_parent.aq_parent
        if not api.user.has_permission(MANAGE_EMPRESA, obj=empresa):
            raise Forbidden("Sem permissão para reenviar esta pessoa.")
        try:
            reenviar_credencial(self.context)
        except (ValueError, JanelaFechada) as exc:
            return _erro(self.request, 400, str(exc))
        return {"estado": api.content.get_state(self.context)}


class RevokeCredentialPost(Service):
    """Remove a pessoa desta edição sem apagar histórico."""

    def reply(self):
        empresa = self.context.aq_parent.aq_parent
        if not api.user.has_permission(MANAGE_EMPRESA, obj=empresa):
            raise Forbidden("Sem permissão para remover esta pessoa.")
        try:
            revogar_credencial(self.context)
        except ValueError as exc:
            return _erro(self.request, 400, str(exc))
        return {"estado": api.content.get_state(self.context)}


class ResendNotificationPost(Service):
    """Reenvia a notificação correspondente ao estado da credencial."""

    def reply(self):
        empresa = self.context.aq_parent.aq_parent
        if not (
            api.user.has_permission(REVIEW_CREDENCIAL, obj=self.context)
            or api.user.has_permission(MANAGE_EMPRESA, obj=empresa)
        ):
            raise Forbidden("Sem permissão para reenviar esta notificação.")
        try:
            enviados = reenviar_notificacao(self.context)
        except ValueError as exc:
            return _erro(self.request, 400, str(exc))
        return {"enviados": enviados}
