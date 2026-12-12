"""Endpoints REST para convite, aceite e saída de profissionais."""

from .base import CredenciamentoService
from Acquisition import aq_base
from Acquisition import aq_parent
from lx.credenciamentopress.convites import aceitar_convite
from lx.credenciamentopress.convites import aceitar_convite_representante
from lx.credenciamentopress.convites import convidar_representante
from lx.credenciamentopress.convites import enviar_convite
from lx.credenciamentopress.convites import recusar_convite
from lx.credenciamentopress.convites import remover_pessoa
from lx.credenciamentopress.convites import remover_representante
from lx.credenciamentopress.convites import REPRESENTATIVE_INVITATIONS_KEY
from lx.credenciamentopress.convites import sair_da_empresa
from lx.credenciamentopress.credenciamento import adicionar_pessoa
from lx.credenciamentopress.credenciamento import criar_solicitacao
from lx.credenciamentopress.credenciamento import reenviar_credencial
from lx.credenciamentopress.credenciamento import revogar_credencial
from lx.credenciamentopress.notificacoes import reenviar_notificacao
from lx.credenciamentopress.rules import edicao_da_solicitacao
from lx.credenciamentopress.rules import JanelaFechada
from plone import api
from plone.restapi.deserializer import json_body
from zExceptions import BadRequest
from zExceptions import Forbidden
from zope.annotation.interfaces import IAnnotations


MANAGE_EMPRESA = "lx.credenciamentopress: Manage Empresa"
REVIEW_CREDENCIAL = "lx.credenciamentopress: Review Credencial"
MANAGE_EDICAO = "lx.credenciamentopress: Manage Edicao"


def _erro(request, status, message):
    request.response.setStatus(status)
    return {"error": {"type": "Error", "message": message}}


class InvitePersonPost(CredenciamentoService):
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


class InviteRepresentativePost(CredenciamentoService):
    """Envia convite de representante para o e-mail indicado."""

    def reply(self):
        if not api.user.has_permission(MANAGE_EMPRESA, obj=self.context):
            raise Forbidden("Sem permissão para convidar representantes.")
        data = json_body(self.request)
        try:
            email = convidar_representante(
                self.context,
                data.get("email"),
                base_url=data.get("base_url"),
            )
        except ValueError as exc:
            return _erro(self.request, 400, str(exc))
        except Exception as exc:
            return _erro(
                self.request,
                502,
                f"Não foi possível enviar o convite: {exc}",
            )
        return {"email": email, "estado": "pendente"}


class RemoveRepresentativePost(CredenciamentoService):
    """Remove representante sem permitir retirar o último acesso empresarial."""

    def reply(self):
        if not api.user.has_permission(MANAGE_EMPRESA, obj=self.context):
            raise Forbidden("Sem permissão para remover representantes.")
        userid = json_body(self.request).get("userid")
        if not userid:
            raise BadRequest("Informe o identificador do representante.")
        try:
            remover_representante(self.context, userid)
        except ValueError as exc:
            return _erro(self.request, 400, str(exc))
        return {"userid": userid, "estado": "removido"}


class CompanyRepresentativesGet(CredenciamentoService):
    """Lista representantes e convites pendentes do espaço empresarial."""

    def reply(self):
        if not api.user.has_permission(MANAGE_EMPRESA, obj=self.context):
            raise Forbidden("Sem permissão para consultar representantes.")
        membership = api.portal.get_tool("portal_membership")
        representatives = []
        for userid, roles in self.context.get_local_roles():
            if "Representante" not in roles:
                continue
            member = membership.getMemberById(userid)
            representatives.append({
                "userid": userid,
                "email": member.getProperty("email") if member else "",
                "title": (member.getProperty("fullname", userid) if member else userid),
            })
        invitations = IAnnotations(self.context).get(
            REPRESENTATIVE_INVITATIONS_KEY,
            {},
        )
        pending = [
            {"email": item["email"], "estado": "pendente"}
            for item in invitations.values()
        ]
        return {"representantes": representatives, "convites": pending}


class AcceptInvitationPost(CredenciamentoService):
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


