class TestPortalStructure:
    def test_folders_exist(self, portal):
        assert "edicoes" in portal.objectIds()
        assert "empresas" in portal.objectIds()

    def test_folders_are_not_public(self, portal):
        for folder_id in ("edicoes", "empresas"):
            folder = portal[folder_id]
            allowed = [
                role["name"]
                for role in folder.rolesOfPermission("View")
                if role["selected"]
            ]
            assert "Anonymous" not in allowed
            assert "Authenticated" in allowed
