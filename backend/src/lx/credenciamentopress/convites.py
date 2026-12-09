"""Convites, ativação de contas e vínculo de profissionais."""

from AccessControl import getSecurityManager
from AccessControl.SecurityManagement import newSecurityManager
from AccessControl.SecurityManagement import setSecurityManager
from AccessControl.users import SpecialUser
from Acquisition import aq_base
from Acquisition import aq_parent
from contextlib import contextmanager
from datetime import datetime
from datetime import timedelta
from datetime import UTC
from hashlib import sha256
from lx.credenciamentopress.rules import validar_convite
from plone import api
from z3c.relationfield import RelationValue
from zope.annotation.interfaces import IAnnotations
from zope.component import getUtility
from zope.intid.interfaces import IIntIds

import hmac
import logging
import secrets


logger = logging.getLogger("lx.credenciamentopress")
TOKEN_KEY = "lx.credenciamentopress.invitation"  # noqa: S105
REPRESENTATIVE_INVITATIONS_KEY = "lx.credenciamentopress.representative-invitations"
TOKEN_TTL = timedelta(days=7)


class ConviteInvalido(ValueError):
    """Convite ausente, expirado ou já utilizado."""


class VinculoAtivo(ValueError):
    """O usuário já está vinculado a outra empresa."""


@contextmanager
def _como_sistema():
    """Executa a alteração de papéis locais com privilégios de servidor."""
    original = getSecurityManager()
    newSecurityManager(None, SpecialUser("credenciamento-system", "", ("Manager",), []))
    try:
        yield
    finally:
        setSecurityManager(original)


def _empresa_da_pessoa(pessoa):
    return aq_parent(pessoa)


def _credenciais_da_pessoa(pessoa):
    catalog = api.portal.get_tool("portal_catalog")
    for brain in catalog(portal_type="Credencial"):
        credencial = brain.getObject()
        relacao = getattr(credencial, "pessoa", None)
        if relacao is not None and aq_base(relacao.to_object) is aq_base(pessoa):
            yield credencial


def _vinculos_ativos(userid, empresa=None):
    catalog = api.portal.get_tool("portal_catalog")
    for brain in catalog(portal_type="Pessoa"):
        pessoa = brain.getObject()
        if (
            pessoa.userid == userid
            and pessoa.convite_estado == "aceito"
            and (
                empresa is None
                or aq_base(_empresa_da_pessoa(pessoa)) is not aq_base(empresa)
            )
        ):
            yield pessoa


def _pessoa_do_convite(token_hash):
    catalog = api.portal.get_tool("portal_catalog")
    for brain in catalog(portal_type="Pessoa"):
        pessoa = brain.getObject()
        if pessoa.convite_estado != "pendente":
            continue
        convite = IAnnotations(pessoa).get(TOKEN_KEY)
        if convite and hmac.compare_digest(convite["hash"], token_hash):
            return pessoa, convite
    raise ConviteInvalido("Convite inválido ou já utilizado.")


def _validar_marca(marca, pessoa):
    if aq_base(aq_parent(marca)) is not aq_base(_empresa_da_pessoa(pessoa)):
        raise ValueError("A marca deve pertencer à empresa do convite.")


def enviar_convite(pessoa, edicao, email=None, base_url=None):
    """Cria conta sem senha conhecida, gera token de uso único e envia e-mail."""
    validar_convite(edicao)
    email = (email or pessoa.email).strip().lower()
    if not email or "@" not in email:
        raise ValueError("Informe um e-mail válido.")
    pessoa.email = email

    usuario = api.user.get(username=email)
    if usuario is None:
        senha_inicial = secrets.token_urlsafe(48)
        usuario = api.user.create(email=email, username=email, password=senha_inicial)
    userid = usuario.getId()
    pessoa.userid = userid
    pessoa.convite_estado = "pendente"

    token = secrets.token_urlsafe(32)
    IAnnotations(pessoa)[TOKEN_KEY] = {
        "hash": sha256(token.encode()).hexdigest(),
        "expires": datetime.now(UTC) + TOKEN_TTL,
    }
    site = api.portal.get()
    url_base = (base_url or site.absolute_url()).rstrip("/")
    url = f"{url_base}/@aceitar-convite?token={token}"
    try:
        from lx.credenciamentopress.notificacoes import enviar_email_convite

        enviar_email_convite(pessoa, url)
    except Exception:
        logger.exception("Falha ao enviar convite para %s", email)
        raise
    return userid


