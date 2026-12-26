#!/usr/bin/env python3

import base64
import json
import subprocess
import time
import urllib.request
import urllib.error
import sys

from pathlib import Path
from lxml import etree

from importlib import import_module

APP = Path(__file__).resolve().parents[1]

C = "http://midpoint.evolveum.com/xml/ns/public/common/common-3"
T = "http://prism.evolveum.com/xml/ns/public/types-3"

BASE = "http://localhost:8080/midpoint/ws/rest"
KC = import_module("init-keycloak")

NS = {"c": C}

def container_env(service, variable):
    result = subprocess.run(
        [
            "docker", "compose", "exec", "-T",
            service, "printenv", variable
        ],
        cwd=APP,
        capture_output=True,
        text=True,
        check=True
    )

    value = result.stdout.strip()

    if not value:
        raise RuntimeError(f"Variable fehlt: {variable}")

    return value


def request(method, endpoint, payload=None):
    password = container_env(
        "midpoint",
        "MP_SET_midpoint_administrator_initialPassword"
    )

    auth = base64.b64encode(
        f"administrator:{password}".encode()
    ).decode()

    headers = {
        "Authorization": f"Basic {auth}",
        "Accept": "application/xml"
    }

    if payload is not None:
        headers["Content-Type"] = "application/xml"

    req = urllib.request.Request(
        BASE + endpoint,
        data=payload,
        headers=headers,
        method=method
    )

    try:
        with urllib.request.urlopen(req, timeout=120) as response:
            return response.read()

    except urllib.error.HTTPError as error:
        raise RuntimeError(
            f"{method} {endpoint}: HTTP {error.code}"
        ) from None


def xml_request(method, endpoint, payload=None):
    result = request(method, endpoint, payload)

    if not result:
        return None

    return etree.fromstring(result)


def exactly_one(items, description):
    if len(items) != 1:
        raise RuntimeError(
            f"{description}: erwartet 1, gefunden {len(items)}"
        )

    return items[0]


def xml_bytes(element):
    return etree.tostring(
        element,
        encoding="UTF-8",
        xml_declaration=True
    )


def objects(root, name):
    return root.xpath(
        "descendant-or-self::*"
        "[local-name()=$name and namespace-uri()=$namespace]",
        name=name,
        namespace=C
    )


def put_object(endpoint, element):
    oid = element.get("oid")

    if not oid:
        raise RuntimeError(f"OID fehlt: {endpoint}")

    request(
        "PUT",
        f"/{endpoint}/{oid}",
        xml_bytes(element)
    )

    print("OK: Import:", element.findtext(f"{{{C}}}name"))


def import_file(relative, endpoint, object_type):
    root = etree.parse(str(APP / relative)).getroot()

    for obj in objects(root, object_type):
        put_object(endpoint, obj)


def get_client_secret(client_id):
    clients = KC.read(
        "get", "clients",
        "-r", "smartaccess",
        "-q", f"clientId={client_id}"
    )

    client = exactly_one(clients, client_id)

    secret = KC.read(
        "get",
        f"clients/{client['id']}/client-secret",
        "-r", "smartaccess"
    ).get("value")

    if not secret:
        KC.kc(
            "create",
            f"clients/{client['id']}/client-secret",
            "-r", "smartaccess"
        )

        secret = KC.read(
            "get",
            f"clients/{client['id']}/client-secret",
            "-r", "smartaccess"
        )["value"]

    if not secret:
        raise RuntimeError("Client Secret fehlt")

    return secret


def protected_string(parent, namespace, secret, after):
    element = etree.Element(
        f"{{{namespace}}}clientSecret"
    )

    etree.SubElement(
        element,
        f"{{{T}}}clearValue"
    ).text = secret

    anchor = exactly_one(
        parent.xpath(
            "./*[local-name()=$name]",
            name=after
        ),
        after
    )

    anchor.addnext(element)