class DeclineInvitationPost(CredenciamentoService):
    """Recusa o convite e consome o token."""

    def reply(self):
        data = json_body(self.request)
        try:
            pessoa = recusar_convite(data.get("token"))
        except ValueError as exc:
            return _erro(self.request, 400, str(exc))
        return {"estado": pessoa.convite_estado}


class AcceptRepresentativeInvitationPost(CredenciamentoService):
    """Aceita convite empresarial; conta existente deve estar autenticada."""

    def reply(self):
        data = json_body(self.request)
        current = api.user.get_current()
        try:
            empresa = aceitar_convite_representante(
                data.get("token"),
                password=data.get("password"),
                userid=current.getId(),
            )
        except PermissionError as exc:
            return _erro(self.request, 403, str(exc))
        except ValueError as exc:
            return _erro(self.request, 400, str(exc))
        return {
            "empresa": empresa.title,
            "@id": empresa.absolute_url(),
            "estado": "aceito",
        }


class LeaveCompanyPost(CredenciamentoService):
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


class RemovePersonPost(CredenciamentoService):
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


class CreateSolicitationPost(CredenciamentoService):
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


class AddPersonToSolicitationPost(CredenciamentoService):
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


class ResubmitCredentialPost(CredenciamentoService):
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


class RevokeCredentialPost(CredenciamentoService):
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


class ResendNotificationPost(CredenciamentoService):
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


class MyPersonGet(CredenciamentoService):
    """Retorna somente o perfil Pessoa vinculado à conta autenticada."""

    def reply(self):
        current = api.user.get_current()
        userid = current.getId()
        if not userid or userid == "Anonymous User":
            raise Forbidden("Autentique-se para consultar seu perfil.")
        catalog = api.portal.get_tool("portal_catalog")
        for brain in catalog(portal_type="Pessoa"):
            pessoa = brain.getObject()
            if pessoa.userid != userid or pessoa.convite_estado != "aceito":
                continue
            marca = getattr(pessoa, "marca", None)
            marca = marca.to_object if marca else None
            credenciais = []
            for brain_credencial in catalog(portal_type="Credencial"):
                credencial = brain_credencial.getObject()
                relacao = getattr(credencial, "pessoa", None)
                if not relacao or aq_base(relacao.to_object) is not aq_base(pessoa):
                    continue
                credenciais.append({
                    "@id": credencial.absolute_url(),
                    "UID": credencial.UID(),
                    "title": credencial.title,
                    "review_state": api.content.get_state(credencial),
                    "codigo": getattr(credencial, "codigo", ""),
                    "nome_snapshot": getattr(
                        credencial,
                        "nome_snapshot",
                        "",
                    ),
                })
            return {
                "@id": pessoa.absolute_url(),
                "UID": pessoa.UID(),
                "title": pessoa.title,
                "email": pessoa.email,
                "funcao": pessoa.funcao,
                "marca": {
                    "@id": marca.absolute_url(),
                    "title": marca.title,
                }
                if marca
                else None,
                "credenciais": credenciais,
            }
        return {}


class EditionCredentialsGet(CredenciamentoService):
    """Lista credenciais da edição indicada somente para organizadores."""

    def reply(self):
        if not api.user.has_permission(MANAGE_EDICAO, obj=self.context):
            raise Forbidden("Sem permissão para analisar esta edição.")
        catalog = api.portal.get_tool("portal_catalog")
        items = []
        for brain in catalog(portal_type="Credencial"):
            credencial = brain.getObject()
            if aq_base(edicao_da_solicitacao(aq_parent(credencial))) is not aq_base(
                self.context
            ):
                continue
            relacao = getattr(credencial, "pessoa", None)
            pessoa = relacao.to_object if relacao else None
            items.append({
                "@id": credencial.absolute_url(),
                "UID": credencial.UID(),
                "title": credencial.title,
                "review_state": api.content.get_state(credencial),
                "codigo": getattr(credencial, "codigo", ""),
                "nome_snapshot": getattr(
                    credencial,
                    "nome_snapshot",
                    "",
                )
                or (pessoa.title if pessoa else ""),
                "funcao_snapshot": getattr(
                    credencial,
                    "funcao_snapshot",
                    "",
                ),
                "marca_snapshot": getattr(
                    credencial,
                    "marca_snapshot",
                    "",
                ),
            })
        return {"items": items}
