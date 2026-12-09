from typing import ClassVar


class TestPortalStructure:
    VIEW_ROLES: ClassVar[dict[str, set[str]]] = {
        "edicoes": {"Authenticated", "Organizador", "Manager"},
        "empresas": {"Organizador", "Manager"},
    }

    def test_folders_exist(self, portal):
        assert "edicoes" in portal.objectIds()
        assert "empresas" in portal.objectIds()

    def test_folders_are_not_public(self, portal):
        for folder_id, expected in self.VIEW_ROLES.items():
            folder = portal[folder_id]
            for permission in ("View", "Access contents information"):
                allowed = {
                    role["name"]
                    for role in folder.rolesOfPermission(permission)
                    if role["selected"]
                }
                assert "Anonymous" not in allowed
                assert expected <= allowed
