"""Atribuição de papéis locais do credenciamento."""

from plone import api


def _adicionar_papel(obj, userid, papel):
    atuais = list(obj.get_local_roles_for_userid(userid))
    if papel in atuais:
        return
    atuais.append(papel)
    obj.manage_setLocalRoles(userid, atuais)
    # Atualiza o índice de segurança para que o novo papel apareça
    # imediatamente nas buscas do catálogo.
    obj.reindexObjectSecurity()


def grant_representante(empresa, userid):
    """Torna o usuário representante da empresa."""
    _adicionar_papel(empresa, userid, "Representante")


def revoke_representante(empresa, userid):
    """Remove somente o papel de representante deste espaço empresarial."""
    papeis = list(empresa.get_local_roles_for_userid(userid))
    if "Representante" not in papeis:
        return False
    papeis.remove("Representante")
    empresa.manage_setLocalRoles(userid, papeis)
    return True


def grant_pessoa(pessoa, credencial, userid):
    """Torna o usuário dono do próprio perfil e da própria credencial."""
    _adicionar_papel(pessoa, userid, "Owner")
    if credencial is not None:
        _adicionar_papel(credencial, userid, "Owner")


def grant_organizador(userid):
    """Concede o papel global de organizador."""
    api.user.grant_roles(username=userid, roles=["Organizador"])
