from datetime import date
from datetime import timedelta

from AccessControl.users import nobody
from lx.credenciamentopress.security import grant_pessoa
from lx.credenciamentopress.security import grant_representante
from plone import api

import pytest


REVIEW = "lx.credenciamentopress: Review Credencial"
SUBMIT = "lx.credenciamentopress: Submit Credencial"
REVOKE = "lx.credenciamentopress: Revoke Credencial"
ADD_EDICAO = "lx.credenciamentopress: Add Edicao"
ADD_EMPRESA = "lx.credenciamentopress: Add Empresa"
ADD_MARCA = "lx.credenciamentopress: Add Marca"
ADD_PESSOA = "lx.credenciamentopress: Add Pessoa"
ADD_SOLICITACAO = "lx.credenciamentopress: Add Solicitacao"
MANAGE_EDICAO = "lx.credenciamentopress: Manage Edicao"


@pytest.mark.portal(roles=["Manager"])
class TestPermissoes:
    def _usuario(self, nome):
        return api.user.create(
            email=f"{nome}@example.com",
            username=nome,
        )

    def _montar(self, portal, fazer_relacao):
        for nome in (
            "organizador",
            "representante",
            "pessoa",
            "outro-representante",
            "membro",
        ):
            self._usuario(nome)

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
        pessoa = api.content.create(
            container=empresa,
            type="Pessoa",
            id="pessoa",
            title="Pessoa",
            email="pessoa@example.com",
            funcao="Repórter",
            marca=fazer_relacao(marca),
        )
        solicitacao = api.content.create(
            container=empresa,
            type="Solicitacao",
            id="solicitacao",
            title="Solicitação",
            edicao=fazer_relacao(edicao),
        )
        credencial = api.content.create(
            container=solicitacao,
            type="Credencial",
            id="credencial",
            title="Credencial",
            pessoa=fazer_relacao(pessoa),
        )
        outra_pessoa = api.content.create(
            container=empresa,
            type="Pessoa",
            id="outra-pessoa",
            title="Outra pessoa",
            email="outra@example.com",
            funcao="Fotógrafo",
            marca=fazer_relacao(marca),
        )
        outra_credencial = api.content.create(
            container=solicitacao,
            type="Credencial",
            id="outra-credencial",
            title="Outra credencial",
            pessoa=fazer_relacao(outra_pessoa),
        )

        empresa_2 = api.content.create(
            container=portal["empresas"],
            type="Empresa",
            id="empresa-2",
            title="Empresa 2",
            cnpj="11.111.111/0001-11",
            contato_nome="Outro contato",
            contato_email="outro@example.com",
        )

        api.user.grant_roles(username="organizador", roles=["Organizador"])
        grant_representante(empresa, "representante")
        grant_pessoa(pessoa, credencial, "pessoa")
        grant_representante(empresa_2, "outro-representante")

        return {
            "edicao": edicao,
            "empresa": empresa,
            "empresa_2": empresa_2,
            "solicitacao": solicitacao,
            "credencial": credencial,
            "outra_credencial": outra_credencial,
            "pessoa": pessoa,
        }

    def _tem(self, usuario, permissao, obj):
        return api.user.has_permission(permissao, username=usuario, obj=obj)

    def test_organizador_pode_gerir_e_revisar(self, portal, fazer_relacao):
        dados = self._montar(portal, fazer_relacao)

        assert self._tem("organizador", "View", dados["credencial"])
        assert self._tem("organizador", REVIEW, dados["credencial"])
        assert self._tem("organizador", MANAGE_EDICAO, dados["edicao"])
        assert self._tem("organizador", ADD_EDICAO, portal["edicoes"])
        assert self._tem("organizador", ADD_EMPRESA, portal["empresas"])
        assert self._tem("organizador", "Modify portal content", dados["empresa"])

    def test_representante_gerencia_apenas_a_propria_empresa(
        self, portal, fazer_relacao
    ):
        dados = self._montar(portal, fazer_relacao)

        assert self._tem("representante", "View", dados["empresa"])
        assert self._tem("representante", "View", dados["solicitacao"])
        assert self._tem("representante", ADD_MARCA, dados["empresa"])
        assert self._tem("representante", ADD_PESSOA, dados["empresa"])
        assert self._tem("representante", ADD_SOLICITACAO, dados["empresa"])
        assert self._tem("representante", SUBMIT, dados["credencial"])
        assert self._tem("representante", REVOKE, dados["credencial"])

        assert not self._tem("representante", REVIEW, dados["credencial"])
        assert not self._tem("representante", "View", dados["credencial"])
        assert not self._tem("representante", ADD_EDICAO, portal["edicoes"])
        assert not self._tem("representante", "View", dados["empresa_2"])
        assert not self._tem("representante", ADD_MARCA, dados["empresa_2"])

    def test_pessoa_ve_apenas_o_proprio_perfil_e_credencial(
        self, portal, fazer_relacao
    ):
        dados = self._montar(portal, fazer_relacao)

        assert self._tem("pessoa", "View", dados["pessoa"])
        assert self._tem("pessoa", "View", dados["credencial"])
        assert not self._tem("pessoa", "View", dados["outra_credencial"])
        assert not self._tem("pessoa", ADD_SOLICITACAO, dados["empresa"])
        assert not self._tem("pessoa", REVIEW, dados["credencial"])
        assert not self._tem("pessoa", "View", dados["solicitacao"])

    def test_anonimo_nao_ve_credencial_nem_espaco_da_empresa(
        self, portal, fazer_relacao
    ):
        dados = self._montar(portal, fazer_relacao)
        anonimo = nobody

        for obj in (
            dados["credencial"],
            dados["empresa"],
            dados["solicitacao"],
            dados["edicao"],
        ):
            assert not api.user.has_permission("View", user=anonimo, obj=obj)
            assert not api.user.has_permission(
                "Access contents information", user=anonimo, obj=obj
            )

    def test_membro_autenticado_so_ve_edicao_aberta(self, portal, fazer_relacao):
        dados = self._montar(portal, fazer_relacao)

        assert self._tem("membro", "View", dados["edicao"])
        assert not self._tem("membro", "View", dados["empresa"])
        assert not self._tem("membro", "View", dados["credencial"])
