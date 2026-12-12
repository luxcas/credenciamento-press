from lx.credenciamentopress import _
from plone.registry.interfaces import IRegistry
from zope import schema
from zope.component import getUtility
from zope.interface import Interface
from zope.schema.vocabulary import SimpleTerm
from zope.schema.vocabulary import SimpleVocabulary


DEFAULT_TIPOS = [
    "Agência",
    "Site",
    "TV",
    "Rádio",
    "Jornal",
    "Revista",
    "Outro",
]

REGISTRY_PREFIX = "lx.credenciamentopress"
REGISTRY_KEY = f"{REGISTRY_PREFIX}.tipos_veiculo"


class ITiposVeiculoSettings(Interface):
    """Configurações dos tipos de veículo."""

    tipos_veiculo = schema.List(
        title=_("Tipos de veículo"),
        description=_("Tipos disponíveis para as marcas das empresas."),
        value_type=schema.TextLine(title=_("Tipo")),
        default=DEFAULT_TIPOS,
        required=False,
    )


class TiposVeiculoVocabulary:
    """Vocabulário dos tipos de veículo lidos do registry."""

    def __call__(self, context):
        registry = getUtility(IRegistry)
        try:
            values = registry[REGISTRY_KEY]
        except KeyError:
            values = DEFAULT_TIPOS
        terms = [SimpleTerm(value=value, token=value, title=value) for value in values]
        return SimpleVocabulary(terms)


tipos_veiculo_vocabulary = TiposVeiculoVocabulary()
