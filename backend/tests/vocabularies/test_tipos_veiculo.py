from lx.credenciamentopress.vocabularies.tipos_veiculo import DEFAULT_TIPOS
from lx.credenciamentopress.vocabularies.tipos_veiculo import ITiposVeiculoSettings
from lx.credenciamentopress.vocabularies.tipos_veiculo import REGISTRY_PREFIX
from plone.registry.interfaces import IRegistry
from zope.component import getUtility
from zope.schema.interfaces import IVocabularyFactory

import pytest


VOCABULARY_NAME = "lx.credenciamentopress.tipos_veiculo"


@pytest.mark.portal(roles=["Manager"])
class TestTiposVeiculoVocabulary:
    def test_default_terms(self, portal):
        factory = getUtility(IVocabularyFactory, name=VOCABULARY_NAME)
        vocabulary = factory(portal)
        assert [term.value for term in vocabulary] == DEFAULT_TIPOS

    def test_new_term_persists(self, portal):
        registry = getUtility(IRegistry)
        settings = registry.forInterface(
            ITiposVeiculoSettings, prefix=REGISTRY_PREFIX
        )
        settings.tipos_veiculo = [*DEFAULT_TIPOS, "podcast"]

        factory = getUtility(IVocabularyFactory, name=VOCABULARY_NAME)
        vocabulary = factory(portal)
        assert "podcast" in [term.value for term in vocabulary]

    def test_control_panel_registered(self, portal):
        view = portal.restrictedTraverse("@@tipos-veiculo")
        assert view is not None
