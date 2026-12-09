from lx.credenciamentopress import logger
from plone import api
from Products.GenericSetup.tool import SetupTool


STRUCTURE = (
    ("edicoes", "Edições", ["Authenticated", "Organizador", "Manager"]),
    ("empresas", "Empresas", ["Organizador", "Manager"]),
)


def setup_portal(portal_setup: SetupTool):
    """Create the initial content structure for the credentialing site."""
    portal = api.portal.get()
    for folder_id, title, view_roles in STRUCTURE:
        if folder_id in portal.objectIds():
            folder = portal[folder_id]
        else:
            folder = api.content.create(
                container=portal,
                type="Folder",
                id=folder_id,
                title=title,
            )
            logger.info(f"Created folder {folder_id}")
        folder.manage_permission("View", view_roles, acquire=False)
        folder.manage_permission(
            "Access contents information", view_roles, acquire=False
        )