def main():
    print("=== midPoint REST-Verbindung ===")

    request("GET", "/users")

    # Schutz vor versehentlicher erneuter Initialisierung.
    existing = xml_request("GET", "/roles")

    names = {
        node.text for node in existing.xpath(
            "//*[local-name()='name']"
        )
    }

    if "SMARTACCESS_ADMIN" in names:
        raise RuntimeError(
            "SmartAccess ist bereits initialisiert."
        )

    print("OK: Neue IAM-Installation erkannt")

    print("=== Erweiterungsschema ===")

    import_file(
        "midpoint/schema/smartaccess-schema.xml",
        "schemas",
        "schema"
    )

    print("=== Anwendungs- und Fachrollen ===")

    import_file(
        "midpoint/roles/smartaccess-application-roles.xml",
        "roles",
        "role"
    )

    import_file(
        "midpoint/roles/smartaccess-business-roles.xml",
        "roles",
        "role"
    )

    print("=== Organisationsstruktur ===")

    import_file(
        "midpoint/organization/smartaccess-orgs.xml",
        "orgs",
        "org"
    )

    print("=== Testidentitaeten ===")

    import_file(
        "midpoint/test-data/smartaccess-test-users.xml",
        "users",
        "user"
    )

    print("=== Connector ermitteln ===")

    root = xml_request("GET", "/connectors")

    candidates = [
        connector
        for connector in objects(root, "connector")
        + root.xpath("//*[local-name()='object']")
        if connector.xpath(
            "./*[local-name()='connectorType' "
            "and text()='jp.openstandia.connector.keycloak.KeycloakConnector']"
        )
        and connector.xpath(
            "./*[local-name()='connectorVersion' "
            "and text()='2.0.0']"
        )
    ]

    connector = exactly_one(
        candidates,
        "SmartAccess Keycloak Connector 2.0.0"
    )

    connector_oid = connector.get("oid")

    assert connector_oid

    print("OK: Connector dynamisch ermittelt")

    print("=== Keycloak-Ressource konfigurieren ===")

    resource = etree.parse(str(
        APP / "midpoint/resources/"
        "smartaccess-keycloak-resource.xml.template"
    )).getroot()

    connector_ref = exactly_one(
        resource.xpath(
            "./*[local-name()='connectorRef']"
        ),
        "connectorRef"
    )

    connector_ref.set("oid", connector_oid)

    properties = exactly_one(
        resource.xpath(
            "//*[local-name()='configurationProperties']"
        ),
        "configurationProperties"
    )

    client_id = exactly_one(
        properties.xpath(
            "./*[local-name()='clientId']"
        ),
        "Provisionierungsclient"
    )

    protected_string(
        properties,
        etree.QName(client_id).namespace,
        get_client_secret("midpoint-provisioning"),
        "clientId"
    )

    put_object("resources", resource)

    resource_oid = resource.get("oid")

    print("=== Kontenimport starten ===")

    request(
        "POST",
        f"/resources/{resource_oid}/import/user"
    )

    print("OK: Resource-Import angefordert")

    print("=== Kontenverknuepfung pruefen ===")

    fixtures = etree.parse(str(
        APP / "midpoint/test-data/"
        "smartaccess-test-users.xml"
    )).getroot()

    expected = objects(fixtures, "user")

    assert len(expected) == 16

    for attempt in range(60):
        links = []

        for fixture in expected:
            user = xml_request(
                "GET",
                f"/users/{fixture.get('oid')}"
            )

            refs = user.xpath(
                "./*[local-name()='linkRef']/@oid"
            )

            if len(refs) == 1:
                links.append(refs[0])

        print(f"Kontenverknuepfung: {len(links)}/16")

        if len(links) == 16:
            assert len(set(links)) == 16
            break

        time.sleep(5)

    else:
        raise RuntimeError(
            "Kontenverknuepfung nicht vollstaendig"
        )

    print("OK: 16 eindeutige Kontenverknuepfungen")

    print("=== OIDC-Sicherheitsrichtlinie ===")

    policy = etree.parse(str(
        APP / "midpoint/security/"
        "default-security-policy.xml.template"
    )).getroot()

    client = exactly_one(
        policy.xpath(
            "//*[local-name()='oidc']"
            "/*[local-name()='client']"
        ),
        "OIDC-Client"
    )

    protected_string(
        client,
        C,
        get_client_secret("midpoint"),
        "clientId"
    )

    put_object("securityPolicies", policy)

    # Technischen Wiederherstellungszugang kontrollieren.
    request("GET", "/users")

    print("OK: Technischer REST-Zugang weiterhin erreichbar")

    print("=== MIDPOINT INIT SUCCESS ===")


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as error:
        sys.exit(str(error))
    except Exception as error:
        sys.exit(
            f"midPoint-Initialisierung fehlgeschlagen: "
            f"{type(error).__name__}"
        )
