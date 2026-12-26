#!/usr/bin/env python3

import json
import uuid
from pathlib import Path
from lxml import etree

APP = Path(__file__).resolve().parents[1]
C = "http://midpoint.evolveum.com/xml/ns/public/common/common-3"
ORG = "http://midpoint.evolveum.com/xml/ns/public/common/org-3"

NAMESPACE = uuid.UUID("3b3b65cf-3318-4fc5-a735-f84058f34f5d")

def oid(identifier):
    return str(uuid.uuid5(NAMESPACE, identifier))

catalog = json.loads(
    (APP / "midpoint/catalog/catalog.json").read_text()
)

permissions = catalog["permissions"]
roles = catalog["businessRoles"]

by_id = {p["id"]: p for p in permissions}

assert len(permissions) == len(by_id) == 90
assert len(roles) == len({r["id"] for r in roles}) == 15
assert not set(by_id) & {r["id"] for r in roles}

for area in ("IT", "FIN", "HR"):
    assert sum(p["area"] == area for p in permissions) == 30
    assert sum(r["area"] == area for r in roles) == 5

root = etree.Element(
    f"{{{C}}}objects",
    nsmap={None: C, "c": C, "org": ORG}
)

def element(parent, name, value=None):
    child = etree.SubElement(parent, f"{{{C}}}{name}")
    if value is not None:
        child.text = str(value)
    return child

def create_role(identifier, name, description):
    role = element(root, "role")
    role.set("oid", oid(identifier))
    element(role, "name", identifier)
    element(role, "description", description)
    element(role, "displayName", name)
    return role

for p in permissions:
    role = create_role(
        p["id"],
        p["name"],
        f'{p["area"]} | {p["system"]} | '
        f'{p["type"]} | Risiko: {p["risk"]} | '
        f'Kostenpflichtig: {p["licensed"]} | Simulation'
    )

    element(role, "requestable", "true")

for r in roles:
    members = r["permissions"]

    assert 1 <= len(members) <= 10
    assert len(members) == len(set(members))
    assert all(p in by_id for p in members)
    assert all(by_id[p]["area"] == r["area"] for p in members)

    role = create_role(
        r["id"], r["name"],
        "Fachrolle: " + ", ".join(members)
    )

    for i, member in enumerate(members, 1):
        inducement = element(role, "inducement")
        inducement.set("id", str(i))

        ref = element(inducement, "targetRef")
        ref.set("oid", oid(member))
        ref.set("type", "c:RoleType")
        ref.set("relation", "org:default")

    element(role, "requestable", "true")

assert len(root) == 105

etree.indent(root, space="  ")

etree.ElementTree(root).write(
    str(APP / "midpoint/roles/smartaccess-business-roles.xml"),
    encoding="UTF-8",
    xml_declaration=True,
    pretty_print=True
)

print("PASS: 90 Einzelberechtigungen")
print("PASS: 15 Fachrollen")
print("PASS: Fachbereichstrennung und Referenzen")
print("PASS: 105 Rollen mit stabilen OIDs")
