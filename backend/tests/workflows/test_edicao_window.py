from datetime import date
from datetime import timedelta

from lx.credenciamentopress.rules import JanelaFechada
from lx.credenciamentopress.rules import edicao_esta_aberta
from lx.credenciamentopress.rules import validar_convite
from lx.credenciamentopress.rules import validar_janela
from plone import api

import pytest


@pytest.mark.portal(roles=["Manager"])
class TestEdicaoEJanela:
    def _edicao(
        self,
        portal,
        id_="edicao",
        abertura=None,
        fechamento=None,
        abrir=True,
    ):
        hoje = date.today()
        edicao = api.content.create(
            container=portal["edicoes"],
            type="Edicao",
            id=id_,
            title=f"Edição {id_}",
            data_abertura=abertura or hoje - timedelta(days=1),
            data_fechamento=fechamento or hoje + timedelta(days=1),
        )
        if abrir:
            api.content.transition(edicao, "abrir")
        return edicao

    def _empresa(self, portal, id_="empresa"):
        return api.content.create(
            container=portal["empresas"],
            type="Empresa",
            id=id_,
            title=f"Empresa {id_}",
            cnpj="00.000.000/0001-00",
            contato_nome="Contato",
            contato_email="contato@example.com",
        )

    def _solicitar(self, empresa, edicao, fazer_relacao, id_="solicitacao"):
        return api.content.create(
            container=empresa,
            type="Solicitacao",
            id=id_,
            title=f"Solicitação {id_}",
            edicao=fazer_relacao(edicao),
        )

    def test_ciclo_de_vida(self, portal):
        edicao = self._edicao(portal, abrir=False)
        assert api.content.get_state(edicao) == "rascunho"

        api.content.transition(edicao, "abrir")
        assert api.content.get_state(edicao) == "aberta"

        api.content.transition(edicao, "encerrar")
        assert api.content.get_state(edicao) == "encerrada"

        api.content.transition(edicao, "reabrir")
        assert api.content.get_state(edicao) == "aberta"

        api.content.transition(edicao, "encerrar")
        api.content.transition(edicao, "arquivar")
        assert api.content.get_state(edicao) == "arquivada"

    def test_janela_por_estado_e_datas(self, portal):
        hoje = date.today()
        edicao = self._edicao(
            portal,
            abertura=hoje - timedelta(days=2),
            fechamento=hoje + timedelta(days=2),
        )

        assert edicao_esta_aberta(edicao, hoje=hoje)
        assert not edicao_esta_aberta(edicao, hoje=hoje - timedelta(days=3))
        assert not edicao_esta_aberta(edicao, hoje=hoje + timedelta(days=3))

        validar_janela(edicao, hoje=hoje)

        api.content.transition(edicao, "encerrar")
        assert not edicao_esta_aberta(edicao, hoje=hoje)
        with pytest.raises(JanelaFechada):
            validar_janela(edicao, hoje=hoje)

    def test_rascunho_recusa_solicitacao(self, portal, fazer_relacao):
        edicao = self._edicao(portal, id_="rascunho", abrir=False)
        empresa = self._empresa(portal, id_="empresa-rascunho")

        with pytest.raises(JanelaFechada):
            self._solicitar(empresa, edicao, fazer_relacao)

    def test_antes_da_data_recusa(self, portal, fazer_relacao):
        hoje = date.today()
        edicao = self._edicao(
            portal,
            id_="futura",
            abertura=hoje + timedelta(days=1),
            fechamento=hoje + timedelta(days=5),
        )
        empresa = self._empresa(portal, id_="empresa-futura")

        with pytest.raises(JanelaFechada):
            self._solicitar(empresa, edicao, fazer_relacao)

    def test_dentro_da_janela_aceita(self, portal, fazer_relacao):
        edicao = self._edicao(portal, id_="aberta")
        empresa = self._empresa(portal, id_="empresa-aberta")

        solicitacao = self._solicitar(empresa, edicao, fazer_relacao)
        assert solicitacao in empresa.objectValues()

    def test_apos_a_data_recusa(self, portal, fazer_relacao):
        hoje = date.today()
        edicao = self._edicao(
            portal,
            id_="passada",
            abertura=hoje - timedelta(days=5),
            fechamento=hoje - timedelta(days=1),
        )
        empresa = self._empresa(portal, id_="empresa-passada")

        with pytest.raises(JanelaFechada):
            self._solicitar(empresa, edicao, fazer_relacao)

    def test_apos_encerrar_recusa_e_reabrir_permite(self, portal, fazer_relacao):
        edicao = self._edicao(portal, id_="reabre")
        empresa = self._empresa(portal, id_="empresa-reabre")

        api.content.transition(edicao, "encerrar")
        with pytest.raises(JanelaFechada):
            self._solicitar(empresa, edicao, fazer_relacao, id_="recusada")

        api.content.transition(edicao, "reabrir")
        solicitacao = self._solicitar(
            empresa, edicao, fazer_relacao, id_="aceita"
        )
        assert solicitacao in empresa.objectValues()

    def test_credencial_respeita_janela(self, portal, fazer_relacao):
        edicao = self._edicao(portal, id_="credencial")
        empresa = self._empresa(portal, id_="empresa-credencial")
        marca = api.content.create(
            container=empresa,
            type="Marca",
            id="marca",
            title="Marca",
            tipo="site",
        )
        pessoa = api.content.create(
            container=empresa,
            type="Pessoa",
            id="pessoa",
            title="Pessoa",
            email="pessoa@example.com",
            funcao="Repórter",
            marca=fazer_relacao(marca),
        )
        solicitacao = self._solicitar(empresa, edicao, fazer_relacao)

        api.content.transition(edicao, "encerrar")
        with pytest.raises(JanelaFechada):
            api.content.create(
                container=solicitacao,
                type="Credencial",
                id="recusada",
                title="Recusada",
                pessoa=fazer_relacao(pessoa),
            )

    def test_decisao_permitida_com_janela_fechada(self, portal, fazer_relacao):
        edicao = self._edicao(portal, id_="decisao")
        empresa = self._empresa(portal, id_="empresa-decisao")
        marca = api.content.create(
            container=empresa,
            type="Marca",
            id="marca",
            title="Marca",
            tipo="site",
        )
        pessoa = api.content.create(
            container=empresa,
            type="Pessoa",
            id="pessoa",
            title="Pessoa",
            email="pessoa@example.com",
            funcao="Repórter",
            marca=fazer_relacao(marca),
        )
        solicitacao = self._solicitar(empresa, edicao, fazer_relacao)
        credencial = api.content.create(
            container=solicitacao,
            type="Credencial",
            id="credencial",
            title="Credencial",
            pessoa=fazer_relacao(pessoa),
        )

        api.content.transition(edicao, "encerrar")
        api.content.transition(credencial, "aprovar")
        assert api.content.get_state(credencial) == "aprovada"

    def test_convite_respeita_janela(self, portal):
        edicao = self._edicao(portal, id_="convite")

        validar_convite(edicao)

        api.content.transition(edicao, "encerrar")
        with pytest.raises(JanelaFechada):
            validar_convite(edicao)
