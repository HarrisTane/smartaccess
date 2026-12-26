#!/usr/bin/env python3

import importlib
import json
from pathlib import Path
from lxml import etree

APP = Path(__file__).resolve().parents[1]

kc = importlib.import_module("init-keycloak")
mp = importlib.import_module("init-midpoint")

warnings = []

def check(condition, message):
    if condition:
        print("PASS:", message)
    else:
        warnings.append(message)
        print("REVIEW:", message)

def field(node, name):
    values = node.xpath(
        "./*[local-name()=$name]/text()",
        name=name
    )
    return values[0] if values else None

print("=== KEYCLOAK REALM ===")

kc.compose(
    "sh", "-ec",
    '''
    /opt/keycloak/bin/kcadm.sh config credentials \
      --server http://localhost:8081 \
      --realm master \
      --user "$KC_BOOTSTRAP_ADMIN_USERNAME" \
      --password "$KC_BOOTSTRAP_ADMIN_PASSWORD"
    '''
)

realm = kc.read("get", "realms/smartaccess")

check(
    realm.get("registrationAllowed") is False,
    "Selbstregistrierung deaktiviert"
)

check(
    realm.get("bruteForceProtected") is True,
    "Brute-Force-Schutz aktiviert"
)

check(
    realm.get("duplicateEmailsAllowed") is False,
    "Doppelte E-Mail-Adressen nicht erlaubt"
)

check(
    realm.get("browserFlow") == "smartaccess-browser-mfa",
    "SmartAccess MFA-Flow aktiv"
)

print("=== CLIENT-SICHERHEIT ===")

clients = kc.read(
    "get", "clients", "-r", "smartaccess"
)

clients = {
    client["clientId"]: client
    for client in clients
}

for name in ("midpoint", "midpoint-provisioning"):
    client = clients[name]

    check(
        client.get("publicClient") is False,
        f"{name}: Vertraulicher Client"
    )

    check(
        client.get("directAccessGrantsEnabled") is False,
        f"{name}: Direct Access Grants deaktiviert"
    )

    check(
        client.get("implicitFlowEnabled") is False,
        f"{name}: Implicit Flow deaktiviert"
    )

    check(
        not any(
            "*" in uri
            for uri in client.get("redirectUris", [])
        ),
        f"{name}: Keine Wildcard-Redirect-URIs"
    )

check(
    clients["midpoint"].get("standardFlowEnabled") is True,
    "OIDC Authorization Code Flow aktiviert"
)

check(
    clients["midpoint"].get("serviceAccountsEnabled") is False,
    "OIDC-Client ohne Service Account"
)

check(
    clients["midpoint-provisioning"]
    .get("standardFlowEnabled") is False,
    "Provisionierungsclient ohne Browser-Login"
)

check(
    clients["midpoint-provisioning"]
    .get("serviceAccountsEnabled") is True,
    "Provisionierungs-Service-Account aktiviert"
)

print("=== WEITERE DIRECT-GRANT-CLIENTS ===")

for name, client in sorted(clients.items()):
    if client.get("enabled") and client.get(
        "directAccessGrantsEnabled"
    ):
        warnings.append(
            f"{name}: Alternativen Anmeldeweg pruefen"
        )
        print("REVIEW:", name, "Direct Access Grants aktiv")

print("=== SERVICE-ACCOUNT-BERECHTIGUNGEN ===")

provisioning = clients["midpoint-provisioning"]

service_user = kc.read(
    "get",
    f"clients/{provisioning['id']}/service-account-user",
    "-r", "smartaccess"
)

management = clients["realm-management"]

roles = kc.read(
    "get",
    f"users/{service_user['id']}/role-mappings/"
    f"clients/{management['id']}",
    "-r", "smartaccess"
)

expected = {
    "manage-users",
    "view-realm",
    "view-clients"
}

actual = {role["name"] for role in roles}

check(
    actual == expected,
    "Direkte Service-Account-Rollen entsprechen Soll"
)

effective = kc.read(
    "get",
    f"users/{service_user['id']}/role-mappings/"
    f"clients/{management['id']}/composite",
    "-r", "smartaccess"
)

effective = {role["name"] for role in effective}

check(
    "realm-admin" not in effective,
    "Kein effektives realm-admin"
)

print("Effektive realm-management-Rollen:")

for name in sorted(effective):
    print(" -", name)

print("=== MIDPOINT AUTORISIERUNGEN ===")

roles = etree.parse(str(
    APP / "midpoint/roles/smartaccess-application-roles.xml"
))

for fixture in mp.objects(roles.getroot(), "role"):
    name = field(fixture, "name")

    actual = mp.xml_request(
        "GET",
        f"/roles/{fixture.get('oid')}"
    )

    check(
        field(actual, "requestable") != "true",
        f"{name}: Nicht selbst bestellbar"
    )

    refs = actual.xpath(
        "./*[local-name()='inducement']"
        "/*[local-name()='targetRef']/@oid"
    )

    check(
        "00000000-0000-0000-0000-000000000004"
        not in refs,
        f"{name}: Keine direkte Superuser-Vererbung"
    )

    if name == "SMARTACCESS_SELF_SERVICE":
        forbidden = {
            "changeCredentials", "selfAll",
            "assign", "modify", "add", "delete"
        }

        actions = actual.xpath(
            "./*[local-name()='authorization']"
            "/*[local-name()='action']/text()"
        )

        check(
            not any(
                action.split("#")[-1] in forbidden
                for action in actions
            ),
            "Basisrolle ohne Passwort- und Zuweisungsrechte"
        )

    else:
        check(
            "60a5ee90-b974-46ab-8c26-d53b774faa18" in refs
            and "00000000-0000-0000-0000-000000000008"
            not in refs,
            f"{name}: Korrekte Self-Service-Vererbung"
        )

    for auth in actual.xpath(
        "./*[local-name()='authorization']"
    ):
        print("Autorisierung:", field(auth, "name"))

        for action in auth.xpath(
            "./*[local-name()='action']/text()"
        ):
            print("  Aktion:", action.split("#")[-1])

        for item in auth.xpath(
            "./*[local-name()='item']/text()"
        ):
            print("  Feld:", item)

print("=== MIDPOINT ANMELDEWEGE ===")

policy = mp.xml_request(
    "GET",
    "/securityPolicies/00000000-0000-0000-0000-000000000120"
)

sequences = policy.xpath(
    "//*[local-name()='authentication']"
    "/*[local-name()='sequence']"
)

for sequence in sequences:
    print("Sequenz:", field(sequence, "name"))

    for node in sequence.xpath(
        ".//*[local-name()='channelId' "
        "or local-name()='urlSuffix' "
        "or local-name()='identifier' "
        "or local-name()='moduleIdentifier' "
        "or local-name()='requireAssignmentTarget']"
    ):
        if node.text and node.text.strip():
            print(
                " ",
                etree.QName(node).localname,
                node.text.strip()
            )
        elif node.get("oid"):
            print(
                " ",
                etree.QName(node).localname,
                node.get("oid")
            )

print("=== AUDIT-ZUSAMMENFASSUNG ===")

print("Pruefhinweise:", len(warnings))

for warning in warnings:
    print("REVIEW:", warning)

print("=== IAM SECURITY AUDIT FINISHED ===")
