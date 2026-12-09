from datetime import date
from datetime import timedelta
from email import message_from_bytes
from email.header import decode_header
from email.header import make_header

from collective.MockMailHost.MockMailHost import MockMailHost
from lx.credenciamentopress.credenciamento import adicionar_pessoa
from lx.credenciamentopress.credenciamento import criar_solicitacao
from lx.credenciamentopress.credenciamento import decidir_credencial
from lx.credenciamentopress.credenciamento import revogar_credencial
from lx.credenciamentopress.notificacoes import reenviar_notificacao
from lx.credenciamentopress.security import grant_representante
from plone import api

import pytest


@pytest.mark.portal(roles=["Manager"])
class TestNotificacoes:
    def _setup(self, portal, fazer_relacao):
        hoje = date.today()
        edicao = api.content.create(
            container=portal["edicoes"],
            type="Edicao",
            id="edicao-notificacoes",
            title="Edição notificações",
            data_abertura=hoje - timedelta(days=1),
            data_fechamento=hoje + timedelta(days=2),
        )
        api.content.transition(edicao, "abrir")
        empresa = api.content.create(
            container=portal["empresas"],
            type="Empresa",
            id="empresa-notificacoes",
            title="Empresa notícias",
            cnpj="00.000.000/0001-88",
            contato_nome="Contato",
            contato_email="empresa-notificacoes@example.com",
        )
        representante = api.user.create(
            username="representante-notificacoes",
            email="representante-notificacoes@example.com",
        )
        grant_representante(empresa, representante.getId())
        marca = api.content.create(
            container=empresa,
            type="Marca",
            id="marca-notificacoes",
            title="Marca notícias",
            tipo="site",
        )
        solicitacao = criar_solicitacao(empresa, edicao)
        pessoas = []
        for numero in range(3):
            pessoa = api.content.create(
                container=empresa,
                type="Pessoa",
                id=f"pessoa-notificacoes-{numero}",
                title=f"Profissional {numero}",
                email=f"profissional-{numero}@example.com",
                funcao="Repórter",
                marca=fazer_relacao(marca),
            )
            pessoa.userid = f"profissional-{numero}"
            pessoa.convite_estado = "aceito"
            pessoas.append(pessoa)
        credenciais = [adicionar_pessoa(solicitacao, pessoa) for pessoa in pessoas]

        portal._delObject("MailHost")
        portal._setObject("MailHost", MockMailHost("MailHost"))
        return portal.MailHost, credenciais

    def test_notifica_pessoa_e_representante_em_cada_transicao(
        self, portal, fazer_relacao
    ):
        mailhost, (aprovada, rejeitada, revogada) = self._setup(
            portal, fazer_relacao
        )

        decidir_credencial(aprovada, "aprovar")
        decidir_credencial(rejeitada, "rejeitar")
        decidir_credencial(revogada, "aprovar")
        revogar_credencial(revogada)

        assert len(mailhost.messages) == 8
        recipients = "\n".join(str(value) for value in mailhost.messages_to)
        assert recipients.count("representante-notificacoes@example.com") == 4
        assert "profissional-0@example.com" in recipients
        assert "profissional-1@example.com" in recipients
        assert "profissional-2@example.com" in recipients
        subjects = [
            str(make_header(decode_header(message_from_bytes(message)["Subject"])))
            for message in mailhost.messages
        ]
        assert "Credencial aprovada" in subjects
        assert "Credenciamento não aprovado" in subjects
        assert "Credencial revogada" in subjects

    def test_falha_de_email_nao_desfaz_aprovacao(
        self, portal, fazer_relacao, caplog
    ):
        mailhost, (credencial, _, _) = self._setup(portal, fazer_relacao)

        def falhar(*args, **kwargs):
            raise OSError("SMTP indisponível")

        mailhost.send = falhar
        decidir_credencial(credencial, "aprovar")

        assert api.content.get_state(credencial) == "aprovada"
        assert credencial.codigo
        assert "Falha ao enviar notificação aprovada" in caplog.text

    def test_notificacao_pode_ser_reenviada(self, portal, fazer_relacao):
        mailhost, (_, credencial, _) = self._setup(portal, fazer_relacao)
        decidir_credencial(credencial, "rejeitar")
        mailhost.reset()

        enviados = reenviar_notificacao(credencial)

        assert enviados == 2
        assert len(mailhost.messages) == 2
