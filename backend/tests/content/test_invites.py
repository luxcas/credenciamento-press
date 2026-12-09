from Acquisition import aq_base
from collective.MockMailHost.MockMailHost import MockMailHost
from datetime import date
from datetime import timedelta
from email import message_from_bytes
from lx.credenciamentopress.convites import aceitar_convite
from lx.credenciamentopress.convites import ConviteInvalido
from lx.credenciamentopress.convites import enviar_convite
from lx.credenciamentopress.convites import recusar_convite
from lx.credenciamentopress.convites import remover_pessoa
from lx.credenciamentopress.convites import sair_da_empresa
from lx.credenciamentopress.convites import VinculoAtivo
from lx.credenciamentopress.credenciamento import adicionar_pessoa
from lx.credenciamentopress.credenciamento import criar_solicitacao
from lx.credenciamentopress.credenciamento import decidir_credencial
from lx.credenciamentopress.credenciamento import revogar_credencial
from plone import api
from z3c.relationfield import RelationValue
from zope.component import getUtility
from zope.intid.interfaces import IIntIds

import pytest
import re


def relation(obj):
    intids = getUtility(IIntIds)
    try:
        int_id = intids.getId(obj)
    except KeyError:
        int_id = intids.register(obj)
    return RelationValue(int_id)


