from lx.credenciamentopress.testing import ACCEPTANCE_TESTING
from lx.credenciamentopress.testing import FUNCTIONAL_TESTING
from lx.credenciamentopress.testing import INTEGRATION_TESTING
from pytest_plone import fixtures_factory

import pytest


pytest_plugins = ["pytest_plone"]


globals().update(
    fixtures_factory((
        (ACCEPTANCE_TESTING, "acceptance"),
        (FUNCTIONAL_TESTING, "functional"),
        (INTEGRATION_TESTING, "integration"),
    ))
)


@pytest.fixture
def fazer_relacao():
    """Cria um RelationValue para um objeto, registrando o intid se preciso."""
    from z3c.relationfield import RelationValue
    from zope.component import getUtility
    from zope.intid.interfaces import IIntIds

    def _fazer(obj):
        intids = getUtility(IIntIds)
        try:
            int_id = intids.getId(obj)
        except KeyError:
            int_id = intids.register(obj)
        return RelationValue(int_id)

    return _fazer