def convidar_representante(empresa, email, base_url=None):
    """Cria convite de representante por e-mail, pendente até o aceite."""
    email = (email or "").strip().lower()
    if not email or "@" not in email:
        raise ValueError("Informe um e-mail válido.")
    convites = IAnnotations(empresa).setdefault(REPRESENTATIVE_INVITATIONS_KEY, {})
    if any(item["email"] == email for item in convites.values()):
        raise ValueError("Já existe um convite pendente para este e-mail.")

    usuario = api.user.get(username=email)
    novo_usuario = usuario is None
    if novo_usuario:
        usuario = api.user.create(
            email=email,
            username=email,
            password=secrets.token_urlsafe(48),
        )
    userid = usuario.getId()
    if "Representante" in empresa.get_local_roles_for_userid(userid):
        raise ValueError("Esta pessoa já é representante da empresa.")

    token = secrets.token_urlsafe(32)
    token_hash = sha256(token.encode()).hexdigest()
    convites[token_hash] = {
        "email": email,
        "userid": userid,
        "novo_usuario": novo_usuario,
        "expires": datetime.now(UTC) + TOKEN_TTL,
    }
    site = api.portal.get()
    url_base = (base_url or site.absolute_url()).rstrip("/")
    url = f"{url_base}/credenciamento?aceitar-representante={token}"
    try:
        from lx.credenciamentopress.notificacoes import (
            enviar_email_convite_representante,
        )

        enviar_email_convite_representante(empresa, email, url)
    except Exception:
        logger.exception("Falha ao enviar convite de representante para %s", email)
        convites.pop(token_hash, None)
        raise
    return email


def aceitar_convite_representante(token, password=None, userid=None):
    """Consome convite de representante; contas existentes autenticam no aceite."""
    if not token:
        raise ValueError("Informe o token do convite.")
    token_hash = sha256(token.encode()).hexdigest()
    catalog = api.portal.get_tool("portal_catalog")
    for brain in catalog(portal_type="Empresa"):
        empresa = brain.getObject()
        convites = IAnnotations(empresa).get(REPRESENTATIVE_INVITATIONS_KEY, {})
        convite = convites.get(token_hash)
        if not convite:
            continue
        if datetime.now(UTC) >= convite["expires"]:
            del convites[token_hash]
            raise ValueError("O convite expirou.")
        if convite["novo_usuario"]:
            if not password or len(password) < 8:
                raise ValueError("Defina uma senha com pelo menos 8 caracteres.")
            api.portal.get_tool("acl_users").userSetPassword(
                convite["userid"],
                password,
            )
        elif userid != convite["userid"]:
            raise PermissionError(
                "Entre na conta convidada antes de aceitar o convite."
            )
        with _como_sistema():
            from lx.credenciamentopress.security import grant_representante

            grant_representante(empresa, convite["userid"])
        del convites[token_hash]
        empresa.reindexObjectSecurity()
        return empresa
    raise ValueError("Convite inválido ou já utilizado.")


def remover_representante(empresa, userid):
    """Revoga representante sem permitir deixar a empresa sem gestores."""
    papeis = [
        user_id
        for user_id, roles in empresa.get_local_roles()
        if "Representante" in roles
    ]
    if userid not in papeis:
        raise ValueError("A conta informada não é representante desta empresa.")
    if len(papeis) <= 1:
        raise ValueError("A empresa precisa manter ao menos um representante.")
    with _como_sistema():
        from lx.credenciamentopress.security import revoke_representante

        revoke_representante(empresa, userid)
    empresa.reindexObjectSecurity()
    return empresa


