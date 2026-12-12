"""Serviços REST do credenciamento."""

from plone.restapi.services import Service
from zope.interface import alsoProvides


try:
    from plone.protect.interfaces import IDisableCSRFProtection
except ImportError:  # pragma: no cover - compatibilidade com versões antigas
    IDisableCSRFProtection = None


class CredenciamentoService(Service):
    """Base dos serviços JSON do credenciamento.

    As chamadas da interface são feitas via ``fetch`` autenticado e não
    carregam o autenticador de formulário do Plone. Sem esta marcação o
    ``plone.protect`` aborta a transação depois que o serviço responde, o que
    faz a operação parecer bem-sucedida mas não persistir.
    """

    def render(self):
        if IDisableCSRFProtection is not None:
            alsoProvides(self.request, IDisableCSRFProtection)
        return super().render()
