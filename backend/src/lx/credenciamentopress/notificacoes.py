"""Templates e envio resiliente das notificações do credenciamento."""

from Acquisition import aq_parent
from lx.credenciamentopress.content.credencial import ICredencial
from plone import api

import logging


logger = logging.getLogger("lx.credenciamentopress.notificacoes")

MENSAGENS = {
    "aprovada": (
        "Credencial aprovada",
        "A credencial de {nome} foi aprovada. Código: {codigo}.",
    ),
    "rejeitada": (
        "Credenciamento não aprovado",
        "O credenciamento de {nome} foi rejeitado. A empresa pode corrigir "
        "os dados e reenviar a solicitação.",
    ),
    "revogada": (
        "Credencial revogada",
        "A credencial de {nome} foi revogada.",
    ),
}


def _emails_destinatarios(credencial):
    pessoa = credencial.pessoa.to_object
    empresa = aq_parent(aq_parent(credencial))
    destinatarios = set()
    if pessoa.email:
        destinatarios.add(pessoa.email)

    membership = api.portal.get_tool("portal_membership")
    for userid, roles in empresa.get_local_roles():
        if "Representante" not in roles:
            continue
        member = membership.getMemberById(userid)
        email = member.getProperty("email") if member else None
        if email:
            destinatarios.add(email)
    return sorted(destinatarios)


def _enviar(destinatario, assunto, corpo):
    site = api.portal.get()
    mailhost = api.portal.get_tool("MailHost")
    mailhost.send(
        corpo,
        mto=destinatario,
        mfrom=site.getProperty("email_from_address", "noreply@example.com"),
        subject=assunto,
        charset="utf-8",
    )


def notificar_decisao(credencial, estado):
    """Envia e-mails individuais; falhas são registradas e não propagadas."""
    if not ICredencial.providedBy(credencial) or estado not in MENSAGENS:
        return 0
    assunto, template = MENSAGENS[estado]
    valores = {
        "nome": credencial.nome_snapshot or credencial.pessoa.to_object.title,
        "codigo": credencial.codigo or "ainda não emitido",
    }
    corpo = template.format(**valores)
    enviados = 0
    for destinatario in _emails_destinatarios(credencial):
        try:
            _enviar(destinatario, assunto, corpo)
            enviados += 1
        except Exception:
            logger.exception(
                "Falha ao enviar notificação %s para %s (credencial %s)",
                estado,
                destinatario,
                credencial.absolute_url(),
            )
    return enviados


def notificar_transicao(credencial, event):
    """Assinante de workflow para aprovação, rejeição e revogação."""
    estado = getattr(event.new_state, "id", None)
    if estado in MENSAGENS:
        notificar_decisao(credencial, estado)


def reenviar_notificacao(credencial):
    """Reenvia a notificação correspondente ao estado atual da credencial."""
    estado = api.content.get_state(credencial)
    if estado not in MENSAGENS:
        raise ValueError("Não há notificação de decisão para este estado.")
    return notificar_decisao(credencial, estado)


def enviar_email_convite(pessoa, url):
    """Envia o template do convite pelo MailHost do portal."""
    empresa = aq_parent(pessoa)
    corpo = (
        f"Você foi convidado para se vincular à empresa {empresa.title}.\n\n"
        "Confirme seus dados e defina sua senha pelo link abaixo:\n"
        f"{url}\n"
    )
    _enviar(pessoa.email, "Convite para credenciamento de imprensa", corpo)


def enviar_email_convite_representante(empresa, email, url):
    """Envia link de aceite para convite de representante da empresa."""
    corpo = (
        f"Você foi convidado para representar a empresa {empresa.title}.\n\n"
        "Acesse o link para aceitar o convite e obter acesso ao espaço da empresa:\n"
        f"{url}\n"
    )
    _enviar(email, "Convite de representante — credenciamento de imprensa", corpo)