@pytest.mark.portal(roles=["Manager"])
class TestInvites:
    def setup_method(self):
        self.counter = 0

    def _fixtures(self, portal, suffix=""):
        self.counter += 1
        suffix = suffix or str(self.counter)
        hoje = date.today()
        edicao = api.content.create(
            container=portal["edicoes"],
            type="Edicao",
            id=f"edicao-{suffix}",
            title=f"Edição {suffix}",
            data_abertura=hoje - timedelta(days=1),
            data_fechamento=hoje + timedelta(days=2),
        )
        api.content.transition(edicao, "abrir")
        empresa = api.content.create(
            container=portal["empresas"],
            type="Empresa",
            id=f"empresa-{suffix}",
            title=f"Empresa {suffix}",
            cnpj=f"00.000.000/000{suffix[-1]}-00",
            contato_nome="Contato",
            contato_email=f"empresa{suffix}@example.com",
        )
        marca = api.content.create(
            container=empresa,
            type="Marca",
            id=f"marca-{suffix}",
            title=f"Marca {suffix}",
            tipo="site",
        )
        pessoa = api.content.create(
            container=empresa,
            type="Pessoa",
            id=f"pessoa-{suffix}",
            title="Profissional",
            email=f"profissional{suffix}@example.com",
            funcao="A confirmar",
            marca=relation(marca),
        )
        return edicao, empresa, marca, pessoa

    def _mock_mailhost(self, portal):
        portal._delObject("MailHost")
        portal._setObject("MailHost", MockMailHost("MailHost"))
        return portal.MailHost

    def _convidar(self, portal, fixtures, email=None):
        edicao, _, _, pessoa = fixtures
        mailhost = self._mock_mailhost(portal)
        userid = enviar_convite(pessoa, edicao, email=email)
        assert len(mailhost.messages) == 1
        message = message_from_bytes(mailhost.messages[0])
        body = message.get_payload(decode=True).decode("utf-8")
        token = re.search(r"token=([A-Za-z0-9_-]+)", body).group(1)
        return userid, token, mailhost

    def test_convidar_cria_conta_token_unico_e_envia_email(self, portal):
        fixtures = self._fixtures(portal)
        _, token, mailhost = self._convidar(portal, fixtures)
        pessoa = fixtures[3]

        assert token
        assert pessoa.userid
        assert pessoa.convite_estado == "pendente"
        assert api.user.get(userid=pessoa.userid) is not None
        message = message_from_bytes(mailhost.messages[0])
        assert "token=" in message.get_payload(decode=True).decode("utf-8")
        with pytest.raises(ConviteInvalido):
            aceitar_convite(
                token + "x", "senha-segura", "Nome", "Repórter", fixtures[2]
            )

    def test_aceite_define_senha_e_confirma_dados(self, portal):
        fixtures = self._fixtures(portal)
        userid, token, _ = self._convidar(portal, fixtures)
        pessoa = aceitar_convite(
            token, "senha-segura-123", "Nome Profissional", "Repórter", fixtures[2]
        )

        assert pessoa.userid == userid
        assert pessoa.title == "Nome Profissional"
        assert pessoa.funcao == "Repórter"
        assert aq_base(pessoa.marca.to_object) is aq_base(fixtures[2])
        assert pessoa.convite_estado == "aceito"
        assert "Owner" in pessoa.get_local_roles_for_userid(userid)
        with pytest.raises(ConviteInvalido):
            aceitar_convite(token, "senha-segura-123", "Nome", "Repórter", fixtures[2])

    def test_fluxo_integrado_convite_ate_revogacao(self, portal):
        edicao, empresa, marca, pessoa = self._fixtures(portal, "integrado")
        userid, token, _ = self._convidar(
            portal,
            (edicao, empresa, marca, pessoa),
            "integrado@example.com",
        )

        aceita = aceitar_convite(
            token,
            "senha-segura-123",
            "Pessoa Integrada",
            "Repórter",
            marca,
        )
        solicitacao = criar_solicitacao(empresa, edicao)
        credencial = adicionar_pessoa(solicitacao, aceita)
        decidir_credencial(credencial, "aprovar")

        assert aceita.userid == userid
        assert api.content.get_state(credencial) == "aprovada"
        assert credencial.codigo == f"{edicao.data_abertura.year}-0001"
        assert credencial.nome_snapshot == "Pessoa Integrada"

        revogar_credencial(credencial)

        assert api.content.get_state(credencial) == "revogada"
        assert credencial in solicitacao.objectValues()

    def test_recusa_consumindo_convite(self, portal):
        fixtures = self._fixtures(portal)
        _, token, _ = self._convidar(portal, fixtures)

        pessoa = recusar_convite(token)

        assert pessoa.convite_estado == "recusado"
        with pytest.raises(ConviteInvalido):
            recusar_convite(token)

    def test_bloqueia_vinculo_ativo_e_libera_troca_apos_saida(self, portal):
        first = self._fixtures(portal)
        userid, token, _ = self._convidar(portal, first, "mesma@example.com")
        aceitar_convite(token, "senha-segura-123", "Nome", "Repórter", first[2])

        second = self._fixtures(portal)
        _, token2, _ = self._convidar(portal, second, "mesma@example.com")
        with pytest.raises(VinculoAtivo):
            aceitar_convite(token2, "senha-segura-123", "Nome", "Repórter", second[2])

        sair_da_empresa(first[3], userid=userid)
        aceitar_convite(token2, "senha-segura-123", "Nome", "Repórter", second[2])
        assert second[3].convite_estado == "aceito"

    def test_saida_revoga_credencial_e_preserva_registro(self, portal):
        fixtures = self._fixtures(portal)
        userid, token, _ = self._convidar(portal, fixtures)
        pessoa = aceitar_convite(
            token, "senha-segura-123", "Nome", "Repórter", fixtures[2]
        )
        solicitation = api.content.create(
            container=fixtures[1],
            type="Solicitacao",
            id="solicitacao-saida",
            title="Solicitação",
            edicao=relation(fixtures[0]),
        )
        credencial = api.content.create(
            container=solicitation,
            type="Credencial",
            id="credencial-saida",
            title="Credencial",
            pessoa=relation(pessoa),
        )
        api.content.transition(credencial, "aprovar")

        sair_da_empresa(pessoa, userid=userid)

        assert api.content.get_state(credencial) == "revogada"
        assert credencial in solicitation.objectValues()
        assert pessoa.convite_estado == "saiu"

    def test_representante_remove_pessoa_sem_apagar_historico(self, portal):
        fixtures = self._fixtures(portal)
        _, token, _ = self._convidar(portal, fixtures)
        pessoa = aceitar_convite(
            token, "senha-segura-123", "Nome", "Repórter", fixtures[2]
        )
        solicitation = api.content.create(
            container=fixtures[1],
            type="Solicitacao",
            id="solicitacao-remocao",
            title="Solicitação",
            edicao=relation(fixtures[0]),
        )
        credencial = api.content.create(
            container=solicitation,
            type="Credencial",
            id="credencial-remocao",
            title="Credencial",
            pessoa=relation(pessoa),
        )
        api.content.transition(credencial, "aprovar")

        remover_pessoa(pessoa, fixtures[1])

        assert pessoa.convite_estado == "saiu"
        assert api.content.get_state(credencial) == "revogada"
        assert credencial in solicitation.objectValues()
