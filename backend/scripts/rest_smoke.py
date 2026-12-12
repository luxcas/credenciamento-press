#!/usr/bin/env python3
"""Smoke test REST do fluxo básico de credenciamento no Plone."""

from __future__ import annotations

from datetime import date
from datetime import timedelta
from urllib.error import HTTPError
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import Request
from urllib.request import urlopen

import base64
import json
import os
import sys
import uuid


API_URL = os.environ.get("SMOKE_API_URL", "http://localhost:8080/Plone").rstrip("/")
USERNAME = os.environ.get("SMOKE_USER", "admin")
PASSWORD = os.environ.get("SMOKE_PASSWORD", "admin")


class RestClient:
    """Cliente HTTP mínimo para executar o smoke sem dependências externas."""

    def __init__(self, base_url: str, username: str, password: str):
        if urlsplit(base_url).scheme not in {"http", "https"}:
            raise RuntimeError("SMOKE_API_URL deve usar HTTP ou HTTPS.")
        self.base_url = base_url
        credentials = base64.b64encode(f"{username}:{password}".encode()).decode()
        self.headers = {
            "Accept": "application/json",
            "Authorization": f"Basic {credentials}",
        }

    def request(
        self,
        method: str,
        path: str,
        body: dict | None = None,
        *,
        expected: tuple[int, ...] = (200, 201),
    ) -> dict:
        headers = self.headers.copy()
        data = json.dumps(body).encode() if body is not None else None
        if data is not None:
            headers["Content-Type"] = "application/json"
        request = Request(  # noqa: S310
            f"{self.base_url}{path}",
            data=data,
            headers=headers,
            method=method,
        )
        try:
            with urlopen(request, timeout=20) as response:  # noqa: S310
                status = response.status
                raw_body = response.read()
        except HTTPError as error:
            status = error.code
            raw_body = error.read()
        except URLError as error:
            raise RuntimeError(
                f"Não foi possível acessar {self.base_url}: {error}"
            ) from error

        if status not in expected:
            detail = raw_body.decode(errors="replace")[:1000]
            raise RuntimeError(f"{method} {path}: HTTP {status}: {detail}")
        if not raw_body:
            return {}
        return json.loads(raw_body)


def path_from_url(url: str, base_url: str) -> str:
    if not url.startswith(base_url):
        raise RuntimeError(f"URL inesperada retornada pela API: {url}")
    return url[len(base_url) :]


def run_smoke(client: RestClient, base_url: str) -> None:
    suffix = uuid.uuid4().hex[:10]
    edition_id = f"smoke-edicao-{suffix}"
    company_id = f"smoke-empresa-{suffix}"
    created_company_path: str | None = None
    created_edition_path: str | None = None
    checks = 0

    def check(condition: bool, message: str) -> None:
        nonlocal checks
        if not condition:
            raise RuntimeError(f"Falha na verificação: {message}")
        checks += 1
        print(f"  OK {message}")

    try:
        edition = client.request(
            "POST",
            "/edicoes",
            {
                "@type": "Edicao",
                "id": edition_id,
                "title": f"Smoke {suffix}",
                "data_abertura": (date.today() - timedelta(days=1)).isoformat(),
                "data_fechamento": (date.today() + timedelta(days=30)).isoformat(),
            },
        )
        created_edition_path = path_from_url(edition["@id"], base_url)
        check(bool(edition.get("UID")), "edição criada")

        client.request("POST", f"{created_edition_path}/@workflow/abrir", {})
        edition_data = client.request("GET", created_edition_path)
        check(edition_data.get("review_state") == "aberta", "edição aberta")

        company = client.request(
            "POST",
            "/empresas",
            {
                "@type": "Empresa",
                "id": company_id,
                "title": f"Empresa Smoke {suffix}",
                "cnpj": f"00.000.{int(suffix[:3], 16):03d}/0001-00",
                "contato_nome": "Contato Smoke",
                "contato_email": f"smoke-{suffix}@example.com",
            },
        )
        created_company_path = path_from_url(company["@id"], base_url)
        check(bool(company.get("UID")), "empresa criada")

        brand = client.request(
            "POST",
            created_company_path,
            {
                "@type": "Marca",
                "id": f"marca-{suffix}",
                "title": f"Marca Smoke {suffix}",
                "tipo": "site",
            },
        )
        check(bool(brand.get("UID")), "marca criada")

        person = client.request(
            "POST",
            created_company_path,
            {
                "@type": "Pessoa",
                "id": f"pessoa-{suffix}",
                "title": f"Pessoa Smoke {suffix}",
                "email": f"pessoa-{suffix}@example.com",
                "funcao": "Jornalista",
                "marca": {"@id": brand["@id"]},
                "convite_estado": "aceito",
            },
        )
        check(bool(person.get("UID")), "pessoa aceita criada")

        solicitation = client.request(
            "POST",
            f"{created_company_path}/@solicitacoes",
            {"edicao": edition["UID"]},
        )
        check(bool(solicitation.get("UID")), "solicitação criada")

        credential = client.request(
            "POST",
            f"{path_from_url(solicitation['@id'], base_url)}/@adicionar-pessoa",
            {"pessoa": person["UID"]},
        )
        credential_path = path_from_url(credential["@id"], base_url)
        pending = client.request("GET", credential_path)
        check(pending.get("review_state") == "pendente", "credencial pendente")

        client.request("POST", f"{credential_path}/@workflow/aprovar", {})
        approved = client.request("GET", credential_path)
        check(approved.get("review_state") == "aprovada", "credencial aprovada")
        code = approved.get("codigo", "")
        check(
            len(code) == 9
            and code[4] == "-"
            and code[:4].isdigit()
            and code[5:].isdigit(),
            "código de credencial emitido",
        )
        print(f"Smoke test concluído: {checks} verificações passaram.")
    finally:
        # A exclusão é best-effort: algumas instalações bloqueiam DELETE.
        for path in (created_company_path, created_edition_path):
            if path:
                try:
                    client.request("DELETE", path, expected=(200, 202, 204))
                except RuntimeError as error:
                    print(f"Aviso: limpeza de {path} não concluída: {error}")


def main() -> int:
    base_url = os.environ.get("SMOKE_API_URL", "http://localhost:8080/Plone").rstrip(
        "/"
    )
    username = os.environ.get("SMOKE_USER", "admin")
    password = os.environ.get("SMOKE_PASSWORD", "admin")
    print(f"Smoke REST em {base_url}")
    try:
        run_smoke(RestClient(base_url, username, password), base_url)
    except (RuntimeError, KeyError, ValueError, json.JSONDecodeError) as error:
        print(f"Smoke test falhou: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
