from datetime import date
from datetime import timedelta
from lx.credenciamentopress.services.people import EditionCredentialsGet
from lx.credenciamentopress.services.people import MyPersonGet
from lx.credenciamentopress.services.sources import CompanySourcesGet
from plone import api

import pytest


@pytest.mark.portal(roles=["Manager"])
class TestCredenciamentoServices:
    def _edicao(self, portal, suffix):
        today = date.today()
        return api.content.create(
            container=portal["edicoes"],
            type="Edicao",
            id=f"edicao-service-{suffix}",
            title=f"Edição {suffix}",
            data_abertura=today - timedelta(days=1),
            data_fechamento=today + timedelta(days=1),
        )

    def test_fonte_de_marcas_disponivel_no_contexto_da_empresa(self, portal):
        empresa = api.content.create(
            container=portal["empresas"],
            type="Empresa",
            id="empresa-marca-source",
            title="Empresa da fonte",
            cnpj="00.000.000/0001-00",
            contato_nome="Contato",
            contato_email="contato@example.com",
        )
        marca = api.content.create(
            container=empresa,
            type="Marca",
            id="marca-source",
            title="Marca disponível",
            tipo="site",
        )

        service = CompanySourcesGet.__new__(CompanySourcesGet)
        service.context = empresa
        service.request = portal.REQUEST
        service.params = ["marca"]
        response = service.reply()

        assert any(
            item.get("token") == marca.UID() for item in response.get("items", [])
        )

    def test_endpoint_da_edicao_retorna_somente_suas_credenciais(
        self, portal, fazer_relacao
    ):
        edicao = self._edicao(portal, "a")
        outra_edicao = self._edicao(portal, "b")
        api.content.transition(edicao, "abrir")
        api.content.transition(outra_edicao, "abrir")
        empresa = api.content.create(
            container=portal["empresas"],
            type="Empresa",
            id="empresa-service",
            title="Empresa teste",
            cnpj="00.000.000/0001-00",
            contato_nome="Contato",
            contato_email="contato@example.com",
        )
        marca = api.content.create(
            container=empresa,
            type="Marca",
            id="marca-service",
            title="Marca teste",
            tipo="site",
        )
        pessoa = api.content.create(
            container=empresa,
            type="Pessoa",
            id="pessoa-service",
            title="Repórter teste",
            email="reporter@example.com",
            funcao="Repórter",
            marca=fazer_relacao(marca),
        )
        credenciais = []
        for index, edicao_atual in enumerate((edicao, outra_edicao)):
            solicitacao = api.content.create(
                container=empresa,
                type="Solicitacao",
                id=f"solicitacao-service-{index}",
                title=f"Solicitação {index}",
                edicao=fazer_relacao(edicao_atual),
            )
            credenciais.append(
                api.content.create(
                    container=solicitacao,
                    type="Credencial",
                    id=f"credencial-service-{index}",
                    title=f"Credencial {index}",
                    pessoa=fazer_relacao(pessoa),
                )
            )

        service = EditionCredentialsGet()
        service.context = edicao
        service.request = portal.REQUEST
        response = service.reply()

        assert [item["@id"] for item in response["items"]] == [
            credenciais[0].absolute_url()
        ]
        assert response["items"][0]["review_state"] == "pendente"
        assert response["items"][0]["nome_snapshot"] == "Repórter teste"

    def test_endpoint_pessoa_retorna_so_perfil_da_conta_atual(
        self, portal, fazer_relacao
    ):
        empresa = api.content.create(
            container=portal["empresas"],
            type="Empresa",
            id="empresa-my-person",
            title="Minha empresa",
            cnpj="11.111.111/0001-11",
            contato_nome="Contato",
            contato_email="contato@example.com",
        )
        marca = api.content.create(
            container=empresa,
            type="Marca",
            id="marca-my-person",
            title="Minha marca",
            tipo="site",
        )
        pessoa = api.content.create(
            container=empresa,
            type="Pessoa",
            id="pessoa-my-person",
            title="Meu perfil",
            email="manager@example.com",
            funcao="Editor",
            marca=fazer_relacao(marca),
        )
        pessoa.userid = api.user.get_current().getId()
        pessoa.convite_estado = "aceito"

        service = MyPersonGet()
        service.context = portal
        service.request = portal.REQUEST
        response = service.reply()

        assert response["@id"] == pessoa.absolute_url()
        assert response["title"] == "Meu perfil"
        assert response["credenciais"] == []
