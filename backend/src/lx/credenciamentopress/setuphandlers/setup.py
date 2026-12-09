from lx.credenciamentopress import logger
from plone import api
from Products.GenericSetup.tool import SetupTool


STRUCTURE = (
    ("edicoes", "Edições"),
    ("empresas", "Empresas"),
)

VIEW_ROLES = ["Authenticated", "Manager"]


def setup_portal(portal_setup: SetupTool):
    """Create the initial content structure for the credentialing site."""
    portal = api.portal.get()
    for folder_id, title in STRUCTURE:
        if folder_id in portal.objectIds():
            continue
        folder = api.content.create(
            container=portal,
            type="Folder",
            id=folder_id,
            title=title,
        )
        folder.manage_permission("View", VIEW_ROLES, acquire=False)
        logger.info(f"Created folder {folder_id}")
