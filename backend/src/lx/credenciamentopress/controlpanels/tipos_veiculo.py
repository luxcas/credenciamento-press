from lx.credenciamentopress import _
from lx.credenciamentopress.vocabularies.tipos_veiculo import ITiposVeiculoSettings
from lx.credenciamentopress.vocabularies.tipos_veiculo import REGISTRY_PREFIX
from plone.app.registry.browser.controlpanel import ControlPanelFormWrapper
from plone.app.registry.browser.controlpanel import RegistryEditForm
from plone.z3cform import layout


class TiposVeiculoControlPanel(RegistryEditForm):
    """Painel para editar os tipos de veículo."""

    schema = ITiposVeiculoSettings
    schema_prefix = REGISTRY_PREFIX
    label = _("Tipos de veículo")
    description = _("Lista de tipos de veículo disponíveis para as marcas.")


TiposVeiculoControlPanelView = layout.wrap_form(
    TiposVeiculoControlPanel, ControlPanelFormWrapper
)
