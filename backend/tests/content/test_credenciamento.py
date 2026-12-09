from datetime import date
from datetime import timedelta

from Acquisition import aq_base
from lx.credenciamentopress.credenciamento import SolicitacaoDuplicada
from lx.credenciamentopress.credenciamento import adicionar_pessoa
from lx.credenciamentopress.credenciamento import criar_solicitacao
from lx.credenciamentopress.credenciamento import decidir_credencial
from lx.credenciamentopress.credenciamento import reenviar_credencial
from lx.credenciamentopress.credenciamento import revogar_credencial
from lx.credenciamentopress.rules import JanelaFechada
from plone import api

import pytest


@pytest.mark.portal(roles=["Manager"])
class TestSolicitacoes:
    def _montar(self, portal, fazer_relacao, suffix=""):
        hoje = date.today()
        suffix = suffix or "principal"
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
            cnpj="00.000.000/0001-00",
            contato_nome="Contato",
            contato_email=f"{suffix}@example.com",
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
            title=f"Pessoa {suffix}",
            email=f"pessoa-{suffix}@example.com",
            funcao="Repórter",
            marca=fazer_relacao(marca),
        )
        pessoa.userid = f"pessoa-{suffix}"
        pessoa.convite_estado = "aceito"
        return edicao, empresa, pessoa

    def test_uma_solicitacao_por_empresa_e_edicao(
        self, portal, fazer_relacao
    ):
        edicao, empresa, _ = self._montar(portal, fazer_relacao)

        solicitacao = criar_solicitacao(empresa, edicao)

        assert solicitacao in empresa.objectValues()
        with pytest.raises(SolicitacaoDuplicada):
            criar_solicitacao(empresa, edicao)

    def test_adicionar_pessoa_cria_credencial_pendente(
        self, portal, fazer_relacao
    ):
        edicao, empresa, pessoa = self._montar(portal, fazer_relacao)
        solicitacao = criar_solicitacao(empresa, edicao)

        credencial = adicionar_pessoa(solicitacao, pessoa)

        assert credencial in solicitacao.objectValues()
        assert api.content.get_state(credencial) == "pendente"
        assert aq_base(credencial.pessoa.to_object) is aq_base(pessoa)

    def test_nao_adiciona_pessoa_de_outra_empresa(
        self, portal, fazer_relacao
    ):
        edicao, empresa, _ = self._montar(portal, fazer_relacao)
        _, outra_empresa, outra_pessoa = self._montar(
            portal, fazer_relacao, suffix="outra"
        )
        assert outra_empresa is not empresa
        solicitacao = criar_solicitacao(empresa, edicao)

        with pytest.raises(ValueError, match="pertencer à empresa"):
            adicionar_pessoa(solicitacao, outra_pessoa)

    def test_inclusao_com_janela_fechada_e_recusada(
        self, portal, fazer_relacao
    ):
        edicao, empresa, pessoa = self._montar(portal, fazer_relacao)
        solicitacao = criar_solicitacao(empresa, edicao)
        api.content.transition(edicao, "encerrar")

        with pytest.raises(JanelaFechada):
            adicionar_pessoa(solicitacao, pessoa)

    def test_decisoes_sao_independentes_e_aprovacao_emite_credencial(
        self, portal, fazer_relacao
    ):
        hoje = date.today()
        edicao = api.content.create(
            container=portal["edicoes"],
            type="Edicao",
            id="edicao-decisao",
            title="Edição decisão",
            data_abertura=hoje - timedelta(days=1),
            data_fechamento=hoje + timedelta(days=2),
        )
        api.content.transition(edicao, "abrir")
        empresa = api.content.create(
            container=portal["empresas"],
            type="Empresa",
            id="empresa-decisao",
            title="Empresa decisão",
            cnpj="00.000.000/0001-22",
            contato_nome="Contato",
            contato_email="decisao@example.com",
        )
        marca = api.content.create(
            container=empresa,
            type="Marca",
            id="marca-decisao",
            title="Marca decisão",
            tipo="site",
        )
        solicitacao = criar_solicitacao(empresa, edicao)
        pessoas = []
        for numero in range(3):
            pessoa = api.content.create(
                container=empresa,
                type="Pessoa",
                id=f"pessoa-decisao-{numero}",
                title=f"Profissional {numero}",
                email=f"profissional{numero}@example.com",
                funcao=f"Função {numero}",
                marca=fazer_relacao(marca),
            )
            pessoa.userid = f"profissional-{numero}"
            pessoa.convite_estado = "aceito"
            pessoas.append(pessoa)
        primeira, segunda, terceira = [
            adicionar_pessoa(solicitacao, pessoa) for pessoa in pessoas
        ]

        decidir_credencial(primeira, "aprovar")

        assert api.content.get_state(primeira) == "aprovada"
        assert api.content.get_state(segunda) == "pendente"
        assert primeira.codigo == f"{hoje.year}-0001"
        assert primeira.nome_snapshot == "Profissional 0"
        assert primeira.funcao_snapshot == "Função 0"
        assert primeira.marca_snapshot == "Marca decisão"
        assert segunda.codigo is None

        decidir_credencial(segunda, "rejeitar")
        assert api.content.get_state(segunda) == "rejeitada"
        assert segunda.codigo is None
        decidir_credencial(terceira, "aprovar")
        assert terceira.codigo == f"{hoje.year}-0002"

    def test_reenvio_e_lista_viva_apos_conclusao(
        self, portal, fazer_relacao
    ):
        edicao, empresa, pessoa = self._montar(portal, fazer_relacao)
        solicitacao = criar_solicitacao(empresa, edicao)
        rejeitada = adicionar_pessoa(solicitacao, pessoa)
        decidir_credencial(rejeitada, "rejeitar")
        assert solicitacao.estado_agregado() == "concluida"

        reenviar_credencial(rejeitada)
        assert api.content.get_state(rejeitada) == "pendente"
        assert solicitacao.estado_agregado() == "em_analise"

        api.content.transition(rejeitada, "rejeitar")
        pessoa_nova = api.content.create(
            container=empresa,
            type="Pessoa",
            id="pessoa-nova-lista-viva",
            title="Pessoa nova",
            email="pessoa-nova@example.com",
            funcao="Repórter",
            marca=pessoa.marca,
        )
        pessoa_nova.userid = "pessoa-nova"
        pessoa_nova.convite_estado = "aceito"
        nova_credencial = adicionar_pessoa(solicitacao, pessoa_nova)
        assert solicitacao.estado_agregado() == "em_analise"
        assert api.content.get_state(nova_credencial) == "pendente"

        api.content.transition(nova_credencial, "aprovar")
        revogar_credencial(nova_credencial)
        assert api.content.get_state(nova_credencial) == "revogada"
        assert nova_credencial in solicitacao.objectValues()

    def test_reenvio_fora_da_janela_e_recusado(self, portal, fazer_relacao):
        edicao, empresa, pessoa = self._montar(portal, fazer_relacao)
        solicitacao = criar_solicitacao(empresa, edicao)
        credencial = adicionar_pessoa(solicitacao, pessoa)
        decidir_credencial(credencial, "rejeitar")
        api.content.transition(edicao, "encerrar")

        with pytest.raises(JanelaFechada):
            reenviar_credencial(credencial)
