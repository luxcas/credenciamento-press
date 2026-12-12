"""Fontes REST para campos relacionados em formulários de conteúdo."""

from plone.restapi.services.sources.get import SourcesGet


class CompanySourcesGet(SourcesGet):
    """Expõe a fonte de marcas no contexto da empresa que contém a pessoa."""

    def reply(self):
        if self.params != ["marca"]:
            return super().reply()

        company_path = "/".join(self.context.getPhysicalPath())
        brains = self.context.portal_catalog(
            portal_type="Marca",
            path={"query": company_path, "depth": 1},
        )
        items = [{"title": brain.Title, "token": brain.UID} for brain in brains]
        return {
            "@id": f"{self.context.absolute_url()}/@sources/marca",
            "items": items,
            "items_total": len(items),
        }
