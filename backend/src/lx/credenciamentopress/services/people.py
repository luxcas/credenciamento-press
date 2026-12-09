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
from lx.credenciamentopress.rules import JanelaFechada


MANAGE_EMPRESA = "lx.credenciamentopress: Manage Empresa"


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