def aceitar_convite(token, senha, nome, funcao, marca):
    """Consome o convite, define senha e ativa o vínculo exclusivo da pessoa."""
    if not token or not senha or len(senha) < 8:
        raise ValueError("Token e senha de pelo menos 8 caracteres são obrigatórios.")
    token_hash = sha256(token.encode()).hexdigest()
    pessoa, convite = _pessoa_do_convite(token_hash)
    if datetime.now(UTC) >= convite["expires"]:
        raise ConviteInvalido("O convite expirou.")

    userid = pessoa.userid
    if list(_vinculos_ativos(userid, empresa=_empresa_da_pessoa(pessoa))):
        raise VinculoAtivo("Saia da empresa atual antes de aceitar outro convite.")
    _validar_marca(marca, pessoa)
    if not nome.strip() or not funcao.strip():
        raise ValueError("Nome e função são obrigatórios.")

    api.portal.get_tool("acl_users").userSetPassword(userid, senha)
    pessoa.title = nome.strip()
    pessoa.funcao = funcao.strip()
    intids = getUtility(IIntIds)
    try:
        int_id = intids.getId(marca)
    except KeyError:
        int_id = intids.register(marca)
    pessoa.marca = RelationValue(int_id)
    pessoa.convite_estado = "aceito"
    del IAnnotations(pessoa)[TOKEN_KEY]
    with _como_sistema():
        from lx.credenciamentopress.security import grant_pessoa

        grant_pessoa(pessoa, None, userid)
    pessoa.reindexObject(idxs=["userid", "SearchableText"])
    return pessoa


def recusar_convite(token):
    """Marca convite pendente como recusado e invalida o token."""
    token_hash = sha256((token or "").encode()).hexdigest()
    catalog = api.portal.get_tool("portal_catalog")
    for brain in catalog(portal_type="Pessoa"):
        pessoa = brain.getObject()
        if pessoa.convite_estado != "pendente":
            continue
        convite = IAnnotations(pessoa).get(TOKEN_KEY)
        if convite and hmac.compare_digest(convite["hash"], token_hash):
            if datetime.now(UTC) >= convite["expires"]:
                raise ConviteInvalido("O convite expirou.")
            pessoa.convite_estado = "recusado"
            del IAnnotations(pessoa)[TOKEN_KEY]
            pessoa.reindexObject()
            return pessoa
    raise ConviteInvalido("Convite inválido ou já utilizado.")


def sair_da_empresa(pessoa, userid=None):
    """Encerra o vínculo sem apagar o perfil ou as credenciais históricas."""
    userid = userid or pessoa.userid
    if not userid or pessoa.userid != userid:
        raise PermissionError("Somente a pessoa vinculada pode encerrar o vínculo.")
    if pessoa.convite_estado != "aceito":
        raise ValueError("A pessoa não possui vínculo ativo.")
    with _como_sistema():
        for credencial in _credenciais_da_pessoa(pessoa):
            if api.content.get_state(credencial) == "aprovada":
                api.content.transition(credencial, "revogar")
    pessoa.convite_estado = "saiu"
    papeis = list(pessoa.get_local_roles_for_userid(userid))
    if "Owner" in papeis:
        papeis.remove("Owner")
        with _como_sistema():
            pessoa.manage_setLocalRoles(userid, papeis)
    pessoa.reindexObject(idxs=["userid", "SearchableText"])
    return pessoa


def remover_pessoa(pessoa, empresa):
    """Ação do representante para encerrar um vínculo, preservando histórico."""
    if aq_base(_empresa_da_pessoa(pessoa)) is not aq_base(empresa):
        raise ValueError("A pessoa não pertence a esta empresa.")
    return sair_da_empresa(pessoa, userid=pessoa.userid)
