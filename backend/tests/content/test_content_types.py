from datetime import date
from datetime import timedelta

from lx.credenciamentopress.content.credencial import ICredencial
from lx.credenciamentopress.content.edicao import IEdicao
from lx.credenciamentopress.content.empresa import IEmpresa
from lx.credenciamentopress.content.marca import IMarca
from lx.credenciamentopress.content.pessoa import IPessoa
from lx.credenciamentopress.content.solicitacao import ISolicitacao
from plone import api
from z3c.relationfield import RelationValue
from zope.component import getUtility
from zope.intid.interfaces import IIntIds

import pytest


CONTENT_TYPES = [
    "Edicao",
    "Empresa",
    "Marca",
    "Pessoa",
    "Solicitacao",
    "Credencial",
]


def relation_for(obj):
    intids = getUtility(IIntIds)
    try:
        int_id = intids.getId(obj)
    except KeyError:
        int_id = intids.register(obj)
    return RelationValue(int_id)


@pytest.mark.portal(roles=["Manager"])
class TestContentTypes:
    def test_types_registered(self, portal):
        portal_types = portal.portal_types
        for type_name in CONTENT_TYPES:
            assert type_name in portal_types.objectIds()

    def test_types_creatable(self, portal):
        hoje = date.today()
        edicao = api.content.create(
            container=portal["edicoes"],
            type="Edicao",
            id="edicao-teste",
            title="Edição teste",
            data_abertura=hoje - timedelta(days=1),
            data_fechamento=hoje + timedelta(days=1),
        )
        api.content.transition(edicao, "abrir")
        assert IEdicao.providedBy(edicao)

        empresa = api.content.create(
            container=portal["empresas"],
            type="Empresa",
            id="empresa-teste",
            title="Empresa teste",
            cnpj="00.000.000/0001-00",
            contato_nome="Contato",
            contato_email="contato@example.com",
        )
        assert IEmpresa.providedBy(empresa)

        marca = api.content.create(
            container=empresa,
            type="Marca",
            id="g1",
            title="G1",
            tipo="site",
        )
        assert IMarca.providedBy(marca)

        pessoa = api.content.create(
            container=empresa,
            type="Pessoa",
            id="ana",
            title="Ana",
            email="ana@example.com",
            funcao="Repórter",
            marca=relation_for(marca),
        )
        assert IPessoa.providedBy(pessoa)

        solicitacao = api.content.create(
            container=empresa,
            type="Solicitacao",
            id="solicitacao-teste",
            title="Solicitação teste",
            edicao=relation_for(edicao),
        )
        assert ISolicitacao.providedBy(solicitacao)

        credencial = api.content.create(
            container=solicitacao,
            type="Credencial",
            id="credencial-teste",
            title="Credencial teste",
            pessoa=relation_for(pessoa),
            codigo="2026-0001",
            nome_snapshot="Ana",
            funcao_snapshot="Repórter",
            marca_snapshot="G1",
        )
        assert ICredencial.providedBy(credencial)
        assert solicitacao.estado_agregado() == "em_analise"
