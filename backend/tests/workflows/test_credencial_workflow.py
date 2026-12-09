from datetime import date
from datetime import timedelta

from plone import api

import pytest


@pytest.mark.portal(roles=["Manager"])
class TestCredencialWorkflow:
    def _montar_solicitacao(self, portal, fazer_relacao, quantidade=2):
        hoje = date.today()
        edicao = api.content.create(
            container=portal["edicoes"],
            type="Edicao",
            id="edicao",
            title="Edição",
            data_abertura=hoje - timedelta(days=1),
            data_fechamento=hoje + timedelta(days=1),
        )
        api.content.transition(edicao, "abrir")

        empresa = api.content.create(
            container=portal["empresas"],
            type="Empresa",
            id="empresa",
            title="Empresa",
            cnpj="00.000.000/0001-00",
            contato_nome="Contato",
            contato_email="contato@example.com",
        )
        marca = api.content.create(
            container=empresa,
            type="Marca",
            id="marca",
            title="Marca",
            tipo="site",
        )
        solicitacao = api.content.create(
            container=empresa,
            type="Solicitacao",
            id="solicitacao",
            title="Solicitação",
            edicao=fazer_relacao(edicao),
        )

        credenciais = []
        for numero in range(quantidade):
            pessoa = api.content.create(
                container=empresa,
                type="Pessoa",
                id=f"pessoa-{numero}",
                title=f"Pessoa {numero}",
                email=f"pessoa{numero}@example.com",
                funcao="Repórter",
                marca=fazer_relacao(marca),
            )
            credencial = api.content.create(
                container=solicitacao,
                type="Credencial",
                id=f"credencial-{numero}",
                title=f"Credencial {numero}",
                pessoa=fazer_relacao(pessoa),
            )
            credenciais.append(credencial)
        return solicitacao, credenciais

    def test_workflow_por_pessoa_e_agregado(self, portal, fazer_relacao):
        solicitacao, (primeira, segunda) = self._montar_solicitacao(
            portal, fazer_relacao
        )

        assert api.content.get_state(primeira) == "pendente"
        assert api.content.get_state(segunda) == "pendente"
        assert solicitacao.estado_agregado() == "em_analise"

        api.content.transition(primeira, "aprovar")
        assert api.content.get_state(primeira) == "aprovada"
        assert api.content.get_state(segunda) == "pendente"
        assert solicitacao.estado_agregado() == "em_analise"

        api.content.transition(segunda, "rejeitar")
        assert api.content.get_state(segunda) == "rejeitada"
        assert solicitacao.estado_agregado() == "concluida"

        api.content.transition(segunda, "reenviar")
        assert api.content.get_state(segunda) == "pendente"
        assert solicitacao.estado_agregado() == "em_analise"

        api.content.transition(segunda, "rejeitar")
        api.content.transition(primeira, "revogar")
        assert api.content.get_state(primeira) == "revogada"
        assert api.content.get_state(segunda) == "rejeitada"
        assert solicitacao.estado_agregado() == "concluida"

    def test_agregado_no_catalogo(self, portal, fazer_relacao):
        solicitacao, _ = self._montar_solicitacao(portal, fazer_relacao)

        resultados = api.content.find(
            portal_type="Solicitacao", estado_agregado="em_analise"
        )
        assert solicitacao in [brain.getObject() for brain in resultados]

        for credencial in solicitacao.objectValues():
            api.content.transition(credencial, "rejeitar")

        resultados = api.content.find(
            portal_type="Solicitacao", estado_agregado="concluida"
        )
        assert solicitacao in [brain.getObject() for brain in resultados]
