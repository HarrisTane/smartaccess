#!/usr/bin/env python3

import json
import importlib
from pathlib import Path
from collections import Counter
from lxml import etree

APP = Path(__file__).resolve().parents[1]

mp = importlib.import_module("init-midpoint")
kc = importlib.import_module("init-keycloak")

C = "http://midpoint.evolveum.com/xml/ns/public/common/common-3"

def require(condition, message):
    if not condition:
        raise RuntimeError(message)

def local(node, name):
    return node.xpath(
        "./*[local-name()=$name]",
        name=name
    )

def field(node, name):
    entries = local(node, name)
    return entries[0].text if entries else None

print("=== Keycloak-Verbindung ===")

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

require(
    realm["browserFlow"] == "smartaccess-browser-mfa",
    "Falscher Browser-Flow"
)

require(
    realm["otpPolicyType"] == "totp",
    "Falscher OTP-Typ"
)

print("PASS: Aktive MFA-Konfiguration")

fixtures = json.loads(
    (APP / "keycloak/test-data/smartaccess-test-users.json")
    .read_text()
)

accounts = kc.read(
    "get", "users", "-r", "smartaccess",
    "-q", "max=100",
    "-q", "briefRepresentation=false"
)

accounts = {
    account["username"]: account
    for account in accounts
    if account.get("attributes", {}).get("identityId")
}

require(
    len(accounts) == 16,
    "Keycloak-Testidentitaeten unvollstaendig"
)

roles_xml = etree.parse(str(
    APP / "midpoint/roles/smartaccess-application-roles.xml"
))

role_oids = {
    field(role, "name"): role.get("oid")
    for role in mp.objects(roles_xml.getroot(), "role")
}

users_xml = etree.parse(str(
    APP / "midpoint/test-data/smartaccess-test-users.xml"
))

mp_fixtures = {
    field(user, "name"): user
    for user in mp.objects(users_xml.getroot(), "user")
}

counts = Counter()
links = set()
identity_ids = set()

for fixture in fixtures:
    name = fixture["username"]

    expected_id = fixture["attributes"]["identityId"][0]

    account = accounts[name]

    require(
        account["attributes"]["identityId"] == [expected_id],
        f"{name}: Keycloak Identity ID falsch"
    )

    groups = kc.read(
        "get",
        f"users/{account['id']}/groups",
        "-r", "smartaccess"
    )

    require(
        set(fixture["groups"]) == {g["path"] for g in groups},
        f"{name}: Gruppenmitgliedschaft falsch"
    )

    expected_role = (
        "ADMIN" if name.startswith("smartaccess-admin")
        else "USER" if name.startswith("user")
        else "MANAGER" if name.endswith("-manager")
        else "APPROVER"
    )

    effective = kc.read(
        "get",
        f"users/{account['id']}/role-mappings/realm/composite",
        "-r", "smartaccess"
    )

    application_roles = {
        role["name"] for role in effective
    } & {"USER", "APPROVER", "ADMIN", "MANAGER"}

    require(
        application_roles == {expected_role},
        f"{name}: Effektive Keycloak-Rolle falsch"
    )

    user = mp.xml_request(
        "GET",
        f"/users/{mp_fixtures[name].get('oid')}"
    )

    require(
        field(user, "name") == name,
        f"{name}: midPoint-Benutzername falsch"
    )

    identities = user.xpath(
        "./*[local-name()='extension']"
        "/*[local-name()='identityId']/text()"
    )

    require(
        identities == [expected_id],
        f"{name}: midPoint Identity ID falsch"
    )

    effective_mp = set(user.xpath(
        "./*[local-name()='roleMembershipRef']/@oid"
    ))

    application_oids = {
        role_oids["SMARTACCESS_" + role]
        for role in ("USER", "APPROVER", "ADMIN", "MANAGER")
    }

    require(
        role_oids["SMARTACCESS_SELF_SERVICE"] in effective_mp,
        f"{name}: Self-Service-Basisrolle fehlt"
    )

    require(
        "00000000-0000-0000-0000-000000000008"
        not in effective_mp,
        f"{name}: Unerwuenschte End-user-Mitgliedschaft"
    )

    app_memberships = effective_mp & application_oids

    require(
        app_memberships == {
            role_oids["SMARTACCESS_" + expected_role]
        },
        f"{name}: Effektive midPoint-Rolle falsch"
    )

    refs = user.xpath(
        "./*[local-name()='linkRef']/@oid"
    )

    require(
        len(refs) == 1,
        f"{name}: Kontenverknuepfung falsch"
    )

    require(
        refs[0] not in links,
        f"{name}: Doppelte Kontenverknuepfung"
    )

    shadow = mp.xml_request(
        "GET",
        f"/shadows/{refs[0]}"
    )

    shadow_ids = shadow.xpath(
        "./*[local-name()='attributes']"
        "/*[local-name()='identityId']/text()"
    )

    require(
        shadow_ids == [expected_id],
        f"{name}: Ressourcen-Identity-ID falsch"
    )

    links.add(refs[0])
    identity_ids.add(expected_id)
    counts[expected_role] += 1

    print(f"PASS: {name} | {expected_role}")

