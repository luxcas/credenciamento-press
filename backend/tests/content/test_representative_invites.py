from Acquisition import aq_base
from collective.MockMailHost.MockMailHost import MockMailHost
from email import message_from_bytes
from lx.credenciamentopress.convites import aceitar_convite_representante
from lx.credenciamentopress.convites import convidar_representante
from lx.credenciamentopress.convites import remover_representante
from lx.credenciamentopress.security import grant_representante
from lx.credenciamentopress.security import revoke_representante
from plone import api

import pytest
import re


@pytest.mark.portal(roles=["Manager"])
class TestConvitesRepresentantes:
    def _empresa(self, portal, suffix):
        return api.content.create(
            container=portal["empresas"],
            type="Empresa",
            id=f"empresa-representante-{suffix}",
            title=f"Empresa {suffix}",
            cnpj="00.000.000/0001-00",
            contato_nome="Contato",
            contato_email=f"empresa-{suffix}@example.com",
        )

    def _mailhost(self, portal):
        if "MailHost" in portal:
            portal._delObject("MailHost")
        portal._setObject("MailHost", MockMailHost("MailHost"))
        return portal.MailHost

    def _token(self, mailhost):
        message = message_from_bytes(mailhost.messages[0])
        body = message.get_payload(decode=True).decode("utf-8")
        return re.search(r"aceitar-representante=([A-Za-z0-9_-]+)", body).group(1)

    def test_nova_conta_so_recebe_papel_apos_aceite(self, portal):
        empresa = self._empresa(portal, "nova")
        mailhost = self._mailhost(portal)
        email = "nova-representante@example.com"

        convidar_representante(
            empresa,
            email,
            base_url="https://frontend.example.com",
        )

        userid = api.user.get(username=email).getId()
        assert len(mailhost.messages) == 1
        assert "Representante" not in empresa.get_local_roles_for_userid(userid)
        assert "https://frontend.example.com/credenciamento?" in (
            message_from_bytes(mailhost.messages[0])
            .get_payload(decode=True)
            .decode("utf-8")
        )
        senha_teste = "senha-segura-123"
        aceita = aceitar_convite_representante(
            self._token(mailhost),
            password=senha_teste,
        )

        assert aq_base(aceita) is aq_base(empresa)
        assert "Representante" in empresa.get_local_roles_for_userid(userid)
        with pytest.raises(ValueError, match="inválido"):
            aceitar_convite_representante(
                self._token(mailhost),
                password=senha_teste,
            )

    def test_conta_existente_autentica_e_remocao_preserva_ultimo_representante(
        self, portal
    ):
        empresa = self._empresa(portal, "existente")
        owner = api.user.create(
            username="owner-representante",
            email="owner-representante@example.com",
        )
        invited_email = "convidado-representante@example.com"
        invited = api.user.create(username=invited_email, email=invited_email)
        revoke_representante(empresa, api.user.get_current().getId())
        grant_representante(empresa, owner.getId())
        mailhost = self._mailhost(portal)

        convidar_representante(empresa, invited_email)
        token = self._token(mailhost)
        with pytest.raises(PermissionError, match="Entre na conta"):
            aceitar_convite_representante(token, userid=owner.getId())
        aceitar_convite_representante(token, userid=invited.getId())
        remover_representante(empresa, invited.getId())

        assert "Representante" not in empresa.get_local_roles_for_userid(
            invited.getId()
        )
        with pytest.raises(ValueError, match="ao menos um"):
            remover_representante(empresa, owner.getId())