require(len(links) == 16, "Kontenverknuepfungen fehlen")
require(len(identity_ids) == 16, "Identity IDs nicht eindeutig")

require(
    dict(counts) == {
        "USER": 2,
        "APPROVER": 9,
        "ADMIN": 2,
        "MANAGER": 3
    },
    "Rollenverteilung falsch"
)

print("=== ANWENDUNGSROLLEN ===")

for name, count in sorted(counts.items()):
    print(f"{name}: {count}")

print("=== FACHROLLEN ===")

business = etree.parse(str(
    APP / "midpoint/roles/smartaccess-business-roles.xml"
))

for role in mp.objects(business.getroot(), "role"):
    actual = mp.xml_request(
        "GET", f"/roles/{role.get('oid')}"
    )

    require(
        field(actual, "name") == field(role, "name"),
        "Fachrolle fehlt"
    )

    require(
        field(actual, "requestable") == "true",
        "Fachrolle nicht bestellbar"
    )

    expected_targets = set(role.xpath(
        "./*[local-name()='inducement']"
        "/*[local-name()='targetRef']/@oid"
    ))

    actual_targets = set(actual.xpath(
        "./*[local-name()='inducement']"
        "/*[local-name()='targetRef']/@oid"
    ))

    require(
        expected_targets == actual_targets,
        "Fachrollenvererbung falsch"
    )

    print("PASS:", field(actual, "name"))

print("=== RBAC-KONFIGURATION ===")

admin = mp.xml_request(
    "GET",
    f"/roles/{role_oids['SMARTACCESS_ADMIN']}"
)

auth = admin.xpath(
    "./*[local-name()='authorization']"
    "[*[local-name()='name']"
    "='smartaccess-admin-modify-user-profile']"
)

require(len(auth) == 1, "RBAC-Autorisierung fehlt")

require(
    bool(auth[0].xpath(
        "./*[local-name()='object']/*[local-name()='filter']"
    )),
    "RBAC-Objektfilter fehlt"
)

print("PASS: Administrativer RBAC-Filter vorhanden")

print("PASS: 16/16 eindeutige Identity IDs")
print("PASS: 16/16 Kontenverknuepfungen")
print("PASS: Systemuebergreifende Rollenverteilung")

print("=== ORGANISATIONSSTRUKTUR ===")

organization = json.loads(
    (APP / "midpoint/organization/organization.json")
    .read_text()
)

org_xml = etree.parse(str(
    APP / "midpoint/organization/smartaccess-orgs.xml"
))

orgs = {
    field(org, "name"): org
    for org in mp.objects(org_xml.getroot(), "org")
}

require(len(orgs) == 4, "Organisationsobjekte fehlen")

for name, fixture in orgs.items():
    actual = mp.xml_request(
        "GET", f"/orgs/{fixture.get('oid')}"
    )

    require(
        field(actual, "name") == name,
        f"{name}: Organisation fehlt"
    )

    expected_parents = set(fixture.xpath(
        "./*[local-name()='assignment']"
        "/*[local-name()='targetRef']/@oid"
    ))

    actual_parents = set(actual.xpath(
        "./*[local-name()='assignment']"
        "/*[local-name()='targetRef']/@oid"
    ))

    require(
        expected_parents == actual_parents,
        f"{name}: Organisationshierarchie falsch"
    )

    print("PASS:", name)

for area, team in organization["teams"].items():
    org_oid = orgs[f"SMARTACCESS_TEAM_{area}"].get("oid")

    expected = {
        team["manager"]: "manager",
        **{name: "default" for name in team["members"]}
    }

    for name, relation in expected.items():
        user = mp.xml_request(
            "GET",
            f"/users/{mp_fixtures[name].get('oid')}"
        )

        refs = user.xpath(
            "./*[local-name()='assignment']"
            "/*[local-name()='targetRef'][@oid=$oid]",
            oid=org_oid
        )

        require(
            len(refs) == 1,
            f"{name}: Organisationszuweisung fehlt"
        )

        actual_relation = refs[0].get("relation", "default")
        actual_relation = actual_relation.split(":")[-1]

        require(
            actual_relation == relation,
            f"{name}: Organisationsrelation falsch"
        )

        parents = user.xpath(
            "./*[local-name()='parentOrgRef'][@oid=$oid]",
            oid=org_oid
        )

        require(
            bool(parents),
            f"{name}: Effektive Organisationszuordnung fehlt"
        )

    print("PASS:", area, "| Manager:", team["manager"])

print("PASS: Native Organisationshierarchie")
print("PASS: Drei Manager-Beziehungen und elf Mitglieder")

print("=== IAM FUNCTIONAL TEST SUCCESS ===")
